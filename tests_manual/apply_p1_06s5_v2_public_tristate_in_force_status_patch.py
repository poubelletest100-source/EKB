from __future__ import annotations

import ast
import difflib
from hashlib import sha256
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]

TARGET = (
    ROOT
    / "modules"
    / "eli_scraper.py"
)

PREPATCH_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06s4_public_tristate_in_force_clean_red_pre_patch_20260816"
)

EXPECTED_PRE_HASH = (
    "ce5729f7951db5f61a7ffd4cbc8f813fbed966800361c9d06eb679dc2b66af57"
)

EXPECTED_HTTP_HASH = (
    "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1"
)

EXPECTED_S4_SCRIPT_HASH = (
    "0315f173c1cc4f22c4d960ce8afe897dbea9027b5d09fc977d3416b79a912de5"
)

EXPECTED_S4_CHECKPOINT_SCRIPT_HASH = (
    "05958d3829e9bbb04269e6bbb1b5cbfcd46409916b3d4679af6aafc946060011"
)

EXPECTED_PREPATCH_MANIFEST_HASH = (
    "5f1d8effcf80f6043295313b30dab0495d4873b5b1deda1fb730c2a89f2b1574"
)

EXPECTED_PREPATCH_SUMS_HASH = (
    "c8ecf2182660cc76c3d93a170e7a26be0bc16bb07db2d4ea3d2893b217dcd972"
)


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def node_dump(
    source: str,
    *,
    name: str,
    kind: type[ast.AST],
) -> str:
    tree = ast.parse(
        source
    )

    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            kind,
        )
        and getattr(
            node,
            "name",
            None,
        )
        == name
    ]

    if len(
        matches
    ) != 1:
        raise RuntimeError(
            f"Expected exactly one {kind.__name__} named {name!r}, "
            f"found {len(matches)}"
        )

    return ast.dump(
        matches[
            0
        ],
        include_attributes=False,
    )


def class_contract(
    source: str,
) -> dict[str, object]:
    tree = ast.parse(
        source
    )

    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.ClassDef,
        )
        and node.name
        == "InForceStatus"
    ]

    if len(
        matches
    ) != 1:
        return {
            "present":
                False,

            "bases":
                [],

            "members":
                {},

            "contract_match":
                False,
        }

    node = matches[
        0
    ]

    bases = [
        ast.unparse(
            base
        )
        for base in node.bases
    ]

    members = {}

    for statement in node.body:
        if not isinstance(
            statement,
            ast.Assign,
        ):
            continue

        if len(
            statement.targets
        ) != 1:
            continue

        target = statement.targets[
            0
        ]

        if not isinstance(
            target,
            ast.Name,
        ):
            continue

        if not isinstance(
            statement.value,
            ast.Constant,
        ):
            continue

        members[
            target.id
        ] = statement.value.value

    expected_members = {
        "TRUE":
            "true",

        "FALSE":
            "false",

        "UNKNOWN":
            "unknown",
    }

    return {
        "present":
            True,

        "bases":
            bases,

        "members":
            members,

        "contract_match":
            (
                bases
                == [
                    "str",
                    "Enum",
                ]
                and members
                == expected_members
            ),
    }


def resolver_contract(
    source: str,
) -> dict[str, object]:
    tree = ast.parse(
        source
    )

    matches = [
        node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
        and node.name
        == "get_in_force_status_eli"
    ]

    if len(
        matches
    ) != 1:
        return {
            "present":
                False,

            "returns":
                [],

            "source_checks":
                {},

            "contract_match":
                False,
        }

    node = matches[
        0
    ]

    returns = []

    for child in ast.walk(
        node
    ):
        if not isinstance(
            child,
            ast.Return,
        ):
            continue

        returns.append(
            (
                ast.unparse(
                    child.value
                )
                if child.value
                is not None
                else None
            )
        )

    function_source = ast.get_source_segment(
        source,
        node,
    ) or ""

    source_checks = {
        "returns_true":
            "InForceStatus.TRUE"
            in function_source,

        "returns_false":
            "InForceStatus.FALSE"
            in function_source,

        "returns_unknown":
            "InForceStatus.UNKNOWN"
            in function_source,

        "uses_resource_or_content":
            (
                '.get("resource")'
                in function_source
                and '.get("content")'
                in function_source
            ),

        "recognizes_inforce_inforce":
            "inforce-inforce"
            in function_source,

        "recognizes_inforce_notinforce":
            "inforce-notinforce"
            in function_source,

        "uses_dated_detection":
            "_resource_expression_date(eli_url)"
            in function_source,

        "uses_oj_fallback":
            ' + "/oj"'
            in function_source,

        "uses_raise_for_status":
            function_source.count(
                ".raise_for_status()"
            )
            >= 2,

        "does_not_catch_request_exception":
            "except requests.RequestException"
            not in function_source,

        "uses_legal_resources":
            function_source.count(
                "_legal_resources("
            )
            >= 1,

        "uses_first_meta_lookup":
            function_source.count(
                'attrs={"property": "eli:in_force"}'
            )
            >= 1,

        "status_helper_reused_for_direct_and_oj":
            function_source.count(
                "status_from_soup("
            )
            >= 3,
    }

    return {
        "present":
            True,

        "returns":
            returns,

        "source_checks":
            source_checks,

        "contract_match":
            all(
                source_checks.values()
            ),
    }


