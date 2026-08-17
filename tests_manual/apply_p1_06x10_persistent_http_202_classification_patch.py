from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "modules" / "eli_scraper.py"
HTTP_CLIENT = ROOT / "modules" / "http_client.py"
RTS_DOWNLOAD = ROOT / "modules" / "rts_download.py"
CONFIG = ROOT / "config.py"

X9_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x9_persistent_http_202_classification_clean_red_pre_patch_20260816"
)

EXPECTED = {
    "eli_scraper_prepatch":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "http_client_x7":
        "d4094a6336e51af80b4e71b84ccc615c8eb1b61f53bfee7156fdbd397e9bda49",

    "rts_download":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "x8_real":
        "303fac3686557130bf06c337d964ecc69501d2a271c019b3c22038bc40c7b26c",

    "x9_clean_red":
        "ce72015e6afaf18ed230ea770341cf7843c70bda5d951e7a2cf74a475d7693c5",

    "x9_checkpoint_script":
        "1eeee0294373f80fb2732d2b54cc3577f9b9bafd2321b46e494b7cf53e3c67fe",

    "x9_manifest":
        "69bdfd4741bd0f2613dbbc2282e2766db602e0878f1950d2a581fbfc3d9de41f",

    "x9_sums":
        "55d42af21e81ec3862fbb6db763612095b27073f762f05b3dd138c21a38f99d9",
}

PATHS = {
    "eli_scraper_prepatch":
        TARGET,

    "http_client_x7":
        HTTP_CLIENT,

    "rts_download":
        RTS_DOWNLOAD,

    "config":
        CONFIG,

    "x8_real":
        ROOT
        / "tests_manual"
        / "test_p1_06x8_real_network_x3_x7_integration.py",

    "x9_clean_red":
        ROOT
        / "tests_manual"
        / "test_p1_06x9_persistent_http_202_classification_clean_red.py",

    "x9_checkpoint_script":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06x9_persistent_http_202_classification_clean_red_pre_patch.py",

    "x9_manifest":
        X9_CHECKPOINT / "MANIFEST.json",

    "x9_sums":
        X9_CHECKPOINT / "SHA256SUMS.txt",
}


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def top_level_nodes(source: str) -> dict[str, str]:
    tree = ast.parse(source)

    result: dict[str, str] = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            result[node.name] = ast.dump(
                node,
                include_attributes=False,
            )

    return result


def find_function(
    tree: ast.Module,
    name: str,
) -> ast.FunctionDef:
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == name
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Expected exactly one {name}(), found {len(matches)}"
        )

    return matches[0]


def is_session_get_assignment(
    node: ast.AST,
) -> bool:
    if not isinstance(node, ast.Assign):
        return False

    if len(node.targets) != 1:
        return False

    target = node.targets[0]

    if not (
        isinstance(target, ast.Name)
        and target.id == "response"
    ):
        return False

    value = node.value

    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Attribute)
        and value.func.attr == "get"
        and isinstance(value.func.value, ast.Name)
        and value.func.value.id == "session"
    )


def function_source(
    source: str,
    node: ast.FunctionDef,
) -> str:
    segment = ast.get_source_segment(
        source,
        node,
    )

    if segment is None:
        raise RuntimeError(
            f"Unable to extract source for {node.name}"
        )

    return segment


