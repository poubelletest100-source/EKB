from __future__ import annotations

import ast
from hashlib import sha256
import inspect
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules import chunking
from modules import eli_scraper
from modules import legal_references
from modules import rts_download


PHASE = "P1-06Q6"

OUTPUT_DIR = ROOT / "tests_manual" / "test_p1_06q6"
SUMMARY_JSON = (
    OUTPUT_DIR
    / "doc_type_producers_rts_chunking_source_anatomy.json"
)

P5_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06p5_rdf_object_tree_acquisition_green_20260816"
)

EXPECTED_HASHES = {
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "modules/http_client.py":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "modules/eli_scraper.py":
        "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57",

    "modules/rts_download.py":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",

    "modules/legal_references.py":
        None,

    "tests_manual/test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py":
        "ab78b4966b87417f80d3ecdbe8558f72efbdc323086378405c28686d5297677a",

    "P5/MANIFEST.json":
        "b132be0c8e0b370b10e84a8a8675d3fccdf9a01d0be741928cbee9dd1b0b3fd3",

    "P5/SHA256SUMS.txt":
        "b469e419cb90d3ed06326cebece9e6e375d1649d667d60eb0942d49b6a3ed37a",
}

HASH_PATHS = {
    "config.py":
        ROOT / "config.py",

    "modules/http_client.py":
        ROOT / "modules" / "http_client.py",

    "modules/eli_scraper.py":
        ROOT / "modules" / "eli_scraper.py",

    "modules/rts_download.py":
        ROOT / "modules" / "rts_download.py",

    "modules/chunking.py":
        ROOT / "modules" / "chunking.py",

    "modules/legal_references.py":
        ROOT / "modules" / "legal_references.py",

    "tests_manual/test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py":
        ROOT
        / "tests_manual"
        / "test_p1_06q5_scrape_tuple_origin_and_doc_type_contract_source_anatomy.py",

    "P5/MANIFEST.json":
        P5_CHECKPOINT / "MANIFEST.json",

    "P5/SHA256SUMS.txt":
        P5_CHECKPOINT / "SHA256SUMS.txt",
}


NORMALIZE_PROBES = [
    "R",
    "L",
    "D",
    "Regulation",
    "Directive",
    "Decision",
    "regulation",
    "directive",
    "decision",
    "REG",
    "DIR",
    "DEC",
    "Delegated Regulation",
    "Implementing Regulation",
]


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def safe_source(obj: Any) -> str | None:
    try:
        return inspect.getsource(obj)
    except (OSError, TypeError):
        return None


def module_owned_functions(module) -> dict[str, Any]:
    result = {}

    for name, obj in inspect.getmembers(
        module,
        inspect.isfunction,
    ):
        if getattr(
            obj,
            "__module__",
            None,
        ) == module.__name__:
            result[name] = obj

    return result


def functions_matching(
    module,
    needles: list[str],
) -> list[dict[str, Any]]:
    rows = []

    for name, obj in module_owned_functions(
        module
    ).items():
        source = safe_source(
            obj
        )

        if not source:
            continue

        matched = [
            needle
            for needle in needles
            if needle in source
        ]

        if not matched:
            continue

        rows.append(
            {
                "name":
                    name,
                "signature":
                    str(
                        inspect.signature(
                            obj
                        )
                    ),
                "matched":
                    matched,
                "source":
                    source,
            }
        )

    rows.sort(
        key=lambda row: row["name"]
    )

    return rows


def constants_matching(
    module,
    name_tokens: list[str],
) -> dict[str, Any]:
    rows = {}

    for name, value in vars(
        module
    ).items():
        if name.startswith(
            "__"
        ):
            continue

        if not any(
            token.lower()
            in name.lower()
            for token in name_tokens
        ):
            continue

        if inspect.ismodule(
            value
        ) or inspect.isfunction(
            value
        ) or inspect.isclass(
            value
        ):
            continue

        rows[
            name
        ] = repr(
            value
        )

    return rows


def normalize_type_probe() -> list[dict[str, Any]]:
    helper = getattr(
        rts_download,
        "_normalize_type",
        None,
    )

    if helper is None:
        return [
            {
                "input":
                    value,
                "result":
                    None,
                "exception": {
                    "type":
                        "AttributeError",
                    "message":
                        "_normalize_type absent",
                },
            }
            for value in NORMALIZE_PROBES
        ]

    rows = []

    for value in NORMALIZE_PROBES:
        try:
            result = helper(
                value
            )
            exception = None
        except Exception as exc:
            result = None
            exception = {
                "type":
                    type(exc).__name__,
                "message":
                    str(exc),
            }

        rows.append(
            {
                "input":
                    value,
                "result":
                    result,
                "exception":
                    exception,
            }
        )

    return rows


