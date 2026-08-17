from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ELI_PATH = ROOT / "modules" / "eli_scraper.py"
HTTP_PATH = ROOT / "modules" / "http_client.py"

P4_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p4_rdf_object_tree_acquisition_clean_red_pre_patch_20260816"
)

EXPECTED_PRE_HASHES = {
    "modules/eli_scraper.py":
        "528cb2f3f0060f1aac9e7135cc62bebcc548da2617e0b6887b99fa9b6e4df32e",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "P4/MANIFEST.json":
        "b28cdb091964fb43b8ce9915f50d57294564c35d30acaa0d6736503402a55c13",

    "P4/SHA256SUMS.txt":
        "0e4b406f0df88c00bde14866eeb20a010ea624b78f9438fe9983451cf3dd17ac",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        "24c54987db260c339df97e8a6b21dcf28bc30d110ef11485a5745535b906ac5a",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        "f1276a53bf13db9f7354d06065e231035ebf56b0c6cdd25595527193ce5896f7",
}

PRE_PATHS = {
    "modules/eli_scraper.py":
        ELI_PATH,

    "modules/http_client.py":
        HTTP_PATH,

    "P4/MANIFEST.json":
        P4_CHECKPOINT / "MANIFEST.json",

    "P4/SHA256SUMS.txt":
        P4_CHECKPOINT / "SHA256SUMS.txt",

    "tests_manual/test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py":
        ROOT
        / "tests_manual"
        / "test_p1_06p4_rdf_object_and_tree_acquisition_clean_red.py",

    "tests_manual/checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06p4_rdf_object_tree_clean_red_pre_patch.py",
}


HELPER_INSERTION = '''
_RDF_XML_ROOT = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}RDF"


def _validate_rdf_notice_bytes(
    content: bytes,
    source_url: str,
) -> None:
    from xml.etree import ElementTree

    if not content:
        raise ValueError(
            f"Contenu RDF vide pour {source_url}"
        )

    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as exc:
        raise ValueError(
            f"RDF/XML invalide pour {source_url}: {exc}"
        ) from exc

    if root.tag != _RDF_XML_ROOT:
        raise ValueError(
            f"Racine RDF/XML invalide pour {source_url}: {root.tag}"
        )


def _validate_rdf_notice_file(
    path: Path,
    source_url: str,
) -> None:
    _validate_rdf_notice_bytes(
        path.read_bytes(),
        source_url,
    )


def _download_rdf_notices(
    celex_id: str,
    doc_path: Path,
    session: requests.Session,
) -> dict[str, int]:
    source_url = (
        "https://publications.europa.eu/resource/celex/"
        f"{celex_id}"
    )

    variants = {
        "object_full.rdf": "application/rdf+xml",
        "tree_full.rdf": "application/rdf+xml;notice=tree",
    }

    rdf_dir = doc_path / "rdf"
    rdf_dir.mkdir(parents=True, exist_ok=True)

    stats = {
        "object_full.rdf": 0,
        "tree_full.rdf": 0,
    }

    for filename, accept in variants.items():
        path = rdf_dir / filename
        tmp_path = path.with_suffix(
            path.suffix + ".part"
        )

        if path.is_file():
            try:
                _validate_rdf_notice_file(
                    path,
                    source_url,
                )
            except (OSError, ValueError):
                pass
            else:
                stats[filename] = 1
                continue

        try:
            response = session.get(
                source_url,
                timeout=config.DOWNLOAD_TIMEOUT,
                headers={"Accept": accept},
                stream=True,
            )
            response.raise_for_status()

            with tmp_path.open("wb") as handle:
                for chunk in response.iter_content(
                    chunk_size=64 * 1024
                ):
                    if chunk:
                        handle.write(chunk)

            _validate_rdf_notice_file(
                tmp_path,
                response.url or source_url,
            )

            tmp_path.replace(path)
            stats[filename] = 1

        except requests.RequestException:
            if tmp_path.exists():
                tmp_path.unlink()
            raise

        except (OSError, ValueError) as exc:
            if tmp_path.exists():
                tmp_path.unlink()
            raise ValueError(
                f"Échec RDF {filename} pour {celex_id}: {exc}"
            ) from exc

    return stats


'''


