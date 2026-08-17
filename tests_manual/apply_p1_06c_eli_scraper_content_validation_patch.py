from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "eli_scraper.py"

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06b2_clean_red_pre_eli_scraper_patch_20260816"
)

CHECKPOINT_TARGET = (
    PREPATCH_CHECKPOINT
    / "modules"
    / "eli_scraper.py"
)

CHECKPOINT_MANIFEST = (
    PREPATCH_CHECKPOINT
    / "MANIFEST.json"
)

CHECKPOINT_SUMS = (
    PREPATCH_CHECKPOINT
    / "SHA256SUMS.txt"
)

EXPECTED_PRE_HASH = (
    "71edcce44e4f4841899168d00024fae9e5be0926edac60ef4f74589de9313a8a"
)

EXPECTED_CHECKPOINT_MANIFEST_HASH = (
    "d5f188e41a54f588e7eb99f1cc0c6f066f8a3b024e22b01d583c5f6506c5ae25"
)

EXPECTED_CHECKPOINT_SUMS_HASH = (
    "acb0f58166e01e681c84e47a6d082ca5b1877fa06b2e1f387fca708a8693d11b"
)

FROZEN_HASHES = {
    "main.py":
        "57ff181d3704c14a8c523bd1d2ff9775821912128594d0a032d198654e7f5de3",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
    "modules/legal_addresses.py":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",
}

PATCH_HELPER = r'''
def _validate_downloaded_content(
    path: Path,
    manifest_type: str,
    response: requests.Response,
) -> None:
    # Valide le contenu reçu avant de publier le fichier téléchargé.
    size = path.stat().st_size
    if size == 0:
        raise ValueError(f"Réponse vide : {response.url}")

    content_type = str(
        response.headers.get("Content-Type", "") or ""
    ).split(";", 1)[0].strip().lower()

    with path.open("rb") as fh:
        prefix = fh.read(4096)

    stripped = prefix.lstrip()
    lowered = stripped.lower()

    html_like = (
        lowered.startswith(b"<!doctype html")
        or lowered.startswith(b"<html")
        or b"<html" in lowered[:1024]
    )

    suffixes = {
        suffix.lower()
        for suffix in path.suffixes
    }
    manifest_key = str(manifest_type).strip().lower()

    if ".zip" in suffixes:
        if not stripped.startswith(b"PK"):
            raise ValueError(
                f"Contenu ZIP invalide pour {manifest_type} : {response.url}"
            )
        return

    if manifest_key in {"pdfa1a", "pdfa2a"}:
        if (
            content_type in {"text/html", "application/xhtml+xml"}
            or html_like
        ):
            raise ValueError(
                f"Contenu HTML reçu à la place d'un PDF : {response.url}"
            )

        if not stripped.startswith(b"%PDF-"):
            raise ValueError(
                f"Signature PDF invalide : {response.url}"
            )

        return

    if manifest_key == "fmx4":
        if (
            content_type in {"text/html", "application/xhtml+xml"}
            or html_like
        ):
            raise ValueError(
                f"Contenu HTML reçu à la place du FORMEX/XML : {response.url}"
            )

        if not stripped.startswith((b"<?xml", b"<")):
            raise ValueError(
                f"Contenu FORMEX/XML invalide : {response.url}"
            )
'''

PATCH_DOWNLOAD_FILE = r'''
def _download_file(
    url: str,
    output_dir: Path,
    manifest_type: str,
    proxies: Optional[dict],
    extract_zips: bool,
    session: requests.Session,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = _safe_filename_from_url(url, f"{manifest_type}.bin")
    if f"{manifest_type}." in filename:
        filename = filename.split(f"{manifest_type}.", 1)[-1]

    filepath = output_dir / filename
    tmp_path = filepath.with_suffix(filepath.suffix + ".part")

    response = session.get(
        url,
        stream=True,
        timeout=config.DOWNLOAD_TIMEOUT,
        headers={"Accept": "*/*"},
    )
    response.raise_for_status()

    with tmp_path.open("wb") as fh:
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if chunk:
                fh.write(chunk)

    try:
        _validate_downloaded_content(
            tmp_path,
            manifest_type,
            response,
        )
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    tmp_path.replace(filepath)

    if extract_zips and filepath.suffix.lower() == ".zip":
        try:
            with zipfile.ZipFile(filepath, "r") as zip_ref:
                zip_ref.extractall(output_dir)
            filepath.unlink()
        except zipfile.BadZipFile:
            pass

    return filepath
'''

