from __future__ import annotations

import ast
from hashlib import sha256
import importlib
from pathlib import Path
import py_compile
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "modules" / "http_client.py"
ELI_SCRAPER = ROOT / "modules" / "eli_scraper.py"
RTS_DOWNLOAD = ROOT / "modules" / "rts_download.py"
CONFIG = ROOT / "config.py"

X6_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x6_http_202_transport_retry_clean_red_pre_patch_20260816"
)

EXPECTED = {
    "http_client_prepatch":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "eli_scraper_x3":
        "b8407ca79cdb27af6f32ad87bc7e0b249aa38da63556eb014e761ee909c04004",

    "rts_download":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "config":
        "109a6375258d44c56281af0d280a16a399370fe1ccf1becd5f4b21b6380d0365",

    "x6_clean_red":
        "940f6692dfcf0a0590947defd627243665ba45fe866cbc76849edf78c69a3c06",

    "x6_checkpoint_script":
        "388e7178831514392a384726abc09476f9097408cd5d8f063a37b74ba78c8c57",

    "x6_manifest":
        "244768fd434a14c7fcdf4c47d23a60512baec8fb5ef913e73d5040aae6205d2c",

    "x6_sums":
        "8685f816bd81450d8533fb69259444090238e2b5c82b08faad72a86af54e6325",
}

PATHS = {
    "http_client_prepatch":
        TARGET,

    "eli_scraper_x3":
        ELI_SCRAPER,

    "rts_download":
        RTS_DOWNLOAD,

    "config":
        CONFIG,

    "x6_clean_red":
        ROOT
        / "tests_manual"
        / "test_p1_06x6_http_202_transport_retry_clean_red.py",

    "x6_checkpoint_script":
        ROOT
        / "tests_manual"
        / "checkpoint_p1_06x6_http_202_transport_retry_clean_red_pre_patch.py",

    "x6_manifest":
        X6_CHECKPOINT / "MANIFEST.json",

    "x6_sums":
        X6_CHECKPOINT / "SHA256SUMS.txt",
}


OLD = "        status_forcelist=config.HTTP_RETRY_STATUS,\n"

