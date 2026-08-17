from __future__ import annotations

from dataclasses import fields, is_dataclass
from hashlib import sha256
import inspect
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


TARGET = ROOT / "modules" / "legal_addresses.py"

EXPECTED_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

NAMES = (
    "InternalReferenceOccurrence",
    "_strict_segment_in_resolved_external_scope",
    "_strict_structure_candidates",
    "_resolve_pronominal_external_target",
    "_effective_scope_for_occurrence",
    "_apply_legal_scopes",
    "_collect_external_phrase_bindings",
    "_apply_external_phrase_bindings",
    "extract_internal_reference_occurrences",
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def source_for(name: str) -> str:
    obj = getattr(
        legal_addresses,
        name,
        None,
    )

    if obj is None:
        return ""

    try:
        return inspect.getsource(
            obj
        )
    except (
        OSError,
        TypeError,
    ):
        return ""


def signature_for(name: str) -> str:
    obj = getattr(
        legal_addresses,
        name,
        None,
    )

    if obj is None:
        return ""

    try:
        return str(
            inspect.signature(
                obj
            )
        )
    except (
        TypeError,
        ValueError,
    ):
        return ""


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(
            TARGET
        )

    production_hash = digest(
        TARGET
    )

    occurrence_fields = []

    if is_dataclass(
        legal_addresses.InternalReferenceOccurrence
    ):
        occurrence_fields = [
            field.name
            for field
            in fields(
                legal_addresses.InternalReferenceOccurrence
            )
        ]
    else:
        occurrence_fields = list(
            getattr(
                legal_addresses.InternalReferenceOccurrence,
                "__annotations__",
                {},
            )
        )

    print("=" * 120)
    print(
        "P1-03J5C4D4 - TARGET-AWARE SCOPE OVERRIDE SOURCE ANATOMY"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. FROZEN PRODUCTION")
    print("=" * 120)
    print(
        "legal_addresses.py SHA256:",
        production_hash,
    )
    print(
        "Expected SHA256:",
        EXPECTED_SHA256,
    )
    print(
        "Hash exact:",
        production_hash
        == EXPECTED_SHA256,
    )

    print()
    print("=" * 120)
    print("2. INTERNAL OCCURRENCE MODEL")
    print("=" * 120)
    print(
        "Fields:",
        occurrence_fields,
    )

    for name in NAMES:
        print()
        print("=" * 120)
        print(
            f"3. {name}"
        )
        print("=" * 120)
        print(
            "Signature:",
            signature_for(
                name
            ),
        )
        print(
            source_for(
                name
            )
        )

    print()
    print("=" * 120)
    print("4. PIPELINE ORDER SUMMARY")
    print("=" * 120)

    extract_source = source_for(
        "extract_internal_reference_occurrences"
    )

    ordered_tokens = (
        "_strict_structure_candidates",
        "_apply_legal_scopes",
        "_apply_external_phrase_bindings",
    )

    positions = {
        token:
            extract_source.find(
                token
            )
        for token
        in ordered_tokens
    }

    print(
        "Positions in extract_internal_reference_occurrences:",
        positions,
    )

    print(
        "Order is strict candidates -> legal scopes -> external phrase bindings:",
        (
            positions[
                "_strict_structure_candidates"
            ]
            >= 0
            and positions[
                "_apply_legal_scopes"
            ]
            >= 0
            and positions[
                "_apply_external_phrase_bindings"
            ]
            >= 0
            and positions[
                "_strict_structure_candidates"
            ]
            < positions[
                "_apply_legal_scopes"
            ]
            < positions[
                "_apply_external_phrase_bindings"
            ]
        ),
    )

    print()
    print("=" * 120)
    print("5. DESIGN CONSTRAINTS")
    print("=" * 120)

    has_target_override_field = any(
        field
        in occurrence_fields
        for field
        in (
            "target_celex",
            "target_act_celex",
            "scope_target_celex",
            "scope_override_celex",
            "host_target_celex",
        )
    )

    print(
        "Occurrence already has a dedicated target-act/scope-override field:",
        has_target_override_field,
    )
    print(
        "Occurrence has effective_scope_celex:",
        "effective_scope_celex"
        in occurrence_fields,
    )
    print(
        "Occurrence has external_target_celex:",
        "external_target_celex"
        in occurrence_fields,
    )
    print(
        "_apply_legal_scopes receives text:",
        "text"
        in inspect.signature(
            legal_addresses._apply_legal_scopes
        ).parameters,
    )
    print(
        "_apply_legal_scopes receives source_article:",
        "source_article"
        in inspect.signature(
            legal_addresses._apply_legal_scopes
        ).parameters,
    )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)
    print(
        "Source anatomy:",
        (
            "GREEN"
            if production_hash
            == EXPECTED_SHA256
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
        if production_hash
        == EXPECTED_SHA256
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
