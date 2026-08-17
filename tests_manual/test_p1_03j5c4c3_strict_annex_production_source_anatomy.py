from __future__ import annotations

import ast
from hashlib import sha256
import inspect
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import modules.legal_addresses as legal_addresses


TARGET = ROOT / "modules" / "legal_addresses.py"

EXPECTED_SHA256 = (
    "8ad6822114384a75b8c7af1e0ec6d375fab608424061f25c3f92b7288a0acce7"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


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


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(
            TARGET
        )

    production_hash = digest(
        TARGET
    )

    module_source = TARGET.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        module_source
    )

    function_names = [
        node.name
        for node in tree.body
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        )
    ]

    strict_names = [
        name
        for name in function_names
        if (
            "strict" in name.lower()
            or "structure" in name.lower()
        )
    ]

    candidate_source = source_for(
        "_strict_structure_candidates"
    )

    if not candidate_source:
        raise RuntimeError(
            "_strict_structure_candidates source unavailable."
        )

    candidate_tree = ast.parse(
        candidate_source
    )

    candidate_calls = sorted(
        {
            node.func.id
            for node
            in ast.walk(
                candidate_tree
            )
            if isinstance(
                node,
                ast.Call,
            )
            and isinstance(
                node.func,
                ast.Name,
            )
        }
    )

    related_names = []

    for name in candidate_calls:
        if hasattr(
            legal_addresses,
            name,
        ):
            obj = getattr(
                legal_addresses,
                name,
            )

            if inspect.isfunction(
                obj
            ):
                related_names.append(
                    name
                )

    # Also include likely strict-resolution helpers even if they are not
    # direct calls from the generator itself.
    for name in strict_names:
        lowered = name.lower()

        if any(
            token in lowered
            for token in (
                "resolve",
                "target",
                "candidate",
                "canonical",
                "path",
            )
        ):
            if name not in related_names:
                related_names.append(
                    name
                )

    related_names = sorted(
        set(
            related_names
        )
    )

    print("=" * 120)
    print(
        "P1-03J5C4C3 - STRICT ANNEX PRODUCTION SOURCE ANATOMY"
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
    print("2. STRICT / STRUCTURE FUNCTIONS")
    print("=" * 120)

    for name in strict_names:
        print(
            name
        )

    print()
    print("=" * 120)
    print("3. _strict_structure_candidates DIRECT CALLS")
    print("=" * 120)
    print(
        candidate_calls
    )

    print()
    print("=" * 120)
    print("4. _strict_structure_candidates SOURCE")
    print("=" * 120)
    print(
        candidate_source
    )

    print()
    print("=" * 120)
    print("5. RELATED FUNCTION SOURCES")
    print("=" * 120)

    for name in related_names:
        src = source_for(
            name
        )

        if not src:
            continue

        print()
        print("-" * 120)
        print(
            f"FUNCTION {name}"
        )
        print("-" * 120)
        print(
            src
        )

    print()
    print("=" * 120)
    print("6. ANNEX-SPECIFIC SOURCE LINES")
    print("=" * 120)

    for lineno, line in enumerate(
        module_source.splitlines(),
        start=1,
    ):
        if (
            "ANNEX" in line
            or "annex" in line
        ):
            print(
                f"{lineno:05d}: {line}"
            )

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)
    print(
        "Production code modified:",
        False,
    )
    print(
        "Network used:",
        False,
    )
    print(
        "Source anatomy:",
        (
            "GREEN"
            if production_hash
            == EXPECTED_SHA256
            else "RED"
        ),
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
