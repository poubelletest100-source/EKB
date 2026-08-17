from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


LEGAL_ADDRESSES = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

B6_JSON = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b6"
    / "external_strict_grammar_family_inventory.json"
)

OUTPUT_DIR = (
    ROOT
    / "tests_manual"
    / "test_p1_03j5c4b7b"
)

OUTPUT_JSON = (
    OUTPUT_DIR
    / "explicit_bridge_validator_contract_red.json"
)

EXPECTED_LEGAL_ADDRESSES_SHA256 = (
    "14636292908129dbaf36c09b2b088267e97e0d5461495ad9aff58dd67a666d3d"
)

EXPLICIT_FAMILIES = {
    "DIRECT_STRUCTURE_TO_EXPLICIT_ACT",
    "STRUCTURE_CHAIN_TO_EXPLICIT_ACT",
    "SELECTOR_BRIDGE_TO_EXPLICIT_ACT",
    "FREE_BRIDGE_TO_EXPLICIT_ACT",
}

EXPECTED_FAMILY_COUNTS = Counter(
    {
        "DIRECT_STRUCTURE_TO_EXPLICIT_ACT": 21,
        "STRUCTURE_CHAIN_TO_EXPLICIT_ACT": 14,
        "SELECTOR_BRIDGE_TO_EXPLICIT_ACT": 6,
        "FREE_BRIDGE_TO_EXPLICIT_ACT": 3,
    }
)