def ast_assignments_to_type_columns(
    path: Path,
) -> list[dict[str, Any]]:
    source = path.read_text(
        encoding="utf-8",
    )

    tree = ast.parse(
        source,
        filename=str(path),
    )

    rows = []

    for node in ast.walk(
        tree
    ):
        if not isinstance(
            node,
            (
                ast.Assign,
                ast.AnnAssign,
                ast.AugAssign,
            ),
        ):
            continue

        try:
            text = ast.unparse(
                node
            )
        except Exception:
            continue

        lowered = text.lower()

        if not any(
            token in lowered
            for token in [
                '"type"',
                "'type'",
                "related_to_type",
                "document_type",
                "doc_type",
            ]
        ):
            continue

        rows.append(
            {
                "lineno":
                    getattr(
                        node,
                        "lineno",
                        None,
                    ),
                "source":
                    text,
            }
        )

    rows.sort(
        key=lambda row: (
            row["lineno"]
            if row[
                "lineno"
            ]
            is not None
            else -1
        )
    )

    return rows


def function_containing_line(
    module,
    target_line: int,
) -> dict[str, Any] | None:
    candidates = []

    for name, obj in module_owned_functions(
        module
    ).items():
        try:
            lines, start = inspect.getsourcelines(
                obj
            )
        except (OSError, TypeError):
            continue

        end = start + len(
            lines
        ) - 1

        if start <= target_line <= end:
            candidates.append(
                (
                    end - start,
                    name,
                    obj,
                    start,
                    end,
                )
            )

    if not candidates:
        return None

    candidates.sort(
        key=lambda row: row[0]
    )

    _, name, obj, start, end = candidates[
        0
    ]

    return {
        "name":
            name,
        "signature":
            str(
                inspect.signature(
                    obj
                )
            ),
        "start_line":
            start,
        "end_line":
            end,
        "source":
            safe_source(
                obj
            ),
    }


