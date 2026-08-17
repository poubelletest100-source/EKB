"""Étape 5 : publication Confluence.

Importable sans credentials. Aucune requête Confluence n'est effectuée tant
que EKB_CONFLUENCE_ENABLED n'est pas activé.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Dict, List, Optional

import requests

import config


# =================================================================================================
# P1-07C4 — bounded / resumable Confluence publication control plane
# =================================================================================================

import json as _c4_json
import os as _c4_os
import tempfile as _c4_tempfile
from hashlib import sha256 as _c4_sha256
from pathlib import Path as _C4Path


class PublicationBatchLimitReached(RuntimeError):
    """Raised before a new page operation would exceed the configured batch limit."""


class PublicationControlPlane:
    """Durable control plane around the existing Confluence create/update primitive."""

    _SCHEMA_VERSION = 1

    def __init__(
        self,
        client,
        state_path,
        max_pages,
        max_retries=2,
        dry_run=False,
        sleep_fn=None,
    ):
        import time as _time

        self.client = client
        self.state_path = _C4Path(state_path)
        self.max_pages = max_pages
        self.max_retries = int(max_retries)
        self.dry_run = bool(dry_run)
        self.sleep_fn = sleep_fn if sleep_fn is not None else _time.sleep

        if self.max_pages is not None:
            self.max_pages = int(self.max_pages)
            if self.max_pages < 0:
                raise ValueError("max_pages must be >= 0 or None")

        if self.max_retries < 0:
            raise ValueError("max_retries must be >= 0")

        self._eligible_this_run = 0
        self._planned = 0

        if self.dry_run:
            self._state = self._empty_state()
        else:
            self._state = self._load_state()

    def _empty_state(self):
        return {
            "schema_version": self._SCHEMA_VERSION,
            "operations": {},
        }

    def _load_state(self):
        if not self.state_path.exists():
            return self._empty_state()

        payload = _c4_json.loads(
            self.state_path.read_text(encoding="utf-8")
        )

        if not isinstance(payload, dict):
            raise ValueError("Publication state must be a JSON object")

        if payload.get("schema_version") != self._SCHEMA_VERSION:
            raise ValueError(
                "Unsupported publication state schema_version: "
                f"{payload.get('schema_version')!r}"
            )

        operations = payload.get("operations")

        if not isinstance(operations, dict):
            raise ValueError("Publication state operations must be a JSON object")

        return payload

    def _persist_state(self):
        if self.dry_run:
            return

        self.state_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        encoded = (
            _c4_json.dumps(
                self._state,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")

        fd, temp_name = _c4_tempfile.mkstemp(
            prefix=self.state_path.name + ".",
            suffix=".tmp",
            dir=str(self.state_path.parent),
        )

        temp_path = _C4Path(temp_name)

        try:
            with _c4_os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                _c4_os.fsync(handle.fileno())

            _c4_os.replace(
                temp_path,
                self.state_path,
            )

        finally:
            if temp_path.exists():
                temp_path.unlink()

    def _synthetic_page_id(self, operation_key):
        return (
            "dryrun-"
            + _c4_sha256(
                str(operation_key).encode("utf-8")
            ).hexdigest()[:16]
        )

    def _http_status(self, exc):
        response = getattr(
            exc,
            "response",
            None,
        )

        status = getattr(
            response,
            "status_code",
            None,
        )

        try:
            return int(status) if status is not None else None
        except (TypeError, ValueError):
            return None

    def _is_retryable(self, exc):
        status = self._http_status(exc)

        if status is None:
            return True

        return (
            status == 429
            or status >= 500
        )

    def _retry_delay(self, exc, attempt_number):
        response = getattr(
            exc,
            "response",
            None,
        )

        status = self._http_status(exc)

        if status == 429 and response is not None:
            header = response.headers.get(
                "Retry-After"
            )

            if header is not None:
                try:
                    delay = float(header)
                    if delay >= 0:
                        return delay
                except (TypeError, ValueError):
                    pass

        return float(
            2 ** max(
                0,
                int(attempt_number) - 1,
            )
        )

    def _reserve_operation(self):
        if (
            self.max_pages is not None
            and self._eligible_this_run >= self.max_pages
        ):
            raise PublicationBatchLimitReached(
                "Configured max_pages batch limit reached "
                f"({self.max_pages})."
            )

        self._eligible_this_run += 1

    def create_or_update_page(
        self,
        operation_key,
        title,
        body,
        parent_id,
    ):
        operation_key = str(operation_key)
        title = str(title)
        body = str(body)
        parent_id = str(parent_id)

        if not operation_key:
            raise ValueError("operation_key must not be empty")

        if self.dry_run:
            self._reserve_operation()
            self._planned += 1
            return self._synthetic_page_id(
                operation_key
            )

        operations = self._state["operations"]
        existing = operations.get(
            operation_key
        )

        if isinstance(existing, dict):
            status = existing.get("status")

            if status == "SUCCESS":
                page_id = existing.get(
                    "page_id"
                )

                if page_id is None:
                    raise ValueError(
                        "SUCCESS publication state is missing page_id "
                        f"for {operation_key!r}"
                    )

                action = existing.get(
                    "action"
                )

                if action is not None:
                    return (
                        str(page_id),
                        action,
                    )

                return str(page_id)

            if status == "EXHAUSTED":
                raise RuntimeError(
                    "Publication operation is already EXHAUSTED and "
                    f"will not be replayed automatically: {operation_key}"
                )

        self._reserve_operation()

        if isinstance(existing, dict):
            row = dict(existing)
        else:
            row = {
                "operation_key": operation_key,
                "title": title,
                "parent_id": parent_id,
                "status": "FAILED",
                "attempts": 0,
                "page_id": None,
                "action": None,
                "last_http_status": None,
                "last_error": None,
            }

        row["operation_key"] = operation_key
        row["title"] = title
        row["parent_id"] = parent_id

        try:
            attempts_done = int(
                row.get(
                    "attempts",
                    0,
                )
                or 0
            )
        except (TypeError, ValueError):
            attempts_done = 0

        max_total_attempts = (
            1
            + self.max_retries
        )

        if attempts_done >= max_total_attempts:
            row["status"] = "EXHAUSTED"
            operations[operation_key] = row
            self._persist_state()

            raise RuntimeError(
                "Publication operation retry ceiling already exhausted: "
                f"{operation_key}"
            )

        while attempts_done < max_total_attempts:
            attempts_done += 1
            row["attempts"] = attempts_done

            try:
                result = self.client.create_or_update_page(
                    title,
                    body,
                    parent_id,
                )

                if (
                    isinstance(
                        result,
                        tuple,
                    )
                    and len(
                        result
                    )
                    == 2
                ):
                    page_id, action = result
                else:
                    page_id = result
                    action = None

            except Exception as exc:
                row["status"] = "FAILED"
                row["page_id"] = None
                row["action"] = None
                row["last_http_status"] = self._http_status(
                    exc
                )
                row["last_error"] = (
                    f"{type(exc).__name__}: {exc}"
                )

                retryable = self._is_retryable(
                    exc
                )

                if (
                    not retryable
                    or attempts_done >= max_total_attempts
                ):
                    row["status"] = "EXHAUSTED"

                operations[operation_key] = row
                self._persist_state()

                if row["status"] == "EXHAUSTED":
                    raise

                delay = self._retry_delay(
                    exc,
                    attempts_done,
                )

                self.sleep_fn(
                    delay
                )

                continue

            row["status"] = "SUCCESS"
            row["page_id"] = str(page_id)
            row["action"] = action
            row["last_error"] = None

            operations[operation_key] = row
            self._persist_state()

            if action is not None:
                return (
                    str(page_id),
                    action,
                )

            return str(page_id)

        raise RuntimeError(
            "Unreachable publication retry state"
        )


    def summary(self):
        counts = {
            "planned": self._planned,
            "success": 0,
            "failed": 0,
            "exhausted": 0,
            "operations": 0,
            "eligible_this_run": self._eligible_this_run,
        }

        operations = (
            self._state.get("operations")
            or {}
        )

        counts["operations"] = len(
            operations
        )

        for row in operations.values():
            if not isinstance(row, dict):
                continue

            status = row.get("status")

            if status == "SUCCESS":
                counts["success"] += 1
            elif status == "FAILED":
                counts["failed"] += 1
            elif status == "EXHAUSTED":
                counts["exhausted"] += 1

        return counts


def _control_plane_operation_key(title, body, parent_id):
    import html as _html
    import re as _re

    body_text = str(body)

    match = _re.search(
        r"<tr>\s*<th>\s*id\s*</th>\s*<td>(.*?)</td>\s*</tr>",
        body_text,
        flags=_re.IGNORECASE | _re.DOTALL,
    )

    if match is not None:
        cell = match.group(1)

        cell = _re.sub(
            r"<br\s*/?>",
            "\n",
            cell,
            flags=_re.IGNORECASE,
        )

        cell = _re.sub(
            r"<[^>]+>",
            "",
            cell,
        )

        source_identity = _html.unescape(
            cell
        ).strip()

        if source_identity:
            return (
                "source:"
                + source_identity
            )

    return (
        "page:"
        + str(parent_id)
        + ":"
        + str(title)
    )


def _confluence_visible_title(
    title,
    reg_id,
):
    # Return the space-unique human-visible Confluence page title.
    base_title = (
        str(title)
        .replace("\r\n", " ")
        .replace("\r", " ")
        .replace("\n", " ")
    )
    reg_id = str(reg_id)

    if not reg_id:
        raise ValueError(
            "reg_id must not be empty when rendering a Confluence page title"
        )

    suffix = " — " + reg_id
    visible_title = base_title + suffix

    if len(visible_title) <= 255:
        return visible_title

    room = 255 - len(suffix) - 1

    if room <= 0:
        raise ValueError(
            "reg_id is too long to render a bounded Confluence page title"
        )

    return base_title[:room].rstrip() + "…" + suffix


class _ConfluenceVisibleTitleClientAdapter:
    # Apply visible-title rendering on the legacy client path only.

    def __init__(
        self,
        delegate,
        reg_id,
    ):
        self._delegate = delegate
        self._reg_id = str(reg_id)

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        return self._delegate.create_or_update_page(
            _confluence_visible_title(
                title,
                self._reg_id,
            ),
            body,
            parent_id,
        )

    def __getattr__(
        self,
        name,
    ):
        return getattr(
            self._delegate,
            name,
        )


class _ControlPlaneClientAdapter:
    def __init__(
        self,
        delegate,
        control_plane,
        reg_id,
    ):
        self._delegate = delegate
        self._control_plane = control_plane
        self._reg_id = str(reg_id)

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        operation_key = _control_plane_operation_key(
            title,
            body,
            parent_id,
        )

        visible_title = _confluence_visible_title(
            title,
            self._reg_id,
        )

        return self._control_plane.create_or_update_page(
            operation_key,
            visible_title,
            body,
            parent_id,
        )

    def __getattr__(
        self,
        name,
    ):
        return getattr(
            self._delegate,
            name,
        )


class ConfluenceClient:
    def __init__(
        self,
        base_url: str = config.CONFLUENCE_URL,
        space_key: str = config.CONFLUENCE_SPACE_KEY,
        username: str = config.CONFLUENCE_USER,
        password: str = config.CONFLUENCE_PASSWORD,
        user_suffix: str = config.CONFLUENCE_USER_SUFFIX,
        ssl_verify=config.CONFLUENCE_VERIFY_SSL,
    ):
        if not config.CONFLUENCE_ENABLED:
            raise RuntimeError(
                "Confluence est désactivé. "
                "Définir EKB_CONFLUENCE_ENABLED=1 et les paramètres associés."
            )

        if not all((base_url, space_key, username, password)):
            raise ValueError("Configuration Confluence incomplète.")

        self.base_url = base_url.rstrip("/")
        self.space_key = space_key
        self.ssl_verify = ssl_verify
        self._session = requests.Session()
        self._session.auth = (f"{username}{user_suffix}", password)
        self._session.verify = ssl_verify
        self._session.headers.update({"Accept": "application/json"})
        self._page_cache: Dict[tuple[str, Optional[str]], str] = {}

    def _api(self, endpoint: str) -> str:
        return f"{self.base_url}/rest/api/{endpoint}"

    def get_page_by_title(
        self,
        title: str,
        ancestor_id: Optional[str] = None,
    ) -> Optional[Dict]:
        response = self._session.get(
            self._api("content"),
            params={
                "spaceKey": self.space_key,
                "title": title,
                "expand": "version,body.storage,ancestors",
            },
            timeout=config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        results = response.json().get("results", [])
        if not results:
            return None

        if ancestor_id:
            for page in results:
                ancestors = [a["id"] for a in page.get("ancestors", [])]
                if ancestor_id in ancestors:
                    return page
            return None

        return results[0]

    def get_page_id(
        self,
        title: str,
        ancestor_id: Optional[str] = None,
    ) -> Optional[str]:
        cache_key = (title, ancestor_id)
        if cache_key in self._page_cache:
            return self._page_cache[cache_key]

        page = self.get_page_by_title(title, ancestor_id)
        if page:
            self._page_cache[cache_key] = page["id"]
            return page["id"]
        return None

    def create_page(self, title: str, body: str, parent_id: str) -> str:
        response = self._session.post(
            self._api("content"),
            json={
                "type": "page",
                "title": title,
                "space": {"key": self.space_key},
                "ancestors": [{"id": parent_id}],
                "body": {
                    "storage": {
                        "value": body,
                        "representation": "storage",
                    }
                },
            },
            timeout=config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        page_id = response.json()["id"]
        self._page_cache[(title, parent_id)] = page_id
        return page_id

    def update_page(
        self,
        page_id: str,
        title: str,
        body: str,
        version: int,
    ) -> str:
        response = self._session.put(
            self._api(f"content/{page_id}"),
            json={
                "type": "page",
                "title": title,
                "version": {"number": version + 1},
                "body": {
                    "storage": {
                        "value": body,
                        "representation": "storage",
                    }
                },
            },
            timeout=config.REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return page_id

    def create_or_update_page(
        self,
        title: str,
        body: str,
        parent_id: str,
    ) -> tuple[str, str]:
        existing = self.get_page_by_title(title, ancestor_id=parent_id)

        if existing is None:
            return self.create_page(title, body, parent_id), "created"

        return (
            self.update_page(
                existing["id"],
                title,
                body,
                existing["version"]["number"],
            ),
            "updated",
        )

    def get_root_page_id(self) -> str:
        page_id = self.get_page_id(config.CONFLUENCE_ROOT_TITLE)
        if not page_id:
            raise ValueError(
                f"Page racine introuvable : {config.CONFLUENCE_ROOT_TITLE!r}"
            )
        return page_id


_PAGE_METADATA_EXCLUDED_KEYS = {
    "chunk_index",
    "chunk_total",
    "source_char_start",
    "source_char_end",
    "legal_address_occurrences",
}


def _logical_content_type(metadata: Dict) -> str:
    # Historical Stage3 contract: missing/blank content_type means Article.
    return str(
        metadata.get("content_type", "article")
        or "article"
    ).strip().casefold()


def _source_file_from_metadata_id(metadata_id: str) -> str:
    return (
        str(metadata_id or "")
        .split(" > ", 1)[0]
        .splitlines()[0]
        .strip()
    )


def _source_sibling_signature(metadata_id: str) -> str:
    value = _source_file_from_metadata_id(metadata_id)

    if value.endswith(".fmx.xml"):
        stem = value[:-len(".fmx.xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.fmx.xml"
        return value

    if value.endswith(".xml"):
        stem = value[:-len(".xml")]
        if stem and stem[-1].isdigit():
            return stem[:-1] + "?.xml"

    return value


def _publication_group_key(chunk: Dict) -> str:
    metadata = chunk.get("metadata", {})
    metadata_id = str(metadata.get("id", "") or "").strip()

    if not metadata_id:
        raise ValueError(
            "Stage4 chunk has no metadata.id for Confluence publication."
        )

    if _logical_content_type(metadata) == "annex":
        level1 = str(metadata.get("level 1", "General") or "General")
        article_number = str(metadata.get("Article_number", "") or "")
        article_title = str(metadata.get("Article_Title", "") or "")

        if article_number and article_title:
            return json.dumps(
                [
                    "ANNEX_LOGICAL_PAGE",
                    level1,
                    article_number,
                    article_title,
                    _source_sibling_signature(metadata_id),
                ],
                ensure_ascii=False,
                separators=(",", ":"),
            )

    return metadata_id


def _page_metadata_rows(chunks: List[Dict]) -> List[tuple[str, str]]:
    if not chunks:
        return []

    first_metadata = chunks[0].get("metadata", {})
    rows: List[tuple[str, str]] = []

    object_ids: List[str] = []
    source_files: List[str] = []

    for chunk in chunks:
        metadata = chunk.get("metadata", {})

        metadata_id = str(metadata.get("id", "") or "")
        if metadata_id and metadata_id not in object_ids:
            object_ids.append(metadata_id)

        source = str(metadata.get("source", "") or "")
        if source and source not in source_files:
            source_files.append(source)

    for key, value in first_metadata.items():
        if key in _PAGE_METADATA_EXCLUDED_KEYS:
            continue

        if key == "id":
            rendered = "\n".join(object_ids)
        elif key == "source" and source_files:
            rendered = "\n".join(source_files)
        elif isinstance(value, (dict, list, tuple, set)):
            rendered = json.dumps(
                value,
                ensure_ascii=False,
                sort_keys=True,
                default=str,
            )
        else:
            rendered = str(value if value is not None else "")

        rows.append((str(key), rendered))

    if not any(key == "id" for key, _ in rows):
        rows.insert(0, ("id", "\n".join(object_ids)))

    return rows


def _build_article_body(chunks: List[Dict]) -> str:
    if not chunks:
        return ""

    rows = _page_metadata_rows(chunks)

    metadata_rows = []
    for key, value in rows:
        key_html = html.escape(key)
        value_html = html.escape(value).replace(chr(10), "<br/>")
        metadata_rows.append(
            f"<tr><th>{key_html}</th><td>{value_html}</td></tr>"
        )

    metadata_table = (
        "<table><tbody>\n"
        + "\n".join(metadata_rows)
        + "\n</tbody></table>"
    )

    object_order: Dict[str, int] = {}

    for chunk in chunks:
        metadata_id = str(
            chunk.get("metadata", {}).get("id", "")
            or ""
        )
        if metadata_id not in object_order:
            object_order[metadata_id] = len(object_order)

    indexed_chunks = list(enumerate(chunks))
    ordered_chunks = sorted(
        indexed_chunks,
        key=lambda item: (
            object_order[
                str(
                    item[1].get("metadata", {}).get("id", "")
                    or ""
                )
            ],
            int(
                item[1].get("metadata", {}).get("chunk_index", 0)
            ),
            item[0],
        ),
    )

    parts = [metadata_table]

    for _, chunk in ordered_chunks:
        text = html.escape(chunk.get("text", ""))
        parts.append(f"<p>{text.replace(chr(10), '<br/>')}</p>")

    return "\n".join(parts)


def _group_chunks_by_article(chunks: List[Dict]) -> Dict[str, List[Dict]]:
    grouped: Dict[str, List[Dict]] = {}

    for chunk in chunks:
        page_key = _publication_group_key(chunk)
        grouped.setdefault(page_key, []).append(chunk)

    return grouped


def _build_regulation_summary(chunks: List[Dict]) -> str:
    metadata = chunks[0].get("metadata", {}) if chunks else {}

    celex = html.escape(str(metadata.get("celex", "")))
    title = html.escape(str(metadata.get("document", "")))
    total_articles = len(_group_chunks_by_article(chunks))

    return f"""
