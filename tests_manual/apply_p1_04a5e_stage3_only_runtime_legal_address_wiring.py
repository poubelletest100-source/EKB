from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

CHUNKING = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

BACKUP = ROOT / "modules" / "chunking.py.bak_p1_04a5e_runtime_pre_wiring"

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_04a5d_stage3_only_equivalence_green_pre_runtime_wiring_patch_20260816"
)

CHECKPOINT_MANIFEST = CHECKPOINT / "MANIFEST.json"
CHECKPOINT_SUMS = CHECKPOINT / "SHA256SUMS.txt"

A5D2 = (
    ROOT
    / "tests_manual"
    / "test_p1_04a5d2_heading_parser_portability_anatomy.py"
)

EXPECTED = {
    "chunking_pre":
        "c5a6abcbe5cded117802160defa67a016d9407f8b6ecd63240793222d0d2ff5b",
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "checkpoint_manifest":
        "d789b2d273fbef125c7fcbec43b2f38393c2dfabf7e76f3f5dad7699beaf7e68",
    "checkpoint_sums":
        "246216a69aaf18341b411b19530cae24fe8fedf910846c9a60fe21a1c5d4b0ff",
    "a5d2":
        "67309a899d2f1698fbd17595c1b01944a1ea69af6f6ee9925635d5b45c508c5e",
}