PATCH_SCRAPE_ELI_CONTENT = r'''
def scrape_eli_content(
    eli_url: str,
    proxies: Optional[dict] = None,
    timeout=None,
    output_path: str | Path = ".",
    extract_zips: bool = True,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    own_session = session is None
    session = session or build_session(proxies)

    try:
        response = session.get(
            eli_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "lxml")

        celex_id = _extract_celex_from_eli_page(soup)
        if not celex_id:
            raise ValueError(f"Impossible d'identifier le CELEX depuis {eli_url}")

        doc_path = Path(output_path) / celex_id
        doc_path.mkdir(parents=True, exist_ok=True)

        notice_url = (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}"
        )
        notice_response = session.get(
            notice_url,
            timeout=config.REQUEST_TIMEOUT,
            headers={"Accept": "application/xml,text/xml,*/*;q=0.8"},
        )
        notice_response.raise_for_status()

        notice_soup = BeautifulSoup(notice_response.content, "lxml")
        manifestations = _parse_manifestations(notice_soup)

        if manifestations:
            stats = _download_manifestations(
                manifestations,
                doc_path,
                proxies,
                extract_zips,
                session,
            )

            if sum(stats.values()) == 0:
                raise ValueError(
                    f"Aucune manifestation valide téléchargée pour {celex_id}"
                )
        else:
            _fallback_direct_formats(celex_id, doc_path, session)

        (doc_path / "eli_url.txt").write_text(eli_url, encoding="utf-8")
        print(f"[eli_scraper] Contenu enregistré dans : {doc_path}")
        return str(doc_path)

    except (requests.RequestException, ValueError) as exc:
        print(f"[eli_scraper] Échec pour {eli_url} : {exc}")
        return None
    finally:
        if own_session:
            session.close()
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def function_nodes(tree: ast.Module) -> dict[str, ast.FunctionDef | ast.AsyncFunctionDef]:
    rows = {}

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rows[node.name] = node

    return rows


def replace_line_range(
    lines: list[str],
    start_line: int,
    end_line: int,
    replacement: str,
    newline: str,
) -> list[str]:
    replacement_lines = [
        row + newline
        for row in replacement.strip("\n").split("\n")
    ]

    return (
        lines[: start_line - 1]
        + replacement_lines
        + lines[end_line:]
    )


def verify_frozen_files() -> None:
    failures = []

    for relative, expected in FROZEN_HASHES.items():
        path = ROOT / Path(relative)

        if not path.is_file():
            failures.append(f"MISSING {relative}")
            continue

        actual = digest(path)

        if actual != expected:
            failures.append(
                f"HASH {relative}: {actual}"
            )

    if failures:
        raise RuntimeError(
            "Frozen-file gate failed:\n"
            + "\n".join(failures)
        )


def main() -> int:
    print("=" * 120)
    print("P1-06C - APPLY MINIMAL ELI_SCRAPER CONTENT-VALIDATION PATCH")
    print("=" * 120)

    verify_frozen_files()

    for path in (
        TARGET,
        CHECKPOINT_TARGET,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    pre_hash = digest(TARGET)
    checkpoint_target_hash = digest(CHECKPOINT_TARGET)
    checkpoint_manifest_hash = digest(CHECKPOINT_MANIFEST)
    checkpoint_sums_hash = digest(CHECKPOINT_SUMS)

    print("Current eli_scraper.py SHA256:", pre_hash)
    print("Checkpoint eli_scraper.py SHA256:", checkpoint_target_hash)
    print("Checkpoint MANIFEST SHA256:", checkpoint_manifest_hash)
    print("Checkpoint SHA256SUMS SHA256:", checkpoint_sums_hash)

    if pre_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: current eli_scraper.py does not match "
            f"the clean-RED baseline.\nExpected: {EXPECTED_PRE_HASH}\n"
            f"Actual:   {pre_hash}"
        )

    if checkpoint_target_hash != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Refusing patch: checkpoint copy of eli_scraper.py "
            "does not match the clean-RED baseline."
        )

    if checkpoint_manifest_hash != EXPECTED_CHECKPOINT_MANIFEST_HASH:
        raise RuntimeError(
            "Refusing patch: pre-patch checkpoint MANIFEST hash mismatch."
        )

    if checkpoint_sums_hash != EXPECTED_CHECKPOINT_SUMS_HASH:
        raise RuntimeError(
            "Refusing patch: pre-patch checkpoint SHA256SUMS hash mismatch."
        )

    raw = TARGET.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    source = raw.decode("utf-8")

    tree = ast.parse(source, filename=str(TARGET))
    functions = function_nodes(tree)

    required = {
        "_download_file",
        "scrape_eli_content",
    }

    missing = sorted(required - set(functions))

    if missing:
        raise RuntimeError(
            f"Required functions not found: {missing}"
        )

    if "_validate_downloaded_content" in functions:
        raise RuntimeError(
            "Refusing patch: _validate_downloaded_content already exists."
        )

    download_node = functions["_download_file"]
    scrape_node = functions["scrape_eli_content"]

    lines = source.splitlines(keepends=True)

    lines = replace_line_range(
        lines,
        scrape_node.lineno,
        scrape_node.end_lineno,
        PATCH_SCRAPE_ELI_CONTENT,
        newline,
    )

    combined_download_patch = (
        PATCH_HELPER.strip("\n")
        + "\n\n\n"
        + PATCH_DOWNLOAD_FILE.strip("\n")
    )

    lines = replace_line_range(
        lines,
        download_node.lineno,
        download_node.end_lineno,
        combined_download_patch,
        newline,
    )

    patched_source = "".join(lines)

    compile(
        patched_source,
        str(TARGET),
        "exec",
    )

    patched_tree = ast.parse(
        patched_source,
        filename=str(TARGET),
    )
    patched_functions = function_nodes(patched_tree)

    for required_name in (
        "_validate_downloaded_content",
        "_download_file",
        "scrape_eli_content",
    ):
        if required_name not in patched_functions:
            raise RuntimeError(
                f"Patched function missing: {required_name}"
            )

    tmp_path = TARGET.with_suffix(
        TARGET.suffix + ".p1_06c_tmp"
    )

    tmp_path.write_text(
        patched_source,
        encoding="utf-8",
        newline="",
    )

    compile(
        tmp_path.read_text(encoding="utf-8"),
        str(tmp_path),
        "exec",
    )

    tmp_path.replace(TARGET)

    post_hash = digest(TARGET)

    if post_hash == pre_hash:
        raise RuntimeError(
            "Patch produced no eli_scraper.py hash change."
        )

    verify_frozen_files()

    if digest(CHECKPOINT_TARGET) != EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Pre-patch checkpoint copy changed unexpectedly."
        )

    print()
    print("Patch applied successfully.")
    print("eli_scraper.py BEFORE:", pre_hash)
    print("eli_scraper.py AFTER: ", post_hash)
    print("Pre-patch checkpoint preserved:", True)
    print("Other frozen production files unchanged:", True)
    print("Network used:", False)
    print()
    print("NEXT_EXPECTED_ELI_SCRAPER_SHA256=" + post_hash)
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