NEGATIVE_CONTROLS = {
    "part_eight_definition_bridge":
        ", a financial report within the meaning of Articles 4 and 5 of ",

    "annex_ii_subject_bridge":
        (
            " shall include a reference to derivative instruments for the "
            "transfer of credit risk as mentioned in point (8) of "
        ),
}


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def main() -> int:
    for required in (
        LEGAL_ADDRESSES,
        B6_JSON,
    ):
        if not required.exists():
            raise FileNotFoundError(
                required
            )

    production_hash = digest(
        LEGAL_ADDRESSES
    )

    helper = getattr(
        legal_addresses,
        "_strict_external_bridge_to_explicit_act_kind",
        None,
    )

    if not callable(
        helper
    ):
        raise RuntimeError(
            "_strict_external_bridge_to_explicit_act_kind is unavailable."
        )

    b6 = json.loads(
        B6_JSON.read_text(
            encoding="utf-8"
        )
    )

    rows = list(
        b6.get(
            "rows",
            [],
        )
    )

    explicit_rows = [
        row
        for row in rows
        if str(
            row.get(
                "family",
                "",
            )
        )
        in EXPLICIT_FAMILIES
    ]

    family_counts = Counter(
        str(
            row[
                "family"
            ]
        )
        for row
        in explicit_rows
    )

    accepted = []
    rejected = []

    for row in explicit_rows:
        bridge = str(
            row.get(
                "bridge",
                "",
            )
        )

        result = str(
            helper(
                bridge
            )
            or ""
        )

        item = {
            "source_article":
                str(
                    row[
                        "source_article"
                    ]
                ),
            "matched_text":
                str(
                    row[
                        "matched_text"
                    ]
                ),
            "span":
                list(
                    row[
                        "span"
                    ]
                ),
            "b6_family":
                str(
                    row[
                        "family"
                    ]
                ),
            "bridge":
                bridge,
            "validator_result":
                result,
        }

        if result:
            accepted.append(
                item
            )
        else:
            rejected.append(
                item
            )

    negative_results = {
        name:
            str(
                helper(
                    bridge
                )
                or ""
            )
        for name, bridge
        in NEGATIVE_CONTROLS.items()
    }

    # Small lexical positive controls isolate the terminal-whitespace defect.
    lexical_controls = {
        "direct_of":
            str(
                helper(
                    " of "
                )
                or ""
            ),
        "direct_to":
            str(
                helper(
                    " to "
                )
                or ""
            ),
        "structure_chain":
            str(
                helper(
                    " of Annex I to "
                )
                or ""
            ),
        "commission_implementing":
            str(
                helper(
                    ", Template 3, to Commission Implementing "
                )
                or ""
            ),
    }

    transition_checks = {
        "production_hash_exact_b7":
            production_hash
            == EXPECTED_LEGAL_ADDRESSES_SHA256,

        "b6_rows_50":
            len(
                rows
            )
            == 50,

        "b6_explicit_rows_44":
            len(
                explicit_rows
            )
            == 44,

        "b6_explicit_family_distribution_exact":
            family_counts
            == EXPECTED_FAMILY_COUNTS,

        "negative_part_eight_rejected":
            negative_results[
                "part_eight_definition_bridge"
            ]
            == "",

        "negative_annex_ii_subject_rejected":
            negative_results[
                "annex_ii_subject_bridge"
            ]
            == "",

        "network_not_used":
            True,
    }

    product_contract_checks = {
        "all_44_b6_explicit_bridges_accepted":
            len(
                accepted
            )
            == 44
            and not rejected,

        "direct_of_accepted":
            lexical_controls[
                "direct_of"
            ]
            == "DIRECT",

        "direct_to_accepted":
            lexical_controls[
                "direct_to"
            ]
            == "DIRECT",

        "structure_chain_accepted":
            lexical_controls[
                "structure_chain"
            ]
            == "STRUCTURE_CHAIN",

        "commission_implementing_bridge_accepted":
            bool(
                lexical_controls[
                    "commission_implementing"
                ]
            ),
    }

    transition_green = all(
        transition_checks.values()
    )

    product_green = all(
        product_contract_checks.values()
    )

    overall = (
        transition_green
        and product_green
    )

    payload = {
        "phase":
            "P1-03J5C4B7B",
        "purpose":
            (
                "Focused RED contract for the B7 explicit-act bridge validator. "
                "Replays the exact 44 explicit-after bridges frozen by B6 and "
                "keeps the two known false-external controls rejected."
            ),
        "hashes": {
            "legal_addresses_sha256":
                production_hash,
        },
        "b6_explicit_family_distribution":
            dict(
                sorted(
                    family_counts.items()
                )
            ),
        "accepted_count":
            len(
                accepted
            ),
        "rejected_count":
            len(
                rejected
            ),
        "accepted":
            accepted,
        "rejected":
            rejected,
        "lexical_controls":
            lexical_controls,
        "negative_controls":
            {
                name: {
                    "bridge":
                        NEGATIVE_CONTROLS[
                            name
                        ],
                    "validator_result":
                        result,
                }
                for name, result
                in negative_results.items()
            },
        "transition_checks":
            transition_checks,
        "product_contract_checks":
            product_contract_checks,
        "transition_green":
            transition_green,
        "product_contract_green":
            product_green,
        "overall_diagnostic_green":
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
        "P1-03J5C4B7B - EXPLICIT BRIDGE VALIDATOR CONTRACT (RED)"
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
        "B6 total rows:",
        len(
            rows
        ),
    )
    print(
        "B6 explicit-after rows:",
        len(
            explicit_rows
        ),
    )
    print(
        "Family distribution:",
        dict(
            sorted(
                family_counts.items()
            )
        ),
    )

    print()
    print("=" * 120)
    print("2. VALIDATOR RESULT ON THE 44 B6 BRIDGES")
    print("=" * 120)
    print(
        "Accepted:",
        len(
            accepted
        ),
        "/ 44",
    )
    print(
        "Rejected:",
        len(
            rejected
        ),
        "/ 44",
    )

    print()
    print("First rejected samples:")

    for item in rejected[:20]:
        print(
            item
        )

    print()
    print("=" * 120)
    print("3. LEXICAL POSITIVE CONTROLS")
    print("=" * 120)

    for name, result in lexical_controls.items():
        print(
            name,
            "=>",
            repr(
                result
            ),
        )

    print()
    print("=" * 120)
    print("4. NEGATIVE SAFETY CONTROLS")
    print("=" * 120)

    for name, result in negative_results.items():
        print(
            name,
            "=>",
            repr(
                result
            ),
        )

    print()
    print("=" * 120)
    print("5. TRANSITION ASSERTIONS")
    print("=" * 120)

    for name, passed in transition_checks.items():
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
    print("6. PRODUCT CONTRACT ASSERTIONS")
    print("=" * 120)

    for name, passed in product_contract_checks.items():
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
        "Transition gates:",
        (
            "GREEN"
            if transition_green
            else "RED"
        ),
    )
    print(
        "Bridge product contract:",
        (
            "GREEN"
            if product_green
            else "RED"
        ),
    )
    print(
        "Overall diagnostic:",
        (
            "GREEN"
            if overall
            else "RED"
        ),
    )
    print(
        "Expected at B7 pre-bridge-fix state: RED"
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