HELPER_BLOCK = '\n_STAGE3_LEVEL_KEY_RE = re.compile(\n    r"^level\\s+(?P<level>\\d+)$",\n    re.IGNORECASE,\n)\n\n_STAGE3_STRUCTURE_HEADING_RE = re.compile(\n    r"""\n    ^\n    (?P<kind>\n        PART\n        |\n        TITLE\n        |\n        CHAPTER\n        |\n        SECTION\n        |\n        SUB[\\s-]*SECTION\n    )\n    \\s*\n    (?:[-–—]\\s*)?\n    (?P<identifier>\n        \\d+[A-Za-z]?\n        |\n        [IVXLCDM]+[A-Za-z]?\n        |\n        [A-Za-z]+\n    )\n    \\b\n    """,\n    re.IGNORECASE | re.VERBOSE,\n)\n\n_STAGE3_ROMAN_RE = re.compile(\n    r"^[IVXLCDM]+$",\n    re.IGNORECASE,\n)\n\n_STAGE3_PART_WORDS = {\n    "ONE": "1",\n    "TWO": "2",\n    "THREE": "3",\n    "FOUR": "4",\n    "FIVE": "5",\n    "SIX": "6",\n    "SEVEN": "7",\n    "EIGHT": "8",\n    "NINE": "9",\n    "TEN": "10",\n    "ELEVEN": "11",\n    "TWELVE": "12",\n}\n\n\ndef _strip_stage3_heading_title(value: str) -> str:\n    """Remove the duplicated Stage3 heading title, preserving the label."""\n    raw = str(value or "").strip()\n\n    if " : " not in raw:\n        return raw\n\n    left, right = raw.split(\n        " : ",\n        1,\n    )\n\n    left = left.strip()\n    right = right.strip()\n\n    if (\n        right\n        and left.casefold().endswith(\n            right.casefold()\n        )\n    ):\n        return left[\n            : len(left) - len(right)\n        ].rstrip()\n\n    return left\n\n\ndef _canonical_stage3_structure_kind(value: str) -> str:\n    """Return the canonical legal-division kind used by legal_addresses."""\n    text = re.sub(\n        r"[^A-Za-z]",\n        "",\n        str(value or ""),\n    ).upper()\n\n    if text == "SUBSECTION":\n        return "SUBSECTION"\n\n    return text\n\n\ndef _stage3_roman_to_int(value: str) -> Optional[int]:\n    """Convert a Roman numeral used in a Stage3 structural heading."""\n    text = str(value or "").upper()\n\n    if not _STAGE3_ROMAN_RE.fullmatch(text):\n        return None\n\n    values = {\n        "I": 1,\n        "V": 5,\n        "X": 10,\n        "L": 50,\n        "C": 100,\n        "D": 500,\n        "M": 1000,\n    }\n\n    total = 0\n    previous = 0\n\n    for char in reversed(text):\n        current = values[char]\n\n        if current < previous:\n            total -= current\n        else:\n            total += current\n            previous = current\n\n    return total if total > 0 else None\n\n\ndef _normalize_stage3_structure_identifier(\n    kind: str,\n    value: str,\n) -> str:\n    """Normalize one Stage3 structural identifier."""\n    text = str(value or "").strip().upper()\n\n    numeric = re.fullmatch(\n        r"0*(\\d+)([A-Z]?)",\n        text,\n    )\n\n    if numeric is not None:\n        return (\n            str(int(numeric.group(1)))\n            + numeric.group(2)\n        )\n\n    if kind == "PART":\n        if text in _STAGE3_PART_WORDS:\n            return _STAGE3_PART_WORDS[text]\n\n        roman = _stage3_roman_to_int(text)\n\n        if roman is not None:\n            return str(roman)\n\n    return text\n\n\ndef _parse_stage3_structure_heading(\n    value: str,\n) -> Optional[Tuple[str, str]]:\n    """Parse one persisted Stage3 ``level N`` heading."""\n    label = _strip_stage3_heading_title(\n        value\n    )\n\n    match = _STAGE3_STRUCTURE_HEADING_RE.match(\n        label\n    )\n\n    if match is None:\n        return None\n\n    kind = _canonical_stage3_structure_kind(\n        match.group("kind")\n    )\n\n    identifier = _normalize_stage3_structure_identifier(\n        kind,\n        match.group("identifier"),\n    )\n\n    return (\n        kind,\n        identifier,\n    )\n\n\ndef _stage3_structure_path_id(\n    path: Tuple[Tuple[str, str], ...],\n) -> str:\n    """Serialize one Stage3 hierarchy path for legal-address context."""\n    return "/".join(\n        f"{kind.casefold()}={identifier}"\n        for kind, identifier in path\n    )\n\n\ndef _is_stage3_article_document(\n    doc: Dict,\n) -> bool:\n    """Return whether a Stage3 document represents an Article."""\n    metadata = doc.get(\n        "metadata",\n        {},\n    )\n\n    if not isinstance(\n        metadata,\n        dict,\n    ):\n        return False\n\n    return str(\n        metadata.get(\n            "content_type",\n            "article",\n        )\n        or "article"\n    ).casefold() == "article"\n\n\ndef _build_stage3_legal_address_contexts(\n    docs: List[Dict],\n    json_path: Path,\n) -> Tuple[\n    Dict[int, str],\n    Dict[str, Tuple[str, ...]],\n]:\n    """Reconstruct legal-address structure context from Stage3 metadata only.\n\n    ``source_path`` is stored by document index so duplicate Article numbers\n    across different acts cannot collide. ``active_paths`` is grouped by\n    source CELEX, keeping the reconstruction generic even if one input file\n    contains more than one act.\n    """\n    source_path_by_index: Dict[int, str] = {}\n    active_nodes_by_celex: Dict[\n        str,\n        Set[Tuple[Tuple[str, str], ...]],\n    ] = {}\n\n    seen_article_keys: Set[Tuple[str, str]] = set()\n\n    for index, doc in enumerate(docs):\n        if not isinstance(\n            doc,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 document {index} is not a mapping."\n            )\n\n        if not _is_stage3_article_document(\n            doc\n        ):\n            continue\n\n        metadata = doc.get(\n            "metadata",\n            {},\n        )\n\n        if not isinstance(\n            metadata,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 Article document {index} has invalid metadata."\n            )\n\n        source_celex = _source_celex_from_document(\n            doc,\n            json_path,\n        )\n\n        source_article = _source_article_from_document(\n            doc\n        )\n\n        if not source_celex:\n            raise ValueError(\n                f"Stage3 Article document {index} has no source CELEX."\n            )\n\n        if not source_article:\n            raise ValueError(\n                f"Stage3 Article document {index} has no Article identifier."\n            )\n\n        article_key = (\n            source_celex,\n            source_article,\n        )\n\n        if article_key in seen_article_keys:\n            raise ValueError(\n                "Duplicate Stage3 Article identity while building "\n                f"legal-address context: {article_key!r}"\n            )\n\n        seen_article_keys.add(\n            article_key\n        )\n\n        levels = []\n\n        for key, value in metadata.items():\n            match = _STAGE3_LEVEL_KEY_RE.fullmatch(\n                str(key).strip()\n            )\n\n            if match is None:\n                continue\n\n            levels.append(\n                (\n                    int(\n                        match.group(\n                            "level"\n                        )\n                    ),\n                    str(\n                        value\n                        or ""\n                    ),\n                )\n            )\n\n        levels.sort()\n\n        path_parts = []\n\n        for level, raw in levels:\n            parsed = _parse_stage3_structure_heading(\n                raw\n            )\n\n            if parsed is None:\n                raise ValueError(\n                    "Unable to parse Stage3 structure heading "\n                    f"for CELEX={source_celex!r}, "\n                    f"Article={source_article!r}, "\n                    f"level={level}, raw={raw!r}."\n                )\n\n            path_parts.append(\n                parsed\n            )\n\n        path = tuple(\n            path_parts\n        )\n\n        source_path_by_index[\n            index\n        ] = _stage3_structure_path_id(\n            path\n        )\n\n        active_nodes = active_nodes_by_celex.setdefault(\n            source_celex,\n            set(),\n        )\n\n        for path_index in range(\n            len(path)\n        ):\n            active_nodes.add(\n                tuple(\n                    path[\n                        : path_index + 1\n                    ]\n                )\n            )\n\n    active_paths_by_celex = {\n        source_celex:\n            tuple(\n                sorted(\n                    _stage3_structure_path_id(\n                        path\n                    )\n                    for path\n                    in active_nodes\n                )\n            )\n        for source_celex, active_nodes\n        in active_nodes_by_celex.items()\n    }\n\n    return (\n        source_path_by_index,\n        active_paths_by_celex,\n    )\n\n\ndef _extract_stage3_legal_address_occurrences(\n    doc: Dict,\n    *,\n    json_path: Path,\n    source_path: str,\n    active_paths: Tuple[str, ...],\n):\n    """Extract authoritative contextual legal addresses for one Article."""\n    source_text = str(\n        doc.get(\n            "text",\n            "",\n        )\n        or ""\n    )\n\n    source_celex = _source_celex_from_document(\n        doc,\n        json_path,\n    )\n\n    source_article = _source_article_from_document(\n        doc\n    )\n\n    return legal_addresses.extract_internal_reference_occurrences(\n        source_text,\n        source_celex=source_celex,\n        source_article=source_article,\n        legal_scopes=doc.get(\n            "legal_scopes",\n            [],\n        ),\n        structure_context={\n            "source_path":\n                source_path,\n            "active_paths":\n                active_paths,\n        },\n    )\n'