<h2>Informations générales</h2>
<table>
<tbody>
<tr><th>CELEX</th><td>{celex}</td></tr>
<tr><th>Titre</th><td>{title}</td></tr>
<tr><th>Nombre d'articles/blocs</th><td>{total_articles}</td></tr>
</tbody>
</table>
""".strip()


_OVERSIZED_ANNEX_BODY_LIMIT_BYTES = 4 * 1024 * 1024


def _oversized_annex_utf8_size(value):
    return len(str(value).encode("utf-8"))


def _oversized_annex_components(chunks):
    body = _build_article_body(chunks)
    marker = "\n<p>"
    marker_index = body.find(marker)

    if marker_index < 0:
        raise ValueError(
            "Oversized Annex body has no generated chunk paragraph boundary."
        )

    metadata_prefix = body[: marker_index + 1]
    paragraph_stream = body[marker_index + 1 :]
    paragraphs = paragraph_stream.split("\n")

    if (
        not paragraphs
        or any(
            not paragraph.startswith("<p>")
            or not paragraph.endswith("</p>")
            for paragraph in paragraphs
        )
    ):
        raise ValueError(
            "Oversized Annex body is not an exact newline-separated "
            "generated paragraph stream."
        )

    if metadata_prefix + "\n".join(paragraphs) != body:
        raise ValueError(
            "Oversized Annex body decomposition is not byte-exact."
        )

    return body, metadata_prefix, paragraphs


def _oversized_annex_split_paragraphs(
    paragraphs,
    threshold_bytes=_OVERSIZED_ANNEX_BODY_LIMIT_BYTES,
):
    groups = []
    current = []

    for paragraph in paragraphs:
        if _oversized_annex_utf8_size(paragraph) > threshold_bytes:
            raise ValueError(
                "A single generated legal chunk paragraph exceeds the "
                "oversized Annex body threshold."
            )

        candidate = (
            paragraph
            if not current
            else "\n".join(current + [paragraph])
        )

        if (
            current
            and _oversized_annex_utf8_size(candidate) > threshold_bytes
        ):
            groups.append(current)
            current = [paragraph]
        else:
            current.append(paragraph)

    if current:
        groups.append(current)

    if not groups:
        raise ValueError("Oversized Annex sharding produced zero parts.")

    return groups


def _oversized_annex_visible_part_title(
    parent_visible_title,
    reg_id,
    part_index,
):
    reg_id = str(reg_id)
    suffix = " — " + reg_id
    parent_visible_title = str(parent_visible_title)

    if not parent_visible_title.endswith(suffix):
        raise ValueError(
            "Oversized Annex parent visible title does not preserve reg_id suffix."
        )

    base = parent_visible_title[: -len(suffix)]
    part_suffix = " — Part " + f"{int(part_index):03d}" + " — " + reg_id
    candidate = base + part_suffix

    if len(candidate) <= 255:
        return candidate

    room = 255 - len(part_suffix) - 1

    if room < 1:
        raise ValueError(
            "Oversized Annex Part suffix leaves no room for a visible title."
        )

    return base[:room].rstrip() + "…" + part_suffix


def _oversized_annex_base_part_title(
    parent_visible_title,
    reg_id,
    part_index,
):
    visible = _oversized_annex_visible_part_title(
        parent_visible_title,
        reg_id,
        part_index,
    )
    suffix = " — " + str(reg_id)

    if not visible.endswith(suffix):
        raise ValueError(
            "Oversized Annex Part title lost exact reg_id suffix."
        )

    return visible[: -len(suffix)]


def _oversized_annex_parent_body(
    metadata_prefix,
    part_visible_titles,
):
    lines = [
        str(metadata_prefix).rstrip("\n"),
        "<p><strong>Oversized Annex publication</strong></p>",
        (
            "<p>The legal text of this Annex is preserved in "
            + str(len(part_visible_titles))
            + " ordered child pages.</p>"
        ),
        "<ol>",
    ]

    for title in part_visible_titles:
        lines.append("<li>" + str(title) + "</li>")

    lines.append("</ol>")
    return "\n".join(lines)


def _oversized_annex_publication_plan(
    page_chunks,
    title,
    reg_id,
):
    if not page_chunks:
        return None

    page_metadata = page_chunks[0].get("metadata", {})

    if _logical_content_type(page_metadata) != "annex":
        return None

    body, metadata_prefix, paragraphs = _oversized_annex_components(
        page_chunks
    )

    if (
        _oversized_annex_utf8_size(body)
        <= _OVERSIZED_ANNEX_BODY_LIMIT_BYTES
    ):
        return None

    groups = _oversized_annex_split_paragraphs(paragraphs)
    parent_visible_title = _confluence_visible_title(title, reg_id)

    children = []
    visible_titles = []

    for part_index, group in enumerate(groups, start=1):
        visible_title = _oversized_annex_visible_part_title(
            parent_visible_title,
            reg_id,
            part_index,
        )
        base_title = _oversized_annex_base_part_title(
            parent_visible_title,
            reg_id,
            part_index,
        )
        child_body = "\n".join(group)

        if (
            _oversized_annex_utf8_size(child_body)
            > _OVERSIZED_ANNEX_BODY_LIMIT_BYTES
        ):
            raise ValueError(
                "Oversized Annex child body exceeds configured threshold."
            )

        visible_titles.append(visible_title)
        children.append(
            {
                "part_index": part_index,
                "base_title": base_title,
                "visible_title": visible_title,
                "body": child_body,
            }
        )

    if "\n".join(
        child["body"]
        for child in children
    ) != "\n".join(paragraphs):
        raise ValueError(
            "Oversized Annex children do not reconstruct the exact "
            "legal paragraph stream."
        )

    return {
        "parent_body": _oversized_annex_parent_body(
            metadata_prefix,
            visible_titles,
        ),
        "children": children,
    }


def publish_regulation(reg_id, json_chunked_path, client, root_page_id, control_plane=None):
    if control_plane is not None:
        client = _ControlPlaneClientAdapter(
            client,
            control_plane,
            reg_id,
        )
    else:
        client = _ConfluenceVisibleTitleClientAdapter(
            client,
            reg_id,
        )

    stats = {"created": 0, "updated": 0, "failed": 0}

    chunks = json.loads(Path(json_chunked_path).read_text(encoding="utf-8"))
    if not chunks:
        return stats

    metadata = chunks[0].get("metadata", {})
    reg_title = str(metadata.get("document") or reg_id)[:240]

    try:
        reg_page_id, action = client.create_or_update_page(
            reg_title,
            _build_regulation_summary(chunks),
            root_page_id,
        )
        stats[action] += 1
    except Exception as exc:
        print(f"[confluence] Échec page règlement {reg_title}: {exc}")
        stats["failed"] += 1
        return stats

    level_groups: Dict[str, List[Dict]] = {}
    for chunk in chunks:
        level = str(chunk.get("metadata", {}).get("level 1", "General"))
        level_groups.setdefault(level, []).append(chunk)

    for level_title, level_chunks in level_groups.items():
        clean_level = level_title[:240]

        try:
            level_page_id, action = client.create_or_update_page(
                clean_level,
                f"<p>{html.escape(clean_level)}</p>",
                reg_page_id,
            )
            stats[action] += 1
        except Exception as exc:
            print(f"[confluence] Échec division {clean_level}: {exc}")
            stats["failed"] += 1
            continue

        for page_key, page_chunks in _group_chunks_by_article(level_chunks).items():
            page_metadata = page_chunks[0].get("metadata", {})
            title = str(
                page_metadata.get("Article_Title")
                or page_metadata.get("Article_number")
                or page_key
            )[:240]

            try:
                oversized_plan = _oversized_annex_publication_plan(
                    page_chunks,
                    title,
                    reg_id,
                )

                if oversized_plan is None:
                    _, action = client.create_or_update_page(
                        title,
                        _build_article_body(page_chunks),
                        level_page_id,
                    )
                    stats[action] += 1
                else:
                    annex_page_id, action = client.create_or_update_page(
                        title,
                        oversized_plan["parent_body"],
                        level_page_id,
                    )
                    stats[action] += 1

                    for child in oversized_plan["children"]:
                        _, action = client.create_or_update_page(
                            child["base_title"],
                            child["body"],
                            annex_page_id,
                        )
                        stats[action] += 1
            except Exception as exc:
                print(f"[confluence] Échec article {title}: {exc}")
                stats["failed"] += 1

    return stats


def publish_all_regulations(
    data_path: str | Path,
    client: ConfluenceClient,
) -> Dict[str, Dict[str, int]]:
    data_path = Path(data_path)
    root_page_id = client.get_root_page_id()
    all_stats = {}

    for reg_dir in sorted(p for p in data_path.iterdir() if p.is_dir()):
        json_dir = reg_dir / "json"
        if not json_dir.is_dir():
            continue

        chunked_files = sorted(json_dir.glob("*_chunked.json"))
        if not chunked_files:
            continue

        all_stats[reg_dir.name] = publish_regulation(
            reg_dir.name,
            chunked_files[0],
            client,
            root_page_id,
        )

    return all_stats


def run() -> Dict[str, Dict[str, int]]:
    if not config.CONFLUENCE_ENABLED:
        raise RuntimeError(
            "Publication Confluence désactivée dans la configuration."
        )

    data_path = config.DATA_PATH / config.INPUTS_FOLDER
    return publish_all_regulations(data_path, ConfluenceClient())