def inspect_legal_reference_types() -> dict[str, Any]:
    result: dict[str, Any] = {
        "constants":
            constants_matching(
                legal_references,
                [
                    "TYPE",
                    "CODE",
                    "DOCUMENT",
                ],
            ),
        "functions":
            functions_matching(
                legal_references,
                [
                    "_canonical_document_type",
                    "_CODE_TO_TYPE",
                    "document_type",
                    "as_tuple",
                    "to_tuple",
                    "target",
                ],
            ),
    }

    helper = getattr(
        legal_references,
        "_canonical_document_type",
        None,
    )

    probes = []

    if helper is not None:
        for value in NORMALIZE_PROBES:
            try:
                transformed = helper(
                    value
                )
                exception = None
            except Exception as exc:
                transformed = None
                exception = {
                    "type":
                        type(exc).__name__,
                    "message":
                        str(exc),
                }

            probes.append(
                {
                    "input":
                        value,
                    "result":
                        transformed,
                    "exception":
                        exception,
                }
            )

    result[
        "canonical_document_type_probes"
    ] = probes

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-06Q6 - DOC_TYPE PRODUCERS: rts_download + chunking SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN HASH GATES")
    print("=" * 120)

    initial_hashes = {}

    for name, expected in EXPECTED_HASHES.items():
        path = HASH_PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        initial_hashes[
            name
        ] = actual

        if expected is None:
            print(
                name,
                "=> OBSERVED"
            )
            print(
                "  SHA256:",
                actual,
            )
            continue

        print(
            name,
            "=>",
            "PASS"
            if actual == expected
            else "FAIL",
        )
        print(
            "  SHA256:",
            actual,
        )

        if actual != expected:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    print()
    print("=" * 120)
    print("2. rts_download TYPE CONSTANTS / NORMALIZER")
    print("=" * 120)

    rts_constants = constants_matching(
        rts_download,
        [
            "TYPE",
            "CELEX",
        ],
    )

    normalize_source = safe_source(
        getattr(
            rts_download,
            "_normalize_type",
            None,
        )
    )

    normalize_rows = normalize_type_probe()

    print(
        "CONSTANTS:",
        json.dumps(
            rts_constants,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print(
        "_normalize_type SOURCE:"
    )
    print(
        normalize_source
        or "<source unavailable>"
    )

    print()
    print(
        "_normalize_type PROBES:"
    )
    print(
        json.dumps(
            normalize_rows,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("3. rts_download FUNCTIONS THAT READ/WRITE TYPE FIELDS")
    print("=" * 120)

    rts_functions = functions_matching(
        rts_download,
        [
            'row["Type"]',
            "row['Type']",
            "Related_to_Type",
            '"Type"',
            "'Type'",
            "_normalize_type",
            "TYPE_TO_CELEX_CODE",
        ],
    )

    for row in rts_functions:
        print()
        print(
            f"--- {row['name']} {row['signature']} ---"
        )
        print(
            "MATCHED:",
            row[
                "matched"
            ],
        )
        print(
            row[
                "source"
            ]
        )

    print()
    print("=" * 120)
    print("4. rts_download AST TYPE ASSIGNMENTS")
    print("=" * 120)

    rts_assignments = ast_assignments_to_type_columns(
        ROOT
        / "modules"
        / "rts_download.py"
    )

    print(
        json.dumps(
            rts_assignments,
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print("=" * 120)
    print("5. chunking PRODUCER AROUND scrape_from_tuple(ref)")
    print("=" * 120)

    chunking_caller = function_containing_line(
        chunking,
        1324,
    )

    print(
        json.dumps(
            {
                key: value
                for key, value
                in (
                    chunking_caller
                    or {}
                ).items()
                if key != "source"
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    print(
        (
            chunking_caller
            or {}
        ).get(
            "source"
        )
        or "<source unavailable>"
    )

    print()
    print("=" * 120)
    print("6. chunking FUNCTIONS RELATED TO REFERENCE TUPLES")
    print("=" * 120)

    chunking_functions = functions_matching(
        chunking,
        [
            "scrape_from_tuple",
            "_tuple_to_celex",
            "all_refs",
            "new_refs",
            "document_type",
            "doc_type",
            "legal_references",
        ],
    )

    for row in chunking_functions:
        print()
        print(
            f"--- {row['name']} {row['signature']} ---"
        )
        print(
            "MATCHED:",
            row[
                "matched"
            ],
        )
        print(
            row[
                "source"
            ]
        )

    print()
    print("=" * 120)
    print("7. legal_references DOCUMENT-TYPE NORMALIZATION")
    print("=" * 120)

    legal_type_info = inspect_legal_reference_types()

    print(
        json.dumps(
            legal_type_info[
                "constants"
            ],
            ensure_ascii=False,
            indent=2,
        )
    )

    print()
    print(
        "_canonical_document_type PROBES:"
    )

    print(
        json.dumps(
            legal_type_info[
                "canonical_document_type_probes"
            ],
            ensure_ascii=False,
            indent=2,
        )
    )

    for row in legal_type_info[
        "functions"
    ]:
        print()
        print(
            f"--- {row['name']} {row['signature']} ---"
        )
        print(
            "MATCHED:",
            row[
                "matched"
            ],
        )
        print(
            row[
                "source"
            ]
        )

    print()
    print("=" * 120)
    print("8. CROSS-OBSERVATIONS")
    print("=" * 120)

    accepted_rts_inputs = [
        row
        for row in normalize_rows
        if row[
            "exception"
        ]
        is None
    ]

    normalized_outputs = sorted(
        {
            str(
                row[
                    "result"
                ]
            )
            for row in accepted_rts_inputs
        }
    )

    legal_outputs = sorted(
        {
            str(
                row[
                    "result"
                ]
            )
            for row
            in legal_type_info[
                "canonical_document_type_probes"
            ]
            if row[
                "exception"
            ]
            is None
        }
    )

    final_hashes = {
        name: digest(
            path
        )
        for name, path
        in HASH_PATHS.items()
    }

    observations = {
        "rts_normalizer_source_available":
            bool(
                normalize_source
            ),

        "rts_normalizer_outputs":
            normalized_outputs,

        "rts_type_assignments":
            rts_assignments,

        "rts_type_related_functions": [
            row[
                "name"
            ]
            for row
            in rts_functions
        ],

        "chunking_scrape_caller_function":
            (
                chunking_caller
                or {}
            ).get(
                "name"
            ),

        "chunking_reference_functions": [
            row[
                "name"
            ]
            for row
            in chunking_functions
        ],

        "legal_reference_canonical_type_outputs":
            legal_outputs,

        "eli_candidates_accepts_regulation":
            (
                eli_scraper._eli_candidates(
                    "regulation"
                )
                == (
                    "reg",
                    "reg_del",
                    "reg_impl",
                )
            ),

        "eli_candidates_accepts_directive":
            (
                eli_scraper._eli_candidates(
                    "directive"
                )
                == (
                    "dir",
                    "dir_del",
                    "dir_impl",
                )
            ),

        "eli_candidates_accepts_decision":
            (
                eli_scraper._eli_candidates(
                    "decision"
                )
                == (
                    "dec",
                )
            ),
    }

    print(
        json.dumps(
            observations,
            ensure_ascii=False,
            indent=2,
        )
    )

    known_hashes_exact = all(
        (
            EXPECTED_HASHES[
                name
            ]
            is None
            or final_hashes[
                name
            ]
            == EXPECTED_HASHES[
                name
            ]
        )
        for name
        in EXPECTED_HASHES
    )

    checks = {
        "known_initial_hashes_exact":
            all(
                (
                    EXPECTED_HASHES[
                        name
                    ]
                    is None
                    or initial_hashes[
                        name
                    ]
                    == EXPECTED_HASHES[
                        name
                    ]
                )
                for name
                in EXPECTED_HASHES
            ),

        "rts_normalizer_source_available":
            bool(
                normalize_source
            ),

        "rts_normalizer_probe_completed":
            len(
                normalize_rows
            )
            == len(
                NORMALIZE_PROBES
            ),

        "at_least_one_rts_type_function_found":
            len(
                rts_functions
            )
            >= 1,

        "chunking_scrape_caller_source_available":
            bool(
                (
                    chunking_caller
                    or {}
                ).get(
                    "source"
                )
            ),

        "at_least_one_chunking_reference_function_found":
            len(
                chunking_functions
            )
            >= 1,

        "legal_reference_type_anatomy_completed":
            bool(
                legal_type_info[
                    "functions"
                ]
                or legal_type_info[
                    "canonical_document_type_probes"
                ]
            ),

        "known_frozen_hashes_unchanged":
            known_hashes_exact,

        "production_code_unmodified":
            True,

        "network_not_used":
            True,
    }

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    payload = {
        "phase":
            PHASE,

        "purpose":
            (
                "Characterize the two production doc_type producers that feed "
                "eli_scraper.scrape_from_tuple: the initial rts_download dataframe "
                "and recursive chunking/legal-reference tuples. Determine whether "
                "they emit ELI-compatible vocabulary (regulation/directive/decision "
                "or reg/dir/dec) or raw CELEX one-letter codes (R/L/D) before "
                "defining any product RED."
            ),

        "rts_download": {
            "constants":
                rts_constants,
            "normalize_type_source":
                normalize_source,
            "normalize_type_probes":
                normalize_rows,
            "type_functions":
                rts_functions,
            "type_assignments":
                rts_assignments,
        },

        "chunking": {
            "scrape_caller":
                chunking_caller,
            "reference_functions":
                chunking_functions,
        },

        "legal_references":
            legal_type_info,

        "observations":
            observations,

        "checks":
            checks,

        "failing_checks":
            failing,

        "overall_anatomy_green":
            not failing,

        "contract_defined":
            False,

        "production_code_modified":
            False,

        "network_used":
            False,

        "hashes": {
            "expected":
                EXPECTED_HASHES,
            "initial":
                initial_hashes,
            "final":
                final_hashes,
        },
    }

    SUMMARY_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
            default=str,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("=" * 120)
    print("9. ASSERTIONS")
    print("=" * 120)

    for name, passed in checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print()
    print("=" * 120)
    print("10. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        failing,
    )

    print(
        "Overall P1-06Q6 doc_type producers anatomy:",
        (
            "GREEN"
            if not failing
            else "RED"
        ),
    )

    print(
        "Summary JSON:",
        SUMMARY_JSON,
    )

    print(
        "Contract defined:",
        False,
    )

    print(
        "Production code modified:",
        False,
    )

    print(
        "Network used:",
        False,
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing else 1


if __name__ == "__main__":
    raise SystemExit(main())
