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


def publish_regulation(
    reg_id: str,
    json_chunked_path: str | Path,
    client: ConfluenceClient,
    root_page_id: str,
) -> Dict[str, int]:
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
                _, action = client.create_or_update_page(
                    title,
                    _build_article_body(page_chunks),
                    level_page_id,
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