def main() -> int:
    print("=" * 120)
    print(
        "P1-06S5 V2 - APPLY ADDITIVE PUBLIC TRI-STATE IN-FORCE STATUS PATCH"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH GATES")
    print("=" * 120)

    gate_paths = {
        "eli_scraper.py":
            TARGET,

        "http_client.py":
            ROOT
            / "modules"
            / "http_client.py",

        "S4 clean RED script":
            ROOT
            / "tests_manual"
            / "test_p1_06s4_public_tristate_in_force_status_clean_red.py",

        "S4 pre-patch checkpoint script":
            ROOT
            / "tests_manual"
            / "checkpoint_p1_06s4_public_tristate_in_force_clean_red_pre_patch.py",

        "S4 pre-patch MANIFEST":
            PREPATCH_CHECKPOINT
            / "MANIFEST.json",

        "S4 pre-patch SHA256SUMS":
            PREPATCH_CHECKPOINT
            / "SHA256SUMS.txt",
    }

    expected_gates = {
        "eli_scraper.py":
            EXPECTED_PRE_HASH,

        "http_client.py":
            EXPECTED_HTTP_HASH,

        "S4 clean RED script":
            EXPECTED_S4_SCRIPT_HASH,

        "S4 pre-patch checkpoint script":
            EXPECTED_S4_CHECKPOINT_SCRIPT_HASH,

        "S4 pre-patch MANIFEST":
            EXPECTED_PREPATCH_MANIFEST_HASH,

        "S4 pre-patch SHA256SUMS":
            EXPECTED_PREPATCH_SUMS_HASH,
    }

    for name, path in gate_paths.items():
        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        expected = expected_gates[
            name
        ]

        passed = (
            actual
            == expected
        )

        print(
            name,
            "=>",
            (
                "PASS"
                if passed
                else "FAIL"
            ),
        )

        print(
            "  SHA256:",
            actual,
        )

        if not passed:
            raise RuntimeError(
                f"Pre-patch gate failed: {name}"
            )

    original_bytes = TARGET.read_bytes()

    try:
        original = original_bytes.decode(
            "utf-8"
        )

    except UnicodeDecodeError as exc:
        raise RuntimeError(
            "eli_scraper.py is not UTF-8"
        ) from exc

    newline = (
        "\r\n"
        if b"\r\n"
        in original_bytes
        else "\n"
    )

    print(
        "Detected newline:",
        repr(
            newline
        ),
    )

    if (
        "class InForceStatus"
        in original
        or "def get_in_force_status_eli"
        in original
    ):
        raise RuntimeError(
            "Tri-state API already present before patch"
        )

    old_public_ast = node_dump(
        original,
        name="is_in_force_eli",
        kind=ast.FunctionDef,
    )

    old_private_ast = node_dump(
        original,
        name="_is_in_force_eli_confirmed",
        kind=ast.FunctionDef,
    )

    print()
    print("=" * 120)
    print("2. GUARDED INSERTION")
    print("=" * 120)

    patched = original

    enum_import = (
        f"from enum import Enum{newline}"
    )

    if re.search(
        r"(?m)^from enum import Enum\s*$",
        patched,
    ):
        raise RuntimeError(
            "Enum import already present unexpectedly"
        )

    future_pattern = re.compile(
        r"(?m)^from __future__ import annotations\s*\r?\n"
    )

    future_match = future_pattern.search(
        patched
    )

    if future_match is not None:
        insert_at = future_match.end()

        patched = (
            patched[
                :insert_at
            ]
            + enum_import
            + patched[
                insert_at:
            ]
        )

        import_insertion_mode = (
            "after_future_import"
        )

    else:
        first_import = re.search(
            r"(?m)^(?:from|import)\s+",
            patched,
        )

        if first_import is None:
            raise RuntimeError(
                "No import anchor found"
            )

        insert_at = first_import.start()

        patched = (
            patched[
                :insert_at
            ]
            + enum_import
            + patched[
                insert_at:
            ]
        )

        import_insertion_mode = (
            "before_first_import"
        )

    anchor_pattern = re.compile(
        r"(?m)^def _is_in_force_eli_confirmed\("
    )

    anchors = list(
        anchor_pattern.finditer(
            patched
        )
    )

    if len(
        anchors
    ) != 1:
        raise RuntimeError(
            "Expected exactly one _is_in_force_eli_confirmed anchor, "
            f"found {len(anchors)}"
        )

    block_lines = [
        "class InForceStatus(str, Enum):",
        '    TRUE = "true"',
        '    FALSE = "false"',
        '    UNKNOWN = "unknown"',
        "",
        "",
        "def get_in_force_status_eli(",
        "    eli_url: str,",
        "    proxies: Optional[dict] = None,",
        "    timeout=None,",
        "    session: Optional[requests.Session] = None,",
        ") -> InForceStatus:",
        "    own_session = session is None",
        "    session = session or build_session(proxies)",
        "",
        "    def status_from_soup(soup: BeautifulSoup) -> InForceStatus:",
        "        if not _legal_resources(soup):",
        "            return InForceStatus.UNKNOWN",
        "",
        "        in_force_meta = soup.find(",
        '            "meta",',
        '            attrs={"property": "eli:in_force"},',
        "        )",
        "",
        "        if in_force_meta is None:",
        "            return InForceStatus.UNKNOWN",
        "",
        "        status = (",
        '            in_force_meta.get("resource")',
        '            or in_force_meta.get("content")',
        '            or ""',
        "        )",
        "",
        "        normalized = str(status).lower()",
        "",
        '        if normalized.endswith("inforce-inforce"):',
        "            return InForceStatus.TRUE",
        "",
        '        if normalized.endswith("inforce-notinforce"):',
        "            return InForceStatus.FALSE",
        "",
        "        return InForceStatus.UNKNOWN",
        "",
        "    try:",
        "        response = session.get(",
        "            eli_url,",
        "            timeout=timeout or config.REQUEST_TIMEOUT,",
        '            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},',
        "        )",
        "        response.raise_for_status()",
        "",
        '        soup = BeautifulSoup(response.text, "lxml")',
        "        direct_status = status_from_soup(soup)",
        "",
        "        if direct_status is not InForceStatus.UNKNOWN:",
        "            return direct_status",
        "",
        "        if _resource_expression_date(eli_url) is None:",
        "            return InForceStatus.UNKNOWN",
        "",
        '        oj_url = eli_url.rstrip("/").rsplit("/", 1)[0] + "/oj"',
        "        oj_response = session.get(",
        "            oj_url,",
        "            timeout=timeout or config.REQUEST_TIMEOUT,",
        '            headers={"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"},',
        "        )",
        "        oj_response.raise_for_status()",
        "",
        '        oj_soup = BeautifulSoup(oj_response.text, "lxml")',
        "        return status_from_soup(oj_soup)",
        "",
        "    finally:",
        "        if own_session:",
        "            session.close()",
        "",
        "",
    ]

    block = newline.join(
        block_lines
    )

    anchor_start = anchors[
        0
    ].start()

    patched = (
        patched[
            :anchor_start
        ]
        + block
        + patched[
            anchor_start:
        ]
    )

    if patched == original:
        raise RuntimeError(
            "Patch produced no change"
        )

    print(
        "Enum import insertion:",
        import_insertion_mode,
    )

    print(
        "Tri-state block insertion:",
        "before _is_in_force_eli_confirmed",
    )

    print()
    print("=" * 120)
    print("3. STRUCTURAL VALIDATION")
    print("=" * 120)

    try:
        compile(
            patched,
            str(
                TARGET
            ),
            "exec",
        )

        compile_ok = True

    except Exception:
        compile_ok = False
        raise

    tree = ast.parse(
        patched
    )

    ast_ok = (
        tree
        is not None
    )

    enum_info = class_contract(
        patched
    )

    resolver_info = resolver_contract(
        patched
    )

    new_public_ast = node_dump(
        patched,
        name="is_in_force_eli",
        kind=ast.FunctionDef,
    )

    new_private_ast = node_dump(
        patched,
        name="_is_in_force_eli_confirmed",
        kind=ast.FunctionDef,
    )

    historical_public_ast_unchanged = (
        old_public_ast
        == new_public_ast
    )

    historical_private_ast_unchanged = (
        old_private_ast
        == new_private_ast
    )

    diff = list(
        difflib.ndiff(
            original.splitlines(),
            patched.splitlines(),
        )
    )

    added_lines = [
        line[
            2:
        ]
        for line
        in diff
        if line.startswith(
            "+ "
        )
    ]

    removed_lines = [
        line[
            2:
        ]
        for line
        in diff
        if line.startswith(
            "- "
        )
    ]

    insertion_only = (
        len(
            removed_lines
        )
        == 0
    )

    validations = {
        "compile_ok":
            compile_ok,

        "ast_ok":
            ast_ok,

        "enum_contract":
            enum_info[
                "contract_match"
            ],

        "resolver_contract":
            resolver_info[
                "contract_match"
            ],

        "historical_public_ast_unchanged":
            historical_public_ast_unchanged,

        "historical_private_ast_unchanged":
            historical_private_ast_unchanged,

        "insertion_only":
            insertion_only,

        "removed_line_count_0":
            len(
                removed_lines
            )
            == 0,

        "enum_import_exactly_once":
            len(
                re.findall(
                    r"(?m)^from enum import Enum\s*$",
                    patched,
                )
            )
            == 1,

        "enum_class_exactly_once":
            len(
                re.findall(
                    r"(?m)^class InForceStatus\(",
                    patched,
                )
            )
            == 1,

        "resolver_exactly_once":
            len(
                re.findall(
                    r"(?m)^def get_in_force_status_eli\(",
                    patched,
                )
            )
            == 1,
    }

    for name, passed in validations.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    print(
        "Added lines:",
        len(
            added_lines
        ),
    )

    print(
        "Removed lines:",
        len(
            removed_lines
        ),
    )

    print(
        "Enum contract:",
        enum_info,
    )

    print(
        "Resolver contract:",
        resolver_info,
    )

    failing = [
        name
        for name, passed
        in validations.items()
        if not passed
    ]

    if failing:
        raise RuntimeError(
            "Structural validation failed: "
            + repr(
                failing
            )
        )

    print()
    print("=" * 120)
    print("4. ATOMIC WRITE")
    print("=" * 120)

    temp_path = TARGET.with_name(
        TARGET.name
        + ".p1_06s5.tmp"
    )

    if temp_path.exists():
        temp_path.unlink()

    temp_path.write_bytes(
        patched.encode(
            "utf-8"
        )
    )

    temp_compile_text = temp_path.read_text(
        encoding="utf-8"
    )

    compile(
        temp_compile_text,
        str(
            temp_path
        ),
        "exec",
    )

    temp_path.replace(
        TARGET
    )

    after_hash = digest(
        TARGET
    )

    if after_hash == EXPECTED_PRE_HASH:
        raise RuntimeError(
            "Post-patch hash unexpectedly equals pre-patch hash"
        )

    print(
        "BEFORE SHA256:",
        EXPECTED_PRE_HASH,
    )

    print(
        "AFTER SHA256:",
        after_hash,
    )

    print(
        "HTTP client SHA256:",
        digest(
            ROOT
            / "modules"
            / "http_client.py"
        ),
    )

    print()
    print("=" * 120)
    print("5. POST-WRITE GUARDS")
    print("=" * 120)

    post_source = TARGET.read_text(
        encoding="utf-8"
    )

    post_checks = {
        "target_hash_changed":
            digest(
                TARGET
            )
            != EXPECTED_PRE_HASH,

        "http_client_unchanged":
            digest(
                ROOT
                / "modules"
                / "http_client.py"
            )
            == EXPECTED_HTTP_HASH,

        "prepatch_manifest_seal_preserved":
            digest(
                PREPATCH_CHECKPOINT
                / "MANIFEST.json"
            )
            == EXPECTED_PREPATCH_MANIFEST_HASH,

        "prepatch_sums_seal_preserved":
            digest(
                PREPATCH_CHECKPOINT
                / "SHA256SUMS.txt"
            )
            == EXPECTED_PREPATCH_SUMS_HASH,

        "enum_contract_present":
            class_contract(
                post_source
            )[
                "contract_match"
            ],

        "resolver_contract_present":
            resolver_contract(
                post_source
            )[
                "contract_match"
            ],

        "historical_public_ast_still_unchanged":
            node_dump(
                post_source,
                name="is_in_force_eli",
                kind=ast.FunctionDef,
            )
            == old_public_ast,

        "historical_private_ast_still_unchanged":
            node_dump(
                post_source,
                name="_is_in_force_eli_confirmed",
                kind=ast.FunctionDef,
            )
            == old_private_ast,
    }

    for name, passed in post_checks.items():
        print(
            f"{name} => "
            + (
                "PASS"
                if passed
                else "FAIL"
            )
        )

    post_failures = [
        name
        for name, passed
        in post_checks.items()
        if not passed
    ]

    if post_failures:
        raise RuntimeError(
            "Post-write validation failed: "
            + repr(
                post_failures
            )
        )

    print()
    print("=" * 120)
    print("6. RESULT")
    print("=" * 120)

    print(
        "P1-06S5 TRI-STATE PATCH APPLIED: GREEN"
    )

    print(
        "Only production file modified:",
        TARGET.relative_to(
            ROOT
        ),
    )

    print(
        "Production network used:",
        False,
    )

    print(
        "Post-patch eli_scraper SHA256:",
        after_hash,
    )

    print(
        "Next gate:",
        (
            "Run a dedicated S5 post-patch behavioral regression "
            "before freezing this hash."
        ),
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