NEW_CHUNK_JSON_FILE = 'def chunk_json_file(\n    json_path: str | Path,\n    output_path: Optional[str | Path] = None,\n) -> List[Dict]:\n    json_path = Path(json_path)\n    docs = json.loads(\n        json_path.read_text(\n            encoding="utf-8"\n        )\n    )\n\n    if not isinstance(\n        docs,\n        list,\n    ):\n        raise ValueError(\n            f"Stage3 JSON must contain a document list: {json_path}"\n        )\n\n    (\n        source_path_by_index,\n        active_paths_by_celex,\n    ) = _build_stage3_legal_address_contexts(\n        docs,\n        json_path,\n    )\n\n    all_chunks = []\n\n    for index, doc in enumerate(docs):\n        if not isinstance(\n            doc,\n            dict,\n        ):\n            raise ValueError(\n                f"Stage3 document {index} is not a mapping."\n            )\n\n        if not _is_stage3_article_document(\n            doc\n        ):\n            all_chunks.extend(\n                chunk_document(\n                    doc\n                )\n            )\n            continue\n\n        source_celex = _source_celex_from_document(\n            doc,\n            json_path,\n        )\n\n        source_path = source_path_by_index[\n            index\n        ]\n\n        active_paths = active_paths_by_celex.get(\n            source_celex,\n            (),\n        )\n\n        occurrences = _extract_stage3_legal_address_occurrences(\n            doc,\n            json_path=json_path,\n            source_path=source_path,\n            active_paths=active_paths,\n        )\n\n        all_chunks.extend(\n            chunk_document(\n                doc,\n                legal_address_occurrences=occurrences,\n            )\n        )\n\n    output_path = (\n        Path(output_path)\n        if output_path is not None\n        else json_path.with_name(\n            json_path.stem\n            + "_chunked.json"\n        )\n    )\n\n    output_path.write_text(\n        json.dumps(\n            all_chunks,\n            indent=2,\n            ensure_ascii=False,\n        ),\n        encoding="utf-8",\n    )\n\n    print(\n        f"[chunking] {len(docs)} élément(s) -> "\n        f"{len(all_chunks)} chunk(s) -> {output_path}"\n    )\n\n    return all_chunks\n'


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def find_top_level_function(
    tree: ast.Module,
    name: str,
) -> ast.FunctionDef:
    matches = [
        node
        for node
        in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
        and node.name
        == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected one top-level {name}(), found {len(matches)}."
        )

    return matches[0]


