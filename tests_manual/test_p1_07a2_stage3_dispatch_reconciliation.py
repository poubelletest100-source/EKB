from __future__ import annotations

"""
P1-07A2 — STAGE-3 DISPATCH PATH RECONCILIATION

Corrects P1-07A's path reconstruction.

from_xml_to_json signature is:
    from_xml_to_json(mydir, myinputs, mytype="xml")

Therefore the effective document/type path is reconstructed from the
separate arguments instead of treating `mydir` alone as the document folder.

No XML parsing. No JSON/TXT write. No network. No production modification.
"""

from collections import Counter
from hashlib import sha256
import inspect
import json
from pathlib import Path
import re
import sys
from typing import Any

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config
from modules import eli_scraper, xml_parser


EXPECTED_HASHES = {
    "main.py":
        "f5f0a4e6a52b712d10c4e396eb21ade0b65eca72f67de15d8ef83fecf1676969",
    "config.py":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",
    "modules/eli_scraper.py":
        "095ceecbcbdbe7c76a1cf4c3ea8051444a8873f94a89d1b449f70573f2b5b135",
    "modules/xml_parser.py":
        "b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f",
    "modules/chunking.py":
        "a892003185279e980846492de32ecc9cec8181831576b89b26cba2b4b7a9d19a",
}

EVIDENCE = (
    ROOT
    / "tests_manual"
    / "p1_07a2_stage3_dispatch_reconciliation.json"
)

CELEX_FOLDER_RE = re.compile(
    r"^(?P<sector>[03])(?P<year>\d{4})(?P<kind>[RLD])(?P<number>\d{4})",
    re.IGNORECASE,
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT.resolve()))
    except ValueError:
        return str(path.resolve())


def file_count(root: Path, suffix: str | None = None) -> int:
    if not root.is_dir():
        return 0
    files = [
        path
        for path in root.rglob("*")
        if path.is_file()
    ]
    if suffix is not None:
        suffix = suffix.lower()
        files = [
            path
            for path in files
            if path.suffix.lower() == suffix
        ]
    return len(files)


def base_celex_from_name(name: str) -> str | None:
    match = CELEX_FOLDER_RE.match(name)
    if not match:
        return None
    year = match.group("year")
    kind = match.group("kind").upper()
    number = match.group("number")
    return f"3{year}{kind}{number}"


def tuple_to_celex(
    type_name: str,
    year: int,
    number: int,
) -> str:
    helper = getattr(
        eli_scraper,
        "_tuple_to_celex",
        None,
    )
    if callable(helper):
        try:
            value = helper(
                (
                    type_name,
                    int(year),
                    int(number),
                )
            )
            if value:
                return str(value)
        except Exception:
            pass

    mapping = {
        "regulation": "R",
        "directive": "L",
        "decision": "D",
    }

    letter = mapping.get(
        str(type_name).strip().lower()
    )

    if letter is None:
        raise ValueError(
            f"Unsupported document type for CELEX fallback: {type_name!r}"
        )

    return (
        f"3{int(year):04d}"
        f"{letter}"
        f"{int(number):04d}"
    )


def stage2_scope() -> dict[str, Any]:
    path = Path(config.RTS_LINKS_FILE)
    df = pd.read_excel(
        path,
        engine="openpyxl",
    )

    main = (
        df[
            ["Type", "Year", "Number"]
        ]
        .drop_duplicates()
    )
    related = eli_scraper._related_documents(
        df
    )

    all_docs = (
        pd.concat(
            [main, related],
            ignore_index=True,
        )
        .dropna()
        .drop_duplicates()
    )

    tuples = [
        (
            str(row["Type"]),
            int(row["Year"]),
            int(row["Number"]),
        )
        for _, row in all_docs.iterrows()
    ]

    celex = [
        tuple_to_celex(
            type_name,
            year,
            number,
        )
        for type_name, year, number in tuples
    ]

    return {
        "source": rel(path),
        "rows": int(len(df)),
        "unique_main": int(
            len(main.dropna())
        ),
        "unique_related": int(
            len(
                related
                .dropna()
                .drop_duplicates()
            )
        ),
        "unique_total": int(
            len(all_docs)
        ),
        "tuples": tuples,
        "celex": celex,
    }