def build_candidate(
    source_bytes: bytes,
) -> tuple[
    bytes,
    dict[str, object],
]:
    source = source_bytes.decode("utf-8")
    tree = ast.parse(source)

    function = find_function(
        tree,
        "_find_eli_once",
    )

    function_text = function_source(
        source,
        function,
    )

    prepatch_contract = {
        "function_exists":
            True,

        "contains_session_get":
            "session.get(" in function_text,

        "contains_404_logic":
            "status_code == 404"
            in function_text,

        "contains_existing_transient_http_error":
            (
                "requests.HTTPError"
                in function_text
                and "Temporary ELI HTTP"
                in function_text
            ),

        "contains_requests_exception_handling":
            (
                "requests.RequestException"
                in function_text
            ),

        "no_explicit_202_classification_yet":
            (
                "status_code == 202"
                not in function_text
                and "HTTP 202"
                not in function_text
            ),
    }

    failing = [
        name
        for name, passed
        in prepatch_contract.items()
        if not passed
    ]

    if failing:
        raise RuntimeError(
            "Prepatch _find_eli_once contract failures: "
            + repr(failing)
        )

    assignments = [
        node
        for node in ast.walk(function)
        if is_session_get_assignment(node)
    ]

    if len(assignments) != 1:
        raise RuntimeError(
            "Expected exactly one "
            "`response = session.get(...)` "
            f"inside _find_eli_once, found {len(assignments)}"
        )

    response_assign = assignments[0]

    if response_assign.end_lineno is None:
        raise RuntimeError(
            "AST end_lineno unavailable for response assignment"
        )

    raw_lines = source_bytes.splitlines(
        keepends=True
    )

    first_line = raw_lines[
        response_assign.lineno - 1
    ].decode("utf-8")

    indent = first_line[
        : len(first_line)
        - len(first_line.lstrip(" \t"))
    ]

    newline = (
        "\r\n"
        if b"\r\n" in source_bytes
        else "\n"
    )

    insertion = (
        f"{indent}if response.status_code == 202:{newline}"
        f"{indent}    raise requests.HTTPError({newline}"
        f'{indent}        f"Temporary ELI HTTP 202 for {{url}}"{newline}'
        f"{indent}    ){newline}"
        f"{newline}"
    ).encode("utf-8")

    insert_index = (
        response_assign.end_lineno
    )

    candidate_bytes = b"".join(
        raw_lines[:insert_index]
        + [
            insertion,
        ]
        + raw_lines[insert_index:]
    )

    candidate = candidate_bytes.decode(
        "utf-8"
    )

    ast.parse(
        candidate
    )

    candidate_tree = ast.parse(
        candidate
    )

    candidate_function = find_function(
        candidate_tree,
        "_find_eli_once",
    )

    candidate_function_text = function_source(
        candidate,
        candidate_function,
    )

    structural = {
        "inserted_after_session_get":
            (
                candidate_function_text.index(
                    "response = session.get("
                )
                < candidate_function_text.index(
                    "status_code == 202"
                )
            ),

        "202_branch_exactly_once":
            candidate_function_text.count(
                "status_code == 202"
            )
            == 1,

        "202_raises_requests_http_error":
            (
                'f"Temporary ELI HTTP 202 for {url}"'
                in candidate_function_text
                and "raise requests.HTTPError("
                in candidate_function_text
            ),

        "404_logic_preserved":
            "status_code == 404"
            in candidate_function_text,

        "existing_transient_logic_preserved":
            "Temporary ELI HTTP"
            in candidate_function_text,

        "request_exception_handling_preserved":
            "requests.RequestException"
            in candidate_function_text,

        "no_celex_specific_logic":
            "32014R0526"
            not in candidate_function_text,
    }

    structural_failures = [
        name
        for name, passed
        in structural.items()
        if not passed
    ]

    if structural_failures:
        raise RuntimeError(
            "Candidate structural failures: "
            + repr(structural_failures)
        )

    return (
        candidate_bytes,
        {
            "prepatch_contract":
                prepatch_contract,

            "structural":
                structural,

            "response_assignment_lineno":
                response_assign.lineno,

            "response_assignment_end_lineno":
                response_assign.end_lineno,
        },
    )


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X10 - APPLY MINIMAL PERSISTENT HTTP 202 ELI CLASSIFICATION PATCH"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH + X9 CHECKPOINT GATES")
    print("=" * 120)

    for name, expected in EXPECTED.items():
        path = PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        passed = actual == expected

        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )
        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Hash mismatch: {name}"
            )

    source_bytes = TARGET.read_bytes()
    source = source_bytes.decode("utf-8")

    before_nodes = top_level_nodes(
        source
    )

    print()
    print("=" * 120)
    print("2. BUILD PATCHED CANDIDATE IN MEMORY")
    print("=" * 120)

    candidate_bytes, anatomy = build_candidate(
        source_bytes
    )

    candidate = candidate_bytes.decode(
        "utf-8"
    )

    candidate_hash = sha256(
        candidate_bytes
    ).hexdigest()

    print(
        "Response assignment line:",
        anatomy[
            "response_assignment_lineno"
        ],
    )
    print(
        "Response assignment end line:",
        anatomy[
            "response_assignment_end_lineno"
        ],
    )

    for name, passed in (
        anatomy[
            "prepatch_contract"
        ]
    ).items():
        print(
            f"prepatch_{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        "Candidate syntax => PASS"
    )
    print(
        "Candidate eli_scraper.py SHA256:",
        candidate_hash,
    )

    print()
    print("=" * 120)
    print("3. PATCH SCOPE ASSERTIONS")
    print("=" * 120)

    after_nodes = top_level_nodes(
        candidate
    )

    before_names = set(
        before_nodes
    )
    after_names = set(
        after_nodes
    )

    changed = sorted(
        name
        for name in (
            before_names
            & after_names
        )
        if before_nodes[name]
        != after_nodes[name]
    )

    added = sorted(
        after_names
        - before_names
    )

    removed = sorted(
        before_names
        - after_names
    )

    checks = {
        "only_find_eli_once_changed":
            changed
            == [
                "_find_eli_once",
            ],

        "no_top_level_nodes_added":
            added
            == [],

        "no_top_level_nodes_removed":
            removed
            == [],

        **anatomy[
            "structural"
        ],

        "http_client_x7_untouched":
            digest(
                HTTP_CLIENT
            )
            == EXPECTED[
                "http_client_x7"
            ],

        "rts_download_untouched":
            digest(
                RTS_DOWNLOAD
            )
            == EXPECTED[
                "rts_download"
            ],

        "config_untouched":
            digest(
                CONFIG
            )
            == EXPECTED[
                "config"
            ],

        "x9_checkpoint_still_sealed":
            (
                digest(
                    X9_CHECKPOINT
                    / "MANIFEST.json"
                )
                == EXPECTED[
                    "x9_manifest"
                ]
                and digest(
                    X9_CHECKPOINT
                    / "SHA256SUMS.txt"
                )
                == EXPECTED[
                    "x9_sums"
                ]
            ),
    }

    print(
        "Changed top-level nodes:",
        changed,
    )
    print(
        "Added top-level nodes:",
        added,
    )
    print(
        "Removed top-level nodes:",
        removed,
    )

    for name, passed in checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    failing = [
        name
        for name, passed
        in checks.items()
        if not passed
    ]

    if failing:
        raise RuntimeError(
            "Patch scope failures: "
            + repr(failing)
        )

    print()
    print("=" * 120)
    print("4. ATOMIC WRITE")
    print("=" * 120)

    tmp_path = TARGET.with_name(
        TARGET.name
        + ".p1_06x10.tmp"
    )

    if tmp_path.exists():
        tmp_path.unlink()

    tmp_path.write_bytes(
        candidate_bytes
    )

    temp_hash = digest(
        tmp_path
    )

    print(
        "Temporary candidate SHA256:",
        temp_hash,
    )

    if temp_hash != candidate_hash:
        tmp_path.unlink(
            missing_ok=True
        )
        raise RuntimeError(
            "Temporary candidate hash mismatch"
        )

    # Syntax is validated before replacing production.
    compile(
        candidate,
        str(TARGET),
        "exec",
    )

    tmp_path.replace(
        TARGET
    )

    post_hash = digest(
        TARGET
    )

    print(
        "Patched production SHA256:",
        post_hash,
    )

    if post_hash != candidate_hash:
        raise RuntimeError(
            "Post-write target hash mismatch"
        )

    print()
    print("=" * 120)
    print("5. POST-WRITE SAFETY ASSERTIONS")
    print("=" * 120)

    post_source = TARGET.read_text(
        encoding="utf-8"
    )

    post_tree = ast.parse(
        post_source
    )

    post_function = find_function(
        post_tree,
        "_find_eli_once",
    )

    post_function_text = function_source(
        post_source,
        post_function,
    )

    post_checks = {
        "candidate_hash_exact":
            post_hash
            == candidate_hash,

        "production_compiles":
            True,

        "202_branch_present_once":
            post_function_text.count(
                "status_code == 202"
            )
            == 1,

        "202_branch_uses_existing_http_error_family":
            (
                'f"Temporary ELI HTTP 202 for {url}"'
                in post_function_text
                and "raise requests.HTTPError("
                in post_function_text
            ),

        "404_semantics_still_present":
            "status_code == 404"
            in post_function_text,

        "ambiguous_200_path_not_rewritten":
            (
                "Successful ELI response contains no "
                "eli:LegalResource metadata"
                in post_source
            ),

        "http_client_x7_still_frozen":
            digest(
                HTTP_CLIENT
            )
            == EXPECTED[
                "http_client_x7"
            ],

        "rts_download_still_frozen":
            digest(
                RTS_DOWNLOAD
            )
            == EXPECTED[
                "rts_download"
            ],

        "config_still_frozen":
            digest(
                CONFIG
            )
            == EXPECTED[
                "config"
            ],

        "x9_checkpoint_seals_preserved":
            (
                digest(
                    X9_CHECKPOINT
                    / "MANIFEST.json"
                )
                == EXPECTED[
                    "x9_manifest"
                ]
                and digest(
                    X9_CHECKPOINT
                    / "SHA256SUMS.txt"
                )
                == EXPECTED[
                    "x9_sums"
                ]
            ),

        "celex_specific_logic_absent":
            "32014R0526"
            not in post_function_text,
    }

    for name, passed in post_checks.items():
        print(
            f"{name} => "
            f"{'PASS' if passed else 'FAIL'}"
        )

    post_failing = [
        name
        for name, passed
        in post_checks.items()
        if not passed
    ]

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        post_failing,
    )

    print(
        "Overall P1-06X10 patch application:",
        "GREEN"
        if not post_failing
        else "RED",
    )

    print(
        "Pre-patch eli_scraper SHA256:",
        EXPECTED[
            "eli_scraper_prepatch"
        ],
    )

    print(
        "Post-patch eli_scraper SHA256:",
        post_hash,
    )

    print(
        "http_client modified:",
        False,
    )

    print(
        "rts_download modified:",
        False,
    )

    print(
        "config modified:",
        False,
    )

    print(
        "Next required gate: "
        "P1-06X10 post-patch persistent HTTP 202 "
        "classification behavioral regression"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return (
        0
        if not post_failing
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