CALL_OLD = '''        else:
            _fallback_direct_formats(celex_id, doc_path, session)

        (doc_path / "eli_url.txt").write_text(eli_url, encoding="utf-8")
'''

CALL_NEW = '''        else:
            _fallback_direct_formats(celex_id, doc_path, session)

        _download_rdf_notices(
            celex_id,
            doc_path,
            session,
        )

        (doc_path / "eli_url.txt").write_text(eli_url, encoding="utf-8")
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def detect_newline(raw: bytes) -> str:
    if b"\r\n" in raw:
        return "\r\n"
    return "\n"


def normalized_source(raw: bytes) -> tuple[str, str]:
    text = raw.decode("utf-8")
    newline = detect_newline(raw)
    return text.replace("\r\n", "\n"), newline


def restore_newlines(text: str, newline: str) -> bytes:
    if newline == "\r\n":
        text = text.replace("\n", "\r\n")
    return text.encode("utf-8")


def assert_hashes() -> None:
    for name, expected in EXPECTED_PRE_HASHES.items():
        path = PRE_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(
                f"Required file missing: {path}"
            )

        actual = digest(path)

        print(name, "=>", "PASS" if actual == expected else "FAIL")
        print("  SHA256:", actual)

        if actual != expected:
            raise RuntimeError(
                f"Pre-patch hash mismatch for {name}\n"
                f"Expected: {expected}\n"
                f"Actual:   {actual}"
            )


def structural_checks(source: str) -> None:
    tree = ast.parse(
        source,
        filename=str(ELI_PATH),
    )

    function_names = {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
    }

    required_functions = {
        "_validate_rdf_notice_bytes",
        "_validate_rdf_notice_file",
        "_download_rdf_notices",
        "scrape_eli_content",
    }

    missing = required_functions - function_names

    if missing:
        raise RuntimeError(
            f"Missing expected functions after transform: {sorted(missing)}"
        )

    rdf_calls = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        func = node.func

        if isinstance(func, ast.Name) and func.id == "_download_rdf_notices":
            rdf_calls.append(node)

    if len(rdf_calls) != 1:
        raise RuntimeError(
            f"Expected exactly one _download_rdf_notices call, got {len(rdf_calls)}"
        )

    required_literals = [
        "application/rdf+xml",
        "application/rdf+xml;notice=tree",
        "object_full.rdf",
        "tree_full.rdf",
        "https://publications.europa.eu/resource/celex/",
        "_RDF_XML_ROOT",
    ]

    for literal in required_literals:
        if literal not in source:
            raise RuntimeError(
                f"Missing required RDF literal after transform: {literal}"
            )

    forbidden_literals = [
        "notice=non-inferred",
        "notice=non-inferred-tree",
        "text/turtle",
        "application/ld+json",
    ]

    for literal in forbidden_literals:
        if literal in HELPER_INSERTION:
            raise RuntimeError(
                f"Out-of-scope RDF representation introduced: {literal}"
            )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06P5 - APPLY RDF OBJECT/FULL + TREE/FULL ACQUISITION PATCH"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH / CHECKPOINT GATES")
    print("=" * 120)

    assert_hashes()

    raw = ELI_PATH.read_bytes()
    before_hash = sha256(raw).hexdigest()

    source, newline = normalized_source(raw)

    if source.count("def scrape_eli_content(") != 1:
        raise RuntimeError(
            "Expected exactly one scrape_eli_content definition."
        )

    if "_download_rdf_notices(" in source:
        raise RuntimeError(
            "RDF acquisition helper already present; refusing to reapply."
        )

    helper_anchor = "def scrape_eli_content(\n"

    if source.count(helper_anchor) != 1:
        raise RuntimeError(
            "Helper insertion anchor is not unique."
        )

    if source.count(CALL_OLD) != 1:
        raise RuntimeError(
            "scrape_eli_content RDF-call insertion anchor is not unique."
        )

    transformed = source.replace(
        helper_anchor,
        HELPER_INSERTION + helper_anchor,
        1,
    )

    transformed = transformed.replace(
        CALL_OLD,
        CALL_NEW,
        1,
    )

    if transformed == source:
        raise RuntimeError(
            "Guarded transform made no change."
        )

    ast.parse(
        transformed,
        filename=str(ELI_PATH),
    )

    compile(
        transformed,
        str(ELI_PATH),
        "exec",
    )

    structural_checks(transformed)

    before_lines = source.splitlines()
    after_lines = transformed.splitlines()

    import difflib

    diff = list(
        difflib.ndiff(
            before_lines,
            after_lines,
        )
    )

    added = sum(
        1
        for line in diff
        if line.startswith("+ ")
    )

    removed = sum(
        1
        for line in diff
        if line.startswith("- ")
    )

    if removed != 0:
        raise RuntimeError(
            f"Patch must be insertion-only; removed lines={removed}"
        )

    expected_added = len(
        HELPER_INSERTION.splitlines()
    ) + (
        len(CALL_NEW.splitlines())
        - len(CALL_OLD.splitlines())
    )

    if added != expected_added:
        raise RuntimeError(
            f"Unexpected insertion count: expected {expected_added}, got {added}"
        )

    new_raw = restore_newlines(
        transformed,
        newline,
    )

    after_hash_expected = sha256(
        new_raw
    ).hexdigest()

    print()
    print("=" * 120)
    print("2. GUARDED TRANSFORM")
    print("=" * 120)
    print("eli_scraper.py BEFORE:", before_hash)
    print("Expected insertion-only added lines:", expected_added)
    print("Expected removed lines:", 0)
    print("Computed post-patch SHA256:", after_hash_expected)
    print("Newline style preserved:", repr(newline))
    print("AST parse:", "PASS")
    print("Compile:", "PASS")
    print("Structural checks:", "PASS")

    ELI_PATH.write_bytes(new_raw)

    after_hash_actual = digest(ELI_PATH)

    if after_hash_actual != after_hash_expected:
        raise RuntimeError(
            "Post-write hash mismatch."
        )

    if digest(HTTP_PATH) != EXPECTED_PRE_HASHES["modules/http_client.py"]:
        raise RuntimeError(
            "modules/http_client.py changed unexpectedly."
        )

    print()
    print("=" * 120)
    print("3. POST-WRITE VERIFICATION")
    print("=" * 120)
    print("eli_scraper.py AFTER: ", after_hash_actual)
    print("Insertion-only added lines:", added)
    print("Removed lines:", removed)
    print(
        "RDF scope object/full:",
        "application/rdf+xml" in transformed,
    )
    print(
        "RDF scope tree/full:",
        "application/rdf+xml;notice=tree" in transformed,
    )
    print(
        "Atomic .part then replace:",
        (
            'path.suffix + ".part"' in transformed
            and 'tmp_path.open("wb")' in transformed
            and "iter_content" in transformed
            and "tmp_path.replace(path)" in transformed
        ),
    )
    print(
        "Validated local RDF cache reuse:",
        (
            "if path.is_file():" in HELPER_INSERTION
            and "_validate_rdf_notice_file" in HELPER_INSERTION
        ),
    )
    print(
        "RDF/XML root validation:",
        "_RDF_XML_ROOT" in transformed,
    )
    print(
        "http_client.py unchanged:",
        digest(HTTP_PATH)
        == EXPECTED_PRE_HASHES["modules/http_client.py"],
    )
    print(
        "P4 checkpoint MANIFEST preserved:",
        digest(P4_CHECKPOINT / "MANIFEST.json")
        == EXPECTED_PRE_HASHES["P4/MANIFEST.json"],
    )
    print(
        "P4 checkpoint SHA256SUMS preserved:",
        digest(P4_CHECKPOINT / "SHA256SUMS.txt")
        == EXPECTED_PRE_HASHES["P4/SHA256SUMS.txt"],
    )
    print("Production files modified:", ["modules/eli_scraper.py"])
    print("Network used:", False)

    print()
    print("=" * 120)
    print("4. RESULT")
    print("=" * 120)
    print("Patch applied successfully.")
    print(
        "NEXT_EXPECTED_ELI_SCRAPER_SHA256="
        + after_hash_actual
    )
    print(
        "NEXT STEP: run the dedicated P1-06P5 post-patch GREEN gate."
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