def capture_root() -> Path:
    original = (
        xml_parser.process_all_regulations_parallel
    )
    captured: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def fake(*args, **kwargs):
        captured.append(
            (args, kwargs)
        )
        return {}

    xml_parser.process_all_regulations_parallel = fake
    try:
        xml_parser.run()
    finally:
        xml_parser.process_all_regulations_parallel = original

    if len(captured) != 1:
        raise RuntimeError(
            "Expected one process_all_regulations_parallel call "
            f"from xml_parser.run(), got {len(captured)}"
        )

    args, kwargs = captured[0]

    if args:
        return Path(args[0])

    if "data_path" in kwargs:
        return Path(kwargs["data_path"])

    raise RuntimeError(
        "Could not resolve data_path from xml_parser.run()"
    )


def capture_dispatch(
    root: Path,
) -> tuple[list[dict[str, Any]], Any]:
    original = xml_parser.from_xml_to_json
    calls: list[dict[str, Any]] = []

    def fake(
        mydir,
        myinputs,
        mytype="xml",
    ):
        mydir_path = Path(mydir)
        doc_root = (
            mydir_path
            / str(myinputs)
        )
        type_root = (
            doc_root
            / str(mytype)
        )

        calls.append(
            {
                "mydir": str(
                    mydir_path.resolve()
                ),
                "myinputs": str(
                    myinputs
                ),
                "mytype": str(
                    mytype
                ),
                "doc_root":
                    str(doc_root.resolve()),
                "doc_root_exists":
                    doc_root.is_dir(),
                "type_root":
                    str(type_root.resolve()),
                "type_root_exists":
                    type_root.is_dir(),
                "xml_files_under_type":
                    file_count(
                        type_root,
                        ".xml",
                    ),
                "all_files_under_doc":
                    file_count(
                        doc_root,
                    ),
                "base_celex":
                    base_celex_from_name(
                        str(myinputs)
                    ),
            }
        )

        return []

    xml_parser.from_xml_to_json = fake

    try:
        summary = (
            xml_parser.process_all_regulations_parallel(
                data_path=root,
                regulation_ids=None,
                n_jobs=1,
                verbose=0,
            )
        )
    finally:
        xml_parser.from_xml_to_json = original

    return calls, summary


def tree_signature(
    root: Path,
) -> list[tuple[str, int, int]]:
    if not root.is_dir():
        return []

    result = []

    for path in sorted(
        (
            item
            for item in root.rglob("*")
            if item.is_file()
        ),
        key=lambda item: str(item).lower(),
    ):
        stat = path.stat()
        result.append(
            (
                str(
                    path.relative_to(root)
                ),
                int(stat.st_size),
                int(stat.st_mtime_ns),
            )
        )

    return result


