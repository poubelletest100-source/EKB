from __future__ import annotations

from collections import Counter
from dataclasses import fields, is_dataclass
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


SOURCE_CELEX = "32013R0575"

HELPER_TEST = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5b_strict_structure_context_api_contract_red.py"
)

ORACLE_V4 = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b4"
    / "final_reconciled_strict_structure_oracle_v4.json"
)

LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4c1"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "current_annex_semantic_inventory.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "8ad6822114384a75b8c7af1e0ec6d375fab608424061f25c3f92b7288a0acce7"
)

EXPECTED_ORACLE_V4_SHA256 = (
    "12b53a63911da2a08f2942e9d8837cf5ea1e61fa8d78e4c3370a7617a3a99fec"
)

CURRENT_ANNEX = "CURRENT_ANNEX_OUTSIDE_STAGE3_TARGET_UNIVERSE"

ANNEX_RE = re.compile(
    r"^Annex\s+(?P<annex>[IVXLCDM]+|[A-Z]|\d+[A-Za-z]?)$"
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def load_helper():
    spec = importlib.util.spec_from_file_location(
        "p1_03j5b_helper_for_j5c4c1",
        HELPER_TEST,
    )

    if spec is None or spec.loader is None:
        raise RuntimeError(
            "Unable to load J5B helper module."
        )

    module = importlib.util.module_from_spec(
        spec
    )
    sys.modules[
        spec.name
    ] = module
    spec.loader.exec_module(
        module
    )
    return module


def occurrence_view(occurrence) -> dict:
    return {
        "matched_text":
            str(
                occurrence.matched_text
            ),
        "span": [
            int(
                occurrence.char_start
            ),
            int(
                occurrence.char_end
            ),
        ],
        "status":
            str(
                occurrence.resolution_status
            ),
        "targets": [
            str(
                target.canonical_id
            )
            for target
            in occurrence.targets
        ],
        "kind":
            str(
                occurrence.reference_kind
            ),
        "pattern":
            str(
                occurrence.detection_pattern
            ),
        "effective_scope_celex":
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            ),
        "external_target_celex":
            str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            ),
    }