NEW = (
    "        status_forcelist=tuple(\n"
    "            dict.fromkeys(\n"
    "                (*config.HTTP_RETRY_STATUS, 202)\n"
    "            )\n"
    "        ),\n"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def top_level_signatures(source: str) -> dict[str, str]:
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


def function_source(
    source: str,
    name: str,
) -> str:
    tree = ast.parse(source)

    for node in tree.body:
        if (
            isinstance(node, ast.FunctionDef)
            and node.name == name
        ):
            return (
                ast.get_source_segment(
                    source,
                    node,
                )
                or ""
            )

    raise RuntimeError(
        f"Function not found: {name}"
    )


def assert_prepatch_contract(source: str) -> None:
    build_source = function_source(
        source,
        "build_session",
    )

    required_fragments = [
        "retry = Retry(",
        "total=config.HTTP_MAX_RETRIES,",
        "connect=config.HTTP_MAX_RETRIES,",
        "read=config.HTTP_MAX_RETRIES,",
        "status=config.HTTP_MAX_RETRIES,",
        "backoff_factor=config.HTTP_BACKOFF_FACTOR,",
        "status_forcelist=config.HTTP_RETRY_STATUS,",
        'allowed_methods=frozenset({"GET", "HEAD"}),',
        "respect_retry_after_header=True,",
        "raise_on_status=False,",
        "HTTPAdapter(",
        'session.mount("http://", adapter)',
        'session.mount("https://", adapter)',
    ]

    for fragment in required_fragments:
        if fragment not in build_source:
            raise RuntimeError(
                "Missing prepatch build_session fragment: "
                f"{fragment!r}"
            )

    if "202" in build_source:
        raise RuntimeError(
            "Prepatch build_session unexpectedly already "
            "contains explicit HTTP 202 handling"
        )

    if source.count(OLD) != 1:
        raise RuntimeError(
            "Expected exactly one status_forcelist assignment; "
            f"found {source.count(OLD)}"
        )


def runtime_retry_contract() -> dict[str, object]:
    import modules.http_client as http_client

    http_client = importlib.reload(
        http_client
    )

    session = http_client.build_session(
        None
    )

    try:
        result = {}

        for prefix in (
            "http://",
            "https://",
        ):
            retry = (
                session
                .get_adapter(prefix)
                .max_retries
            )

            result[prefix] = {
                "total":
                    retry.total,

                "connect":
                    retry.connect,

                "read":
                    retry.read,

                "status":
                    retry.status,

                "backoff_factor":
                    retry.backoff_factor,

                "status_forcelist":
                    list(
                        retry.status_forcelist
                    ),

                "allowed_methods":
                    (
                        sorted(
                            retry.allowed_methods
                        )
                        if retry.allowed_methods
                        else None
                    ),

                "respect_retry_after_header":
                    retry.respect_retry_after_header,

                "raise_on_status":
                    retry.raise_on_status,
            }

        return result

    finally:
        session.close()


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X7 - APPLY MINIMAL HTTP 202 SHARED TRANSPORT RETRY PATCH"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH + X6 CHECKPOINT GATES")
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
    source = source_bytes.decode(
        "utf-8"
    )

    print()
    print("=" * 120)
    print("2. PRE-PATCH SOURCE CONTRACT")
    print("=" * 120)

    assert_prepatch_contract(
        source
    )

    print(
        "prepatch_contract => PASS"
    )

    before_ast = top_level_signatures(
        source
    )

    print()
    print("=" * 120)
    print("3. BUILD PATCHED CANDIDATE IN MEMORY")
    print("=" * 120)

    candidate = source.replace(
        OLD,
        NEW,
        1,
    )

    ast.parse(
        candidate
    )

    candidate_bytes = candidate.encode(
        "utf-8"
    )

    candidate_hash = sha256(
        candidate_bytes
    ).hexdigest()

    print(
        "Candidate syntax => PASS"
    )
    print(
        "Candidate http_client.py SHA256:",
        candidate_hash,
    )

    print()
    print("=" * 120)
    print("4. PATCH SCOPE ASSERTIONS")
    print("=" * 120)

    after_ast = top_level_signatures(
        candidate
    )

    before_names = set(
        before_ast
    )
    after_names = set(
        after_ast
    )

    changed = sorted(
        name
        for name in (
            before_names
            & after_names
        )
        if before_ast[name]
        != after_ast[name]
    )

    added = sorted(
        after_names
        - before_names
    )

    removed = sorted(
        before_names
        - after_names
    )

    build_candidate = function_source(
        candidate,
        "build_session",
    )

    checks = {
        "only_build_session_changed":
            changed
            == [
                "build_session",
            ],

        "no_top_level_nodes_added":
            added
            == [],

        "no_top_level_nodes_removed":
            removed
            == [],

        "202_added_to_retry_policy":
            (
                "(*config.HTTP_RETRY_STATUS, 202)"
                in build_candidate
            ),

        "retry_statuses_deduplicated":
            (
                "dict.fromkeys("
                in build_candidate
            ),

        "retry_counts_preserved":
            all(
                fragment
                in build_candidate
                for fragment in [
                    "total=config.HTTP_MAX_RETRIES,",
                    "connect=config.HTTP_MAX_RETRIES,",
                    "read=config.HTTP_MAX_RETRIES,",
                    "status=config.HTTP_MAX_RETRIES,",
                ]
            ),

        "backoff_preserved":
            (
                "backoff_factor=config.HTTP_BACKOFF_FACTOR,"
                in build_candidate
            ),

        "methods_preserved":
            (
                'allowed_methods=frozenset({"GET", "HEAD"}),'
                in build_candidate
            ),

        "retry_after_preserved":
            (
                "respect_retry_after_header=True,"
                in build_candidate
            ),

        "raise_on_status_preserved":
            (
                "raise_on_status=False,"
                in build_candidate
            ),

        "eli_scraper_untouched":
            digest(
                ELI_SCRAPER
            )
            == EXPECTED[
                "eli_scraper_x3"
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

        "celex_specific_logic_absent":
            "32014R0526"
            not in candidate,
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
    print("5. ATOMIC WRITE")
    print("=" * 120)

    tmp_path = TARGET.with_suffix(
        TARGET.suffix
        + ".p1_06x7.tmp"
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

    try:
        py_compile.compile(
            str(tmp_path),
            doraise=True,
        )
    except Exception:
        tmp_path.unlink(
            missing_ok=True
        )
        raise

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
    print("6. POST-WRITE RUNTIME RETRY CONTRACT")
    print("=" * 120)

    runtime = runtime_retry_contract()

    import config

    expected_statuses = list(
        dict.fromkeys(
            (
                *config.HTTP_RETRY_STATUS,
                202,
            )
        )
    )

    print(
        runtime
    )

    post_checks = {
        "candidate_hash_exact":
            post_hash
            == candidate_hash,

        "candidate_compiles":
            True,

        "http_statuses_exact":
            runtime[
                "http://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "https_statuses_exact":
            runtime[
                "https://"
            ][
                "status_forcelist"
            ]
            == expected_statuses,

        "202_runtime_enabled":
            (
                202
                in runtime[
                    "http://"
                ][
                    "status_forcelist"
                ]
                and 202
                in runtime[
                    "https://"
                ][
                    "status_forcelist"
                ]
            ),

        "retry_count_runtime_preserved":
            all(
                runtime[prefix][field]
                == config.HTTP_MAX_RETRIES
                for prefix in (
                    "http://",
                    "https://",
                )
                for field in (
                    "total",
                    "connect",
                    "read",
                    "status",
                )
            ),

        "backoff_runtime_preserved":
            all(
                runtime[prefix][
                    "backoff_factor"
                ]
                == config.HTTP_BACKOFF_FACTOR
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "methods_runtime_preserved":
            all(
                runtime[prefix][
                    "allowed_methods"
                ]
                == [
                    "GET",
                    "HEAD",
                ]
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "retry_after_runtime_preserved":
            all(
                runtime[prefix][
                    "respect_retry_after_header"
                ]
                is True
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "raise_on_status_runtime_preserved":
            all(
                runtime[prefix][
                    "raise_on_status"
                ]
                is False
                for prefix in (
                    "http://",
                    "https://",
                )
            ),

        "eli_scraper_still_frozen":
            digest(
                ELI_SCRAPER
            )
            == EXPECTED[
                "eli_scraper_x3"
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

        "x6_checkpoint_still_sealed":
            (
                digest(
                    X6_CHECKPOINT
                    / "MANIFEST.json"
                )
                == EXPECTED[
                    "x6_manifest"
                ]
                and digest(
                    X6_CHECKPOINT
                    / "SHA256SUMS.txt"
                )
                == EXPECTED[
                    "x6_sums"
                ]
            ),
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
    print("7. RESULT")
    print("=" * 120)

    print(
        "Failing checks:",
        post_failing,
    )

    print(
        "Overall P1-06X7 patch application:",
        "GREEN"
        if not post_failing
        else "RED",
    )

    print(
        "Pre-patch http_client SHA256:",
        EXPECTED[
            "http_client_prepatch"
        ],
    )
    print(
        "Post-patch http_client SHA256:",
        post_hash,
    )
    print(
        "eli_scraper modified:",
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
        "P1-06X7 post-patch HTTP 202 retry behavioral regression"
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