def dotted_name(node) -> str:
    if isinstance(
        node,
        ast.Name,
    ):
        return node.id

    if isinstance(
        node,
        ast.Attribute,
    ):
        parent = dotted_name(
            node.value
        )

        return (
            f"{parent}.{node.attr}"
            if parent
            else node.attr
        )

    return ""


def validate_pre_patch(
    source: str,
    tree: ast.Module,
) -> None:
    chunk_document = find_top_level_function(
        tree,
        "chunk_document",
    )

    chunk_json_file = find_top_level_function(
        tree,
        "chunk_json_file",
    )

    chunk_document_keywords = {
        argument.arg
        for argument
        in chunk_document.args.kwonlyargs
    }

    if "legal_address_occurrences" not in chunk_document_keywords:
        raise RuntimeError(
            "Pre-patch chunk_document() does not expose "
            "legal_address_occurrences."
        )

    chunk_calls = [
        node
        for node
        in ast.walk(
            chunk_json_file
        )
        if isinstance(
            node,
            ast.Call,
        )
        and dotted_name(
            node.func
        )
        == "chunk_document"
    ]

    if len(chunk_calls) != 1:
        raise RuntimeError(
            "Expected exactly one chunk_document() call in "
            f"chunk_json_file(), found {len(chunk_calls)}."
        )

    if any(
        keyword.arg
        == "legal_address_occurrences"
        for keyword
        in chunk_calls[0].keywords
    ):
        raise RuntimeError(
            "Runtime already passes legal_address_occurrences; "
            "refusing to patch."
        )

    expected_import = (
        "from modules import eli_scraper, legal_references, xml_parser"
    )

    if source.count(
        expected_import
    ) != 1:
        raise RuntimeError(
            "Expected the pre-patch modules import exactly once."
        )

    forbidden = (
        "_build_stage3_legal_address_contexts",
        "_parse_stage3_structure_heading",
        "_extract_stage3_legal_address_occurrences",
    )

    for token in forbidden:
        if token in source:
            raise RuntimeError(
                f"Pre-patch source unexpectedly contains {token}."
            )