def main() -> int:
    print("=" * 120)
    print(
        "P1-07A2 — STAGE-3 DISPATCH PATH RECONCILIATION"
    )
    print("=" * 120)

    print()
    print("1. HASH GATES")
    print("-" * 120)

    hashes_ok = True

    for relative, expected in EXPECTED_HASHES.items():
        actual = digest(
            ROOT / relative
        )
        passed = (
            actual == expected
        )
        hashes_ok = (
            hashes_ok
            and passed
        )

        print(
            f"{relative}: "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  expected:",
            expected,
        )
        print(
            "  actual:  ",
            actual,
        )

    if not hashes_ok:
        print(
            "P1-07A2: ABORT — production baseline changed."
        )
        return 2

    root = capture_root()

    print()
    print("2. EFFECTIVE ROOT")
    print("-" * 120)
    print(
        "root:",
        str(root.resolve()),
    )
    print(
        "exists:",
        root.is_dir(),
    )

    if not root.is_dir():
        return 2

    before = tree_signature(
        root
    )

    direct_dirs = sorted(
        [
            path
            for path in root.iterdir()
            if path.is_dir()
        ],
        key=lambda item: item.name.lower(),
    )

    print()
    print("3. DIRECT CHILD DIRECTORIES")
    print("-" * 120)
    print(
        "direct child directories:",
        len(direct_dirs),
    )
    print(
        "hidden direct directories:",
        len(
            [
                path
                for path in direct_dirs
                if path.name.startswith(".")
            ]
        ),
    )

    calls, summary = capture_dispatch(
        root
    )

    print()
    print("4. REAL DISPATCH ARGUMENTS")
    print("-" * 120)
    print(
        "dispatch calls:",
        len(calls),
    )
    print(
        "summary type:",
        type(summary).__name__,
    )

    input_names = [
        call["myinputs"]
        for call in calls
    ]
    duplicate_inputs = sorted(
        [
            name
            for name, count in Counter(
                input_names
            ).items()
            if count > 1
        ]
    )

    missing_doc_roots = [
        call
        for call in calls
        if not call[
            "doc_root_exists"
        ]
    ]
    missing_type_roots = [
        call
        for call in calls
        if not call[
            "type_root_exists"
        ]
    ]
    zero_xml = [
        call
        for call in calls
        if call[
            "xml_files_under_type"
        ]
        == 0
    ]

    print(
        "duplicate myinputs:",
        len(duplicate_inputs),
    )
    print(
        "missing reconstructed doc roots:",
        len(missing_doc_roots),
    )
    print(
        "missing reconstructed type roots:",
        len(missing_type_roots),
    )
    print(
        "dispatches with zero XML:",
        len(zero_xml),
    )
    print(
        "UNIQUE XML files dispatched:",
        sum(
            call[
                "xml_files_under_type"
            ]
            for call in calls
        ),
    )

    print()
    print("First 10 dispatches:")
    for call in calls[:10]:
        print(
            " ",
            call["myinputs"],
            "| type=",
            call["mytype"],
            "| doc_exists=",
            call["doc_root_exists"],
            "| type_exists=",
            call["type_root_exists"],
            "| xml=",
            call["xml_files_under_type"],
        )

    direct_names = {
        path.name
        for path in direct_dirs
        if not path.name.startswith(".")
    }
    dispatch_names = set(
        input_names
    )

    direct_not_dispatched = sorted(
        direct_names
        - dispatch_names
    )
    dispatched_not_direct = sorted(
        dispatch_names
        - direct_names
    )

    print()
    print("5. DIRECT-DIR VS DISPATCH RECONCILIATION")
    print("-" * 120)
    print(
        "non-hidden direct directory names:",
        len(direct_names),
    )
    print(
        "unique dispatched myinputs:",
        len(dispatch_names),
    )
    print(
        "direct dirs not dispatched:",
        len(direct_not_dispatched),
    )
    print(
        "dispatched names not direct dirs:",
        len(dispatched_not_direct),
    )

    if direct_not_dispatched:
        print(
            "direct_not_dispatched sample:",
            direct_not_dispatched[:20],
        )

    if dispatched_not_direct:
        print(
            "dispatched_not_direct sample:",
            dispatched_not_direct[:20],
        )

    scope = stage2_scope()
    expected_celex = set(
        scope["celex"]
    )

    dispatched_base = {
        value
        for value in (
            call[
                "base_celex"
            ]
            for call in calls
        )
        if value is not None
    }

    missing_from_stage3 = sorted(
        expected_celex
        - dispatched_base
    )
    extra_in_stage3 = sorted(
        dispatched_base
        - expected_celex
    )

    print()
    print("6. STAGE-2 259 VS STAGE-3 DISPATCH")
    print("-" * 120)
    print(
        "RTS rows:",
        scope["rows"],
    )
    print(
        "Stage-2 unique main:",
        scope["unique_main"],
    )
    print(
        "Stage-2 unique related:",
        scope["unique_related"],
    )
    print(
        "Stage-2 unique total:",
        scope["unique_total"],
    )
    print(
        "Stage-3 dispatched folders:",
        len(calls),
    )
    print(
        "Stage-3 unique base CELEX derived:",
        len(dispatched_base),
    )
    print(
        "Stage-2 CELEX absent from Stage-3 folders:",
        len(missing_from_stage3),
    )
    print(
        "Stage-3 base CELEX outside Stage-2 scope:",
        len(extra_in_stage3),
    )

    print()
    print(
        "Missing Stage-2 CELEX sample:",
        missing_from_stage3[:30],
    )
    print(
        "Extra Stage-3 CELEX sample:",
        extra_in_stage3[:30],
    )

    print()
    print("7. DISTRIBUTION BY DISPATCHED FOLDER NAME")
    print("-" * 120)

    consolidated = [
        call["myinputs"]
        for call in calls
        if call["myinputs"].startswith(
            "0"
        )
    ]
    oj = [
        call["myinputs"]
        for call in calls
        if call["myinputs"].startswith(
            "3"
        )
    ]
    other = [
        call["myinputs"]
        for call in calls
        if not call["myinputs"].startswith(
            ("0", "3")
        )
    ]

    print(
        "consolidated-style (0...):",
        len(consolidated),
    )
    print(
        "OJ-style (3...):",
        len(oj),
    )
    print(
        "other folder names:",
        len(other),
    )

    print()
    print("8. NON-DESTRUCTIVE ASSERTION")
    print("-" * 120)

    after = tree_signature(
        root
    )
    unchanged = (
        before == after
    )

    print(
        "input file tree unchanged:",
        unchanged,
    )

    report = {
        "test": "P1-07A2",
        "hashes_ok": hashes_ok,
        "root": rel(root),
        "direct_child_dirs":
            [
                path.name
                for path in direct_dirs
            ],
        "dispatch_calls": calls,
        "duplicate_inputs":
            duplicate_inputs,
        "missing_doc_roots":
            missing_doc_roots,
        "missing_type_roots":
            missing_type_roots,
        "zero_xml_dispatches":
            zero_xml,
        "unique_xml_dispatched":
            sum(
                call["xml_files_under_type"]
                for call in calls
            ),
        "direct_not_dispatched":
            direct_not_dispatched,
        "dispatched_not_direct":
            dispatched_not_direct,
        "stage2_scope": {
            key: value
            for key, value in scope.items()
            if key != "tuples"
        },
        "stage3_dispatched_base_celex":
            sorted(
                dispatched_base
            ),
        "stage2_missing_from_stage3":
            missing_from_stage3,
        "stage3_extra_vs_stage2":
            extra_in_stage3,
        "folder_style_counts": {
            "consolidated": len(
                consolidated
            ),
            "oj": len(oj),
            "other": len(other),
        },
        "filesystem_unchanged":
            unchanged,
        "from_xml_to_json_signature":
            str(
                inspect.signature(
                    xml_parser.from_xml_to_json
                )
            ),
    }

    EVIDENCE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    EVIDENCE.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print()
    print("9. RESULT")
    print("-" * 120)

    structural_ok = all(
        (
            hashes_ok,
            len(missing_doc_roots) == 0,
            len(missing_type_roots) == 0,
            len(zero_xml) == 0,
            unchanged,
        )
    )

    print(
        "P1-07A path reconstruction corrected:",
        structural_ok,
    )
    print(
        "Filesystem unchanged:",
        unchanged,
    )
    print(
        "Evidence:",
        rel(EVIDENCE),
    )

    if structural_ok:
        print(
            "P1-07A2: COMPLETE — "
            "Stage-3 dispatch facts reconciled; no production run."
        )
        return 0

    print(
        "P1-07A2: BOUNDARY FAILURE — "
        "do not launch full Stage 3 yet."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