def main() -> int:
    for required in (
        HELPER_TEST,
        ORACLE_V4,
        LEGAL_ADDRESSES,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    production_hash = digest(
        LEGAL_ADDRESSES
    )
    oracle_hash = digest(
        ORACLE_V4
    )

    helper = load_helper()

    oracle = json.loads(
        ORACLE_V4.read_text(
            encoding="utf-8"
        )
    )

    annex_rows = [
        row
        for row
        in oracle.get(
            "rows",
            [],
        )
        if str(
            row.get(
                "final_decision",
                "",
            )
        )
        == CURRENT_ANNEX
    ]

    (
        documents,
        articles,
        article_paths,
        active_paths,
        hierarchy_parse_failures,
    ) = helper.parse_stage3()

    model_fields = []

    if is_dataclass(
        legal_addresses.LegalAddress
    ):
        model_fields = [
            field.name
            for field
            in fields(
                legal_addresses.LegalAddress
            )
        ]
    else:
        annotations = getattr(
            legal_addresses.LegalAddress,
            "__annotations__",
            {},
        )
        model_fields = list(
            annotations
        )

    strict_by_key = {}

    for article, document in articles.items():
        text = str(
            document.get(
                "text",
                "",
            )
        )

        occurrences = (
            legal_addresses.extract_internal_reference_occurrences(
                text,
                source_celex=SOURCE_CELEX,
                source_article=article,
                legal_scopes=document.get(
                    "legal_scopes",
                    [],
                ),
                structure_context={
                    "source_path":
                        helper.path_id(
                            article_paths[
                                article
                            ]
                        ),
                    "active_paths":
                        active_paths,
                },
            )
        )

        for occurrence in occurrences:
            if str(
                occurrence.detection_pattern
            ) != "strict_structure":
                continue

            key = (
                str(
                    article
                ),
                int(
                    occurrence.char_start
                ),
                int(
                    occurrence.char_end
                ),
            )

            strict_by_key[
                key
            ] = occurrence

    annex_distribution = Counter()
    status_distribution = Counter()
    effective_scope_distribution = Counter()

    rows_with_bad_lexeme = []
    missing_occurrence = []
    occurrence_mismatches = []
    model_failures = []
    active_annex_paths = [
        str(
            path
        )
        for path
        in active_paths
        if "annex=" in str(
            path
        ).lower()
    ]

    row_details = []

    for row in annex_rows:
        article = str(
            row[
                "source_article"
            ]
        )
        start = int(
            row[
                "char_start"
            ]
        )
        end = int(
            row[
                "char_end"
            ]
        )
        matched_text = str(
            row[
                "matched_text"
            ]
        )

        normalized_text = matched_text.replace(
            "\xa0",
            " ",
        )

        match = ANNEX_RE.fullmatch(
            normalized_text
        )

        if match is None:
            rows_with_bad_lexeme.append(
                row
            )
            annex_token = ""
        else:
            annex_token = match.group(
                "annex"
            ).upper()

        if annex_token:
            annex_distribution[
                annex_token
            ] += 1

        key = (
            article,
            start,
            end,
        )

        occurrence = strict_by_key.get(
            key
        )

        if occurrence is None:
            missing_occurrence.append(
                row
            )
            continue

        status_distribution[
            str(
                occurrence.resolution_status
            )
        ] += 1

        effective_scope_distribution[
            str(
                getattr(
                    occurrence,
                    "effective_scope_celex",
                    "",
                )
                or ""
            )
        ] += 1

        current_ok = (
            str(
                occurrence.reference_kind
            )
            == "ANNEX"
            and str(
                occurrence.detection_pattern
            )
            == "strict_structure"
            and str(
                occurrence.resolution_status
            )
            == legal_addresses.UNRESOLVED
            and not occurrence.targets
            and not str(
                getattr(
                    occurrence,
                    "external_target_celex",
                    "",
                )
                or ""
            )
        )

        if not current_ok:
            occurrence_mismatches.append(
                {
                    "row":
                        row,
                    "occurrence":
                        occurrence_view(
                            occurrence
                        ),
                }
            )

        model_result = None

        if annex_token:
            try:
                target = legal_addresses.LegalAddress(
                    annex=annex_token
                )

                model_result = {
                    "canonical_id":
                        str(
                            target.canonical_id
                        ),
                    "annex":
                        str(
                            target.annex
                        ),
                }

                expected_canonical_id = (
                    f"annex={annex_token}"
                )

                if (
                    str(
                        target.annex
                    )
                    != annex_token
                    or str(
                        target.canonical_id
                    )
                    != expected_canonical_id
                ):
                    model_failures.append(
                        {
                            "row":
                                row,
                            "annex_token":
                                annex_token,
                            "expected_canonical_id":
                                expected_canonical_id,
                            "model_result":
                                model_result,
                        }
                    )

            except Exception as exc:
                model_failures.append(
                    {
                        "row":
                            row,
                        "annex_token":
                            annex_token,
                        "exception_type":
                            type(
                                exc
                            ).__name__,
                        "exception":
                            str(
                                exc
                            ),
                    }
                )

        row_details.append(
            {
                "source_article":
                    article,
                "matched_text":
                    matched_text,
                "span": [
                    start,
                    end,
                ],
                "canonical_annex":
                    annex_token,
                "current_occurrence":
                    occurrence_view(
                        occurrence
                    ),
                "model_result":
                    model_result,
            }
        )

    distinct_stage3_document_kinds = Counter(
        str(
            document.get(
                "metadata",
                {},
            ).get(
                "document_kind",
                ""
            )
            or document.get(
                "document_kind",
                ""
            )
            or ""
        )
        for document
        in documents
    )

    checks = {
        "production_hash_exact_post_b8c":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "oracle_v4_hash_exact":
            oracle_hash
            == EXPECTED_ORACLE_V4_SHA256,

        "annex_rows_58":
            len(
                annex_rows
            )
            == 58,

        "stage3_documents_738":
            len(
                documents
            )
            == 738,

        "stage3_articles_737":
            len(
                articles
            )
            == 737,

        "hierarchy_parse_failures_0":
            not hierarchy_parse_failures,

        "active_paths_185":
            len(
                active_paths
            )
            == 185,

        "legal_address_has_annex_field":
            "annex"
            in model_fields,

        "all_annex_lexemes_parse":
            not rows_with_bad_lexeme,

        "all_58_have_strict_occurrence":
            not missing_occurrence,

        "all_58_currently_unresolved_targetless":
            not occurrence_mismatches,

        "all_58_model_addresses_construct":
            not model_failures,

        "active_hierarchy_contains_no_annex_paths":
            not active_annex_paths,

        "network_not_used":
            True,
    }

    overall = all(
        checks.values()
    )

    payload = {
        "phase":
            "P1-03J5C4C1",
        "purpose":
            (
                "Read-only semantic inventory for the 58 current-act Annex "
                "references that are outside the Stage3 Article target universe."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
            "oracle_v4_sha256":
                oracle_hash,
        },
        "legal_address_model_fields":
            model_fields,
        "annex_rows":
            len(
                annex_rows
            ),
        "annex_distribution":
            dict(
                sorted(
                    annex_distribution.items()
                )
            ),
        "current_status_distribution":
            dict(
                sorted(
                    status_distribution.items()
                )
            ),
        "effective_scope_distribution":
            dict(
                sorted(
                    effective_scope_distribution.items()
                )
            ),
        "active_annex_paths":
            active_annex_paths,
        "stage3_document_kind_inventory":
            dict(
                sorted(
                    distinct_stage3_document_kinds.items()
                )
            ),
        "rows_with_bad_lexeme":
            rows_with_bad_lexeme,
        "missing_occurrence":
            missing_occurrence,
        "occurrence_mismatches":
            occurrence_mismatches,
        "model_failures":
            model_failures,
        "rows":
            row_details,
        "checks":
            checks,
        "overall_inventory_green":
            overall,
        "production_code_modified":
            False,
        "network_used":
            False,
    }

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    OUTPUT_JSON.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print("=" * 120)
    print(
        "P1-03J5C4C1 - CURRENT ANNEX SEMANTIC INVENTORY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN INPUTS")
    print("=" * 120)
    print(
        "legal_addresses.py SHA256:",
        production_hash,
    )
    print(
        "Oracle V4 SHA256:",
        oracle_hash,
    )
    print(
        "Annex oracle rows:",
        len(
            annex_rows
        ),
    )

    print()
    print("=" * 120)
    print("2. LEGALADDRESS MODEL")
    print("=" * 120)
    print(
        "Fields:",
        model_fields,
    )
    print(
        "Has annex field:",
        "annex" in model_fields,
    )
    print(
        "Model construction failures:",
        len(
            model_failures
        ),
    )

    print()
    print("=" * 120)
    print("3. ANNEX ORACLE / PRODUCTION STATE")
    print("=" * 120)
    print(
        "Annex distribution:",
        dict(
            sorted(
                annex_distribution.items()
            )
        ),
    )
    print(
        "Current status distribution:",
        dict(
            sorted(
                status_distribution.items()
            )
        ),
    )
    print(
        "Effective scope distribution:",
        dict(
            sorted(
                effective_scope_distribution.items()
            )
        ),
    )
    print(
        "Missing strict occurrences:",
        len(
            missing_occurrence
        ),
    )
    print(
        "Current occurrence mismatches:",
        len(
            occurrence_mismatches
        ),
    )

    print()
    print("=" * 120)
    print("4. STAGE3 / HIERARCHY TARGET UNIVERSE")
    print("=" * 120)
    print(
        "Stage3 documents:",
        len(
            documents
        ),
    )
    print(
        "Stage3 Articles:",
        len(
            articles
        ),
    )
    print(
        "Active hierarchy paths:",
        len(
            active_paths
        ),
    )
    print(
        "Active hierarchy annex paths:",
        len(
            active_annex_paths
        ),
    )
    print(
        "Stage3 document kind inventory:",
        dict(
            sorted(
                distinct_stage3_document_kinds.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("5. FIRST ANNEX ROWS")
    print("=" * 120)

    for item in row_details[:20]:
        print(
            item
        )

    print()
    print("=" * 120)
    print("6. ASSERTIONS")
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
    print("7. RESULT")
    print("=" * 120)
    print(
        "Summary JSON:",
        OUTPUT_JSON,
    )
    print(
        "Overall inventory:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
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

    return (
        0
        if overall
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
