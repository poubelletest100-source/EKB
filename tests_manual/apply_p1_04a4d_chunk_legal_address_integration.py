from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "chunking.py"
LEGAL_ADDRESSES = ROOT / "modules" / "legal_addresses.py"
XML_PARSER = ROOT / "modules" / "xml_parser.py"

CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_04a4d_red_pre_chunking_patch_20260816"
)

CHECKPOINT_CHUNKING = CHECKPOINT / "modules" / "chunking.py"
BACKUP = ROOT / "modules" / "chunking.py.bak_p1_04a4d"

EXPECTED = {
    "chunking_pre_patch":
        "b94feabd246bf20d3542d59096cb2fa667e791e2e509e0f56bcbb1c3c9097a7a",
    "legal_addresses":
        "c072730a334ac5d5e46f0f46734decbda731e305047117ad6ad07ef9ef6431a7",
    "xml_parser":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
}

NEW_CHUNKING_BLOCK = 'def _legal_address_value(\n    value,\n    name: str,\n    default=None,\n):\n    """Read a legal-address field from either an object or a mapping."""\n    if isinstance(\n        value,\n        dict,\n    ):\n        return value.get(\n            name,\n            default,\n        )\n\n    return getattr(\n        value,\n        name,\n        default,\n    )\n\n\ndef _serialize_legal_address_target(\n    target,\n) -> Dict:\n    """Serialize one LegalAddress without coupling chunking to its module."""\n    field_names = (\n        "article",\n        "paragraph",\n        "subparagraph",\n        "point",\n        "subpoint",\n        "part",\n        "title",\n        "chapter",\n        "section",\n        "subsection",\n        "annex",\n    )\n\n    return {\n        name:\n            _legal_address_value(\n                target,\n                name,\n                None,\n            )\n        for name\n        in field_names\n    }\n\n\ndef _serialize_legal_address_occurrence(\n    occurrence,\n    *,\n    chunk_start: int,\n) -> Dict:\n    """Serialize one authoritative occurrence with source and chunk spans."""\n    source_start = int(\n        _legal_address_value(\n            occurrence,\n            "char_start",\n            -1,\n        )\n    )\n\n    source_end = int(\n        _legal_address_value(\n            occurrence,\n            "char_end",\n            -1,\n        )\n    )\n\n    targets = (\n        _legal_address_value(\n            occurrence,\n            "targets",\n            (),\n        )\n        or ()\n    )\n\n    return {\n        "source_celex":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "source_celex",\n                    "",\n                )\n                or ""\n            ),\n        "source_article":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "source_article",\n                    "",\n                )\n                or ""\n            ),\n        "matched_text":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "matched_text",\n                    "",\n                )\n                or ""\n            ),\n        "source_char_start":\n            source_start,\n        "source_char_end":\n            source_end,\n        "chunk_char_start":\n            source_start\n            - chunk_start,\n        "chunk_char_end":\n            source_end\n            - chunk_start,\n        "resolution_status":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "resolution_status",\n                    "",\n                )\n                or ""\n            ),\n        "targets":\n            [\n                _serialize_legal_address_target(\n                    target\n                )\n                for target\n                in targets\n            ],\n        "reference_kind":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "reference_kind",\n                    "",\n                )\n                or ""\n            ),\n        "detection_pattern":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "detection_pattern",\n                    "",\n                )\n                or ""\n            ),\n        "external_act_text":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "external_act_text",\n                    "",\n                )\n                or ""\n            ),\n        "effective_scope_celex":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "effective_scope_celex",\n                    "",\n                )\n                or ""\n            ),\n        "external_target_celex":\n            str(\n                _legal_address_value(\n                    occurrence,\n                    "external_target_celex",\n                    "",\n                )\n                or ""\n            ),\n    }\n\n\ndef _select_legal_address_owner(\n    occurrence,\n    chunks: List[Dict],\n) -> Dict:\n    """Choose one deterministic fully-containing chunk for an occurrence."""\n    source_start = int(\n        _legal_address_value(\n            occurrence,\n            "char_start",\n            -1,\n        )\n    )\n\n    source_end = int(\n        _legal_address_value(\n            occurrence,\n            "char_end",\n            -1,\n        )\n    )\n\n    candidates = []\n\n    for chunk in chunks:\n        metadata = chunk[\n            "metadata"\n        ]\n\n        chunk_start = int(\n            metadata[\n                "source_char_start"\n            ]\n        )\n\n        chunk_end = int(\n            metadata[\n                "source_char_end"\n            ]\n        )\n\n        if not (\n            chunk_start\n            <= source_start\n            and source_end\n            <= chunk_end\n        ):\n            continue\n\n        left_context = (\n            source_start\n            - chunk_start\n        )\n\n        right_context = (\n            chunk_end\n            - source_end\n        )\n\n        candidates.append(\n            (\n                min(\n                    left_context,\n                    right_context,\n                ),\n                left_context\n                + right_context,\n                -int(\n                    metadata[\n                        "chunk_index"\n                    ]\n                ),\n                chunk,\n            )\n        )\n\n    if not candidates:\n        raise ValueError(\n            "Legal-address occurrence has no fully containing chunk: "\n            f"span=[{source_start}, {source_end})"\n        )\n\n    return max(\n        candidates,\n        key=lambda row: (\n            row[\n                0\n            ],\n            row[\n                1\n            ],\n            row[\n                2\n            ],\n        ),\n    )[\n        3\n    ]\n\n\ndef chunk_document(\n    doc: Dict,\n    chunk_dict: Dict = config.CHUNK_DICT,\n    *,\n    legal_address_occurrences=None,\n) -> List[Dict]:\n    """Chunk a document and optionally project authoritative legal addresses."""\n    splitter = RecursiveCharacterTextSplitter(\n        chunk_size=chunk_dict[\n            "chunk_size"\n        ],\n        chunk_overlap=chunk_dict[\n            "chunk_overlap"\n        ],\n        length_function=len,\n        add_start_index=True,\n    )\n\n    source_text = str(\n        doc.get(\n            "text",\n            "",\n        )\n        or ""\n    )\n\n    split_documents = splitter.create_documents(\n        [\n            source_text\n        ]\n    )\n\n    chunks = []\n\n    for index, split_document in enumerate(\n        split_documents\n    ):\n        text = str(\n            split_document.page_content\n        )\n\n        start = split_document.metadata.get(\n            "start_index"\n        )\n\n        if not isinstance(\n            start,\n            int,\n        ):\n            raise ValueError(\n                "Chunk splitter did not provide an integer start_index "\n                f"for chunk {index}."\n            )\n\n        end = (\n            start\n            + len(\n                text\n            )\n        )\n\n        if (\n            start < 0\n            or end > len(\n                source_text\n            )\n            or source_text[\n                start:\n                end\n            ]\n            != text\n        ):\n            raise ValueError(\n                "Chunk source provenance mismatch "\n                f"for chunk {index}: [{start}, {end})."\n            )\n\n        chunks.append(\n            {\n                "text":\n                    text,\n                "text_length":\n                    len(\n                        text\n                    ),\n                "metadata": {\n                    **doc.get(\n                        "metadata",\n                        {},\n                    ),\n                    "chunk_index":\n                        index,\n                    "chunk_total":\n                        len(\n                            split_documents\n                        ),\n                    "source_char_start":\n                        start,\n                    "source_char_end":\n                        end,\n                    "legal_address_occurrences":\n                        [],\n                },\n            }\n        )\n\n    if legal_address_occurrences is None:\n        return chunks\n\n    for occurrence in legal_address_occurrences:\n        source_start = int(\n            _legal_address_value(\n                occurrence,\n                "char_start",\n                -1,\n            )\n        )\n\n        source_end = int(\n            _legal_address_value(\n                occurrence,\n                "char_end",\n                -1,\n            )\n        )\n\n        matched_text = str(\n            _legal_address_value(\n                occurrence,\n                "matched_text",\n                "",\n            )\n            or ""\n        )\n\n        if (\n            source_start < 0\n            or source_end < source_start\n            or source_end > len(\n                source_text\n            )\n            or source_text[\n                source_start:\n                source_end\n            ]\n            != matched_text\n        ):\n            raise ValueError(\n                "Legal-address source span mismatch: "\n                f"[{source_start}, {source_end}) "\n                f"matched_text={matched_text!r}"\n            )\n\n        owner = _select_legal_address_owner(\n            occurrence,\n            chunks,\n        )\n\n        owner_start = int(\n            owner[\n                "metadata"\n            ][\n                "source_char_start"\n            ]\n        )\n\n        payload = _serialize_legal_address_occurrence(\n            occurrence,\n            chunk_start=owner_start,\n        )\n\n        local_start = int(\n            payload[\n                "chunk_char_start"\n            ]\n        )\n\n        local_end = int(\n            payload[\n                "chunk_char_end"\n            ]\n        )\n\n        if owner[\n            "text"\n        ][\n            local_start:\n            local_end\n        ] != matched_text:\n            raise ValueError(\n                "Legal-address chunk-local span mismatch: "\n                f"chunk={owner[\'metadata\'][\'chunk_index\']} "\n                f"local=[{local_start}, {local_end})"\n            )\n\n        owner[\n            "metadata"\n        ][\n            "legal_address_occurrences"\n        ].append(\n            payload\n        )\n\n    return chunks\n'


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def main() -> int:
    print("=" * 120)
    print(
        "P1-04A4D - APPLY CHUNK LEGAL-ADDRESS INTEGRATION"
    )
    print("=" * 120)

    required = (
        TARGET,
        LEGAL_ADDRESSES,
        XML_PARSER,
        CHECKPOINT_CHUNKING,
    )

    for path in required:
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

    print()
    print("=" * 120)
    print("1. PRE-PATCH GATES")
    print("=" * 120)

    gates = {
        "live_chunking_pre_patch_exact":
            digest(
                TARGET
            )
            == EXPECTED[
                "chunking_pre_patch"
            ],
        "checkpoint_chunking_exact":
            digest(
                CHECKPOINT_CHUNKING
            )
            == EXPECTED[
                "chunking_pre_patch"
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
        "backup_absent":
            not BACKUP.exists(),
    }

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
            "Pre-patch gate failed; refusing to modify production."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source,
        filename=str(
            TARGET
        ),
    )

    functions = [
        node
        for node
        in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
        and node.name
        == "chunk_document"
    ]

    if len(
        functions
    ) != 1:
        raise RuntimeError(
            "Expected exactly one top-level chunk_document function; "
            f"found {len(functions)}."
        )

    node = functions[
        0
    ]

    lines = source.splitlines(
        keepends=True
    )

    start = node.lineno - 1
    end = node.end_lineno

    existing_block = "".join(
        lines[
            start:
            end
        ]
    )

    if (
        "splitter.split_text"
        not in existing_block
        or "legal_address_occurrences"
        in existing_block
        or "add_start_index=True"
        in existing_block
    ):
        raise RuntimeError(
            "chunk_document anatomy differs from frozen pre-patch contract; "
            "refusing to patch."
        )

    patched = (
        "".join(
            lines[
                :start
            ]
        )
        + NEW_CHUNKING_BLOCK
        + "\n"
        + "".join(
            lines[
                end:
            ]
        )
    )

    compile(
        patched,
        str(
            TARGET
        ),
        "exec",
    )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    if digest(
        BACKUP
    ) != EXPECTED[
        "chunking_pre_patch"
    ]:
        raise RuntimeError(
            "Backup hash mismatch; refusing to write patch."
        )

    try:
        TARGET.write_text(
            patched,
            encoding="utf-8",
        )

        compile(
            TARGET.read_text(
                encoding="utf-8"
            ),
            str(
                TARGET
            ),
            "exec",
        )

        new_hash = digest(
            TARGET
        )

        if new_hash == EXPECTED[
            "chunking_pre_patch"
        ]:
            raise RuntimeError(
                "Patch produced no chunking hash change."
            )

        if (
            digest(
                LEGAL_ADDRESSES
            )
            != EXPECTED[
                "legal_addresses"
            ]
            or digest(
                XML_PARSER
            )
            != EXPECTED[
                "xml_parser"
            ]
        ):
            raise RuntimeError(
                "A frozen dependency changed unexpectedly."
            )

    except Exception:
        shutil.copy2(
            BACKUP,
            TARGET,
        )
        raise

    print()
    print("=" * 120)
    print("2. PATCH RESULT")
    print("=" * 120)
    print(
        "Pre-patch SHA256:",
        EXPECTED[
            "chunking_pre_patch"
        ],
    )
    print(
        "Post-patch SHA256:",
        digest(
            TARGET
        ),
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
        "legal_addresses SHA256:",
        digest(
            LEGAL_ADDRESSES
        ),
    )
    print(
        "xml_parser SHA256:",
        digest(
            XML_PARSER
        ),
    )

    print()
    print("=" * 120)
    print("3. RESULT")
    print("=" * 120)
    print(
        "Patch applied:",
        True,
    )
    print(
        "Modified production files:",
        ["modules/chunking.py"],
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