def validate_post_patch(
    source: str,
) -> None:
    compile(
        source,
        str(
            CHUNKING
        ),
        "exec",
    )

    tree = ast.parse(
        source,
        filename=str(
            CHUNKING
        ),
    )

    find_top_level_function(
        tree,
        "chunk_document",
    )

    chunk_json_file = find_top_level_function(
        tree,
        "chunk_json_file",
    )

    required_functions = (
        "_strip_stage3_heading_title",
        "_canonical_stage3_structure_kind",
        "_stage3_roman_to_int",
        "_normalize_stage3_structure_identifier",
        "_parse_stage3_structure_heading",
        "_stage3_structure_path_id",
        "_is_stage3_article_document",
        "_build_stage3_legal_address_contexts",
        "_extract_stage3_legal_address_occurrences",
    )

    for name in required_functions:
        find_top_level_function(
            tree,
            name,
        )

    if (
        "from modules import eli_scraper, legal_addresses, "
        "legal_references, xml_parser"
    ) not in source:
        raise RuntimeError(
            "Post-patch legal_addresses import missing."
        )

    extraction_calls = [
        node
        for node
        in ast.walk(
            chunk_json_file
        )
        if isinstance(
            node,
            ast.Call,
        )
        and dotted_name(
            node.func
        )
        == "_extract_stage3_legal_address_occurrences"
    ]

    if len(extraction_calls) != 1:
        raise RuntimeError(
            "Expected exactly one runtime legal-address extraction call."
        )

    wired_chunk_calls = [
        node
        for node
        in ast.walk(
            chunk_json_file
        )
        if isinstance(
            node,
            ast.Call,
        )
        and dotted_name(
            node.func
        )
        == "chunk_document"
        and any(
            keyword.arg
            == "legal_address_occurrences"
            for keyword
            in node.keywords
        )
    ]

    if len(wired_chunk_calls) != 1:
        raise RuntimeError(
            "Expected exactly one Article chunk_document() call "
            "with legal_address_occurrences."
        )

    extractor_function = find_top_level_function(
        tree,
        "_extract_stage3_legal_address_occurrences",
    )

    authoritative_calls = [
        node
        for node
        in ast.walk(
            extractor_function
        )
        if isinstance(
            node,
            ast.Call,
        )
        and dotted_name(
            node.func
        )
        == (
            "legal_addresses."
            "extract_internal_reference_occurrences"
        )
    ]

    if len(authoritative_calls) != 1:
        raise RuntimeError(
            "Authoritative legal-address extraction call missing."
        )

    keywords = {
        keyword.arg
        for keyword
        in authoritative_calls[0].keywords
    }

    required_keywords = {
        "source_celex",
        "source_article",
        "legal_scopes",
        "structure_context",
    }

    if not required_keywords <= keywords:
        raise RuntimeError(
            "Authoritative extraction call lacks required context keywords."
        )


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A5E - APPLY STAGE3-ONLY RUNTIME LEGAL-ADDRESS WIRING"
    )
    print("=" * 120)

    required = (
        CHUNKING,
        LEGAL_ADDRESSES,
        XML_PARSER,
        CHECKPOINT_MANIFEST,
        CHECKPOINT_SUMS,
        A5D2,
    )

    for path in required:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    gates = {
        "live_chunking_pre_patch_exact":
            digest(
                CHUNKING
            )
            == EXPECTED[
                "chunking_pre"
            ],

        "legal_addresses_frozen":
            digest(
                LEGAL_ADDRESSES
            )
            == EXPECTED[
                "legal_addresses"
            ],

        "xml_parser_frozen":
            digest(
                XML_PARSER
            )
            == EXPECTED[
                "xml_parser"
            ],

        "a5d_checkpoint_manifest_exact":
            digest(
                CHECKPOINT_MANIFEST
            )
            == EXPECTED[
                "checkpoint_manifest"
            ],

        "a5d_checkpoint_sums_exact":
            digest(
                CHECKPOINT_SUMS
            )
            == EXPECTED[
                "checkpoint_sums"
            ],

        "a5d2_parser_anatomy_exact":
            digest(
                A5D2
            )
            == EXPECTED[
                "a5d2"
            ],

        "backup_absent":
            not BACKUP.exists(),
    }

    print()
    print("=" * 120)
    print("1. PRE-PATCH GATES")
    print("=" * 120)

    for name, passed in gates.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    if not all(
        gates.values()
    ):
        raise RuntimeError(
            "Pre-patch gate failure; production was not modified."
        )

    original_bytes = CHUNKING.read_bytes()
    original_source = original_bytes.decode(
        "utf-8"
    )

    tree = ast.parse(
        original_source,
        filename=str(
            CHUNKING
        ),
    )

    validate_pre_patch(
        original_source,
        tree,
    )

    chunk_json_file = find_top_level_function(
        tree,
        "chunk_json_file",
    )

    lines = original_source.splitlines(
        keepends=True
    )

    prefix = "".join(
        lines[
            : chunk_json_file.lineno - 1
        ]
    )

    suffix = "".join(
        lines[
            chunk_json_file.end_lineno :
        ]
    )

    patched_source = (
        prefix
        + HELPER_BLOCK.lstrip(
            "\n"
        )
        + "\n\n"
        + NEW_CHUNK_JSON_FILE
        + "\n"
        + suffix.lstrip(
            "\n"
        )
    )

    old_import = (
        "from modules import eli_scraper, legal_references, xml_parser"
    )

    new_import = (
        "from modules import eli_scraper, legal_addresses, "
        "legal_references, xml_parser"
    )

    patched_source = patched_source.replace(
        old_import,
        new_import,
        1,
    )

    validate_post_patch(
        patched_source
    )

    BACKUP.write_bytes(
        original_bytes
    )

    if digest(
        BACKUP
    ) != EXPECTED[
        "chunking_pre"
    ]:
        BACKUP.unlink(
            missing_ok=True
        )
        raise RuntimeError(
            "Backup SHA mismatch; production was not modified."
        )

    try:
        CHUNKING.write_text(
            patched_source,
            encoding="utf-8",
            newline="",
        )

        written_source = CHUNKING.read_text(
            encoding="utf-8"
        )

        validate_post_patch(
            written_source
        )

        if digest(
            LEGAL_ADDRESSES
        ) != EXPECTED[
            "legal_addresses"
        ]:
            raise RuntimeError(
                "legal_addresses.py changed unexpectedly."
            )

        if digest(
            XML_PARSER
        ) != EXPECTED[
            "xml_parser"
        ]:
            raise RuntimeError(
                "xml_parser.py changed unexpectedly."
            )

    except Exception:
        shutil.copy2(
            BACKUP,
            CHUNKING,
        )
        raise

    post_sha = digest(
        CHUNKING
    )

    print()
    print("=" * 120)
    print("2. PATCH RESULT")
    print("=" * 120)
    print(
        "Pre-patch SHA256:",
        EXPECTED[
            "chunking_pre"
        ],
    )
    print(
        "Post-patch candidate SHA256:",
        post_sha,
    )
    print(
        "Backup:",
        BACKUP,
    )
    print(
        "Backup SHA256:",
        digest(
            BACKUP
        ),
    )
    print(
        "legal_addresses.py SHA256:",
        digest(
            LEGAL_ADDRESSES
        ),
    )
    print(
        "xml_parser.py SHA256:",
        digest(
            XML_PARSER
        ),
    )
    print(
        "Patch applied:",
        True,
    )
    print(
        "Modified production files:",
        [
            "modules/chunking.py"
        ],
    )
    print(
        "Network used:",
        False,
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
