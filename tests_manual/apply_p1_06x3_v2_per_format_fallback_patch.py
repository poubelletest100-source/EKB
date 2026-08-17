from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import py_compile
import textwrap


ROOT = Path(__file__).resolve().parents[1]

TARGET = ROOT / "modules" / "eli_scraper.py"
HTTP_CLIENT = ROOT / "modules" / "http_client.py"
RTS_DOWNLOAD = ROOT / "modules" / "rts_download.py"

X2_CHECKPOINT = (
    ROOT
    / "checkpoints"
    / "p1_06x2_per_format_fallback_clean_red_pre_patch_20260816"
)

EXPECTED = {
    "eli_prepatch":
        "d984a3c4eea5d15aa47eeaecaaf5ea5e3cce8793a5c8e6904eabf19a335eebe5",

    "http_client":
        "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",

    "rts_download":
        "ff00118375dd43f2d2d252e3206caf1941faeeb1c637602924140ef1fb9835f4",

    "x2_manifest":
        "91cc2a01e4f16d67d42073a5464694e18a3245619f4f970dca79ed81cb8c1a37",

    "x2_sums":
        "c283f1cbcc50a1c6506271722d9ea509512f2c4b57ede3fb09d0cd2aba3f50c2",

    "x2_verifier":
        "76b7fef3a3d00f82f054881c7387b322fabebdcab33afdda54ac9a5070554803",

    "x2_clean_red":
        "df106a714df2c4afeb412a0d1fc121c2f292feeaf9350a1ed48e7faf02029787",

    "x3_v1_patcher":
        "9428ae9541234c5813fb99a0e275f170f9ee9a8a0a6ff856a827c1f9c0baa664",
}

PATHS = {
    "eli_prepatch":
        TARGET,

    "http_client":
        HTTP_CLIENT,

    "rts_download":
        RTS_DOWNLOAD,

    "x2_manifest":
        X2_CHECKPOINT / "MANIFEST.json",

    "x2_sums":
        X2_CHECKPOINT / "SHA256SUMS.txt",

    "x2_verifier":
        ROOT
        / "tests_manual"
        / "verify_p1_06x2_v2_existing_clean_red_checkpoint.py",

    "x2_clean_red":
        ROOT
        / "tests_manual"
        / "test_p1_06x2_per_format_fallback_clean_red.py",

    "x3_v1_patcher":
        ROOT
        / "tests_manual"
        / "apply_p1_06x3_per_format_fallback_patch.py",
}


FALLBACK_REPLACEMENT = textwrap.dedent("""
def _fallback_direct_formats(
    celex_id: str,
    doc_path: Path,
    session: requests.Session,
    formats: Optional[set[str]] = None,
) -> dict[str, int]:
    'Fallback direct EUR-Lex pour tous les formats, ou seulement ceux demandés.'
    targets = {
        "pdf": build_eurlex_pdf_url(celex_id),
        "html": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/HTML/"
            f"?uri=CELEX:{celex_id}"
        ),
        "xml": (
            f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/XML/"
            f"?uri=CELEX:{celex_id}"
        ),
    }

    requested_formats = (
        set(targets)
        if formats is None
        else {
            str(folder).strip().lower()
            for folder in formats
        }
    )

    stats = {
        folder: 0
        for folder in targets
    }

    for folder, url in targets.items():
        if folder not in requested_formats:
            continue

        target_dir = doc_path / folder
        target_dir.mkdir(parents=True, exist_ok=True)

        suffix = {
            "pdf": ".pdf",
            "html": ".html",
            "xml": ".xml",
        }[folder]

        path = target_dir / f"{celex_id}{suffix}"

        try:
            response = session.get(
                url,
                timeout=config.DOWNLOAD_TIMEOUT,
            )
            response.raise_for_status()

            content = response.content
            if not content:
                continue

            if (
                folder == "pdf"
                and not content.startswith(b"%PDF-")
            ):
                continue

            path.write_bytes(content)
            stats[folder] = 1

        except requests.RequestException as exc:
            print(
                f"[eli_scraper] Fallback {folder} échoué "
                f"pour {celex_id}: {exc}"
            )

    return stats
""").lstrip()


MANIFESTATIONS_IF_REPLACEMENT = textwrap.dedent("""
        if manifestations:
            stats = _download_manifestations(
                manifestations,
                doc_path,
                proxies,
                extract_zips,
                session,
            )

            missing_formats = {
                folder
                for folder in (
                    "pdf",
                    "html",
                    "xml",
                )
                if stats.get(folder, 0) == 0
            }

            if missing_formats:
                fallback_stats = _fallback_direct_formats(
                    celex_id,
                    doc_path,
                    session,
                    formats=missing_formats,
                )

                for folder, count in fallback_stats.items():
                    stats[folder] = (
                        stats.get(folder, 0)
                        + count
                    )

            if sum(stats.values()) == 0:
                raise ValueError(
                    f"Aucune manifestation valide téléchargée pour {celex_id}"
                )
        else:
            _fallback_direct_formats(
                celex_id,
                doc_path,
                session,
            )
""").lstrip("\n")


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def function_nodes(source: str) -> dict[str, ast.FunctionDef]:
    tree = ast.parse(source)

    return {
        node.name:
            node
        for node in tree.body
        if isinstance(
            node,
            ast.FunctionDef,
        )
    }


def top_level_ast_signatures(
    source: str,
) -> dict[str, str]:
    tree = ast.parse(source)

    signatures: dict[str, str] = {}

    for node in tree.body:
        if isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            signatures[
                node.name
            ] = ast.dump(
                node,
                include_attributes=False,
            )

    return signatures


def replace_full_lines(
    source: str,
    *,
    start_line: int,
    end_line: int,
    replacement: str,
) -> str:
    lines = source.splitlines(
        keepends=True
    )

    replacement_text = (
        replacement.rstrip("\n")
        + "\n"
    )

    return (
        "".join(
            lines[
                : start_line - 1
            ]
        )
        + replacement_text
        + "".join(
            lines[
                end_line:
            ]
        )
    )


def indent_block(
    block: str,
    spaces: int,
) -> str:
    prefix = " " * spaces

    return "\n".join(
        (
            prefix + line
            if line
            else line
        )
        for line in block.splitlines()
    ) + "\n"


def find_manifestations_if(
    source: str,
) -> ast.If:
    nodes = function_nodes(
        source
    )

    scrape = nodes.get(
        "scrape_eli_content"
    )

    if scrape is None:
        raise RuntimeError(
            "scrape_eli_content not found"
        )

    matches = []

    for node in ast.walk(
        scrape
    ):
        if not isinstance(
            node,
            ast.If,
        ):
            continue

        if (
            isinstance(
                node.test,
                ast.Name,
            )
            and node.test.id
            == "manifestations"
        ):
            matches.append(
                node
            )

    if len(
        matches
    ) != 1:
        raise RuntimeError(
            "Expected exactly one "
            "`if manifestations:` in "
            "scrape_eli_content; found "
            f"{len(matches)}"
        )

    return matches[
        0
    ]


def assert_prepatch_contract(
    source: str,
) -> None:
    nodes = function_nodes(
        source
    )

    required = {
        "_download_manifestations",
        "_fallback_direct_formats",
        "scrape_eli_content",
    }

    missing = sorted(
        required
        - set(
            nodes
        )
    )

    if missing:
        raise RuntimeError(
            f"Missing source functions: {missing}"
        )

    fallback = nodes[
        "_fallback_direct_formats"
    ]

    fallback_args = [
        arg.arg
        for arg in fallback.args.args
    ]

    if fallback_args != [
        "celex_id",
        "doc_path",
        "session",
    ]:
        raise RuntimeError(
            "Unexpected prepatch fallback "
            f"args: {fallback_args}"
        )

    fallback_source = ast.get_source_segment(
        source,
        fallback,
    ) or ""

    required_fallback_fragments = [
        "build_eurlex_pdf_url(celex_id)",
        "for folder, url in targets.items():",
        "path.write_bytes(content)",
        "except requests.RequestException as exc:",
    ]

    for fragment in required_fallback_fragments:
        if fragment not in fallback_source:
            raise RuntimeError(
                "Missing prepatch fallback "
                f"fragment: {fragment!r}"
            )

    scrape_source = ast.get_source_segment(
        source,
        nodes[
            "scrape_eli_content"
        ],
    ) or ""

    required_scrape_fragments = [
        "stats = _download_manifestations(",
        "if sum(stats.values()) == 0:",
        "_fallback_direct_formats(celex_id, doc_path, session)",
        "_download_rdf_notices(",
    ]

    for fragment in required_scrape_fragments:
        if fragment not in scrape_source:
            raise RuntimeError(
                "Missing prepatch scrape "
                f"fragment: {fragment!r}"
            )

    forbidden = [
        "missing_formats =",
        "formats=missing_formats",
    ]

    for fragment in forbidden:
        if fragment in source:
            raise RuntimeError(
                "Patch appears already applied: "
                f"{fragment!r}"
            )


def build_candidate(
    source: str,
) -> str:
    assert_prepatch_contract(
        source
    )

    nodes = function_nodes(
        source
    )

    fallback = nodes[
        "_fallback_direct_formats"
    ]

    candidate = replace_full_lines(
        source,
        start_line=fallback.lineno,
        end_line=fallback.end_lineno,
        replacement=FALLBACK_REPLACEMENT,
    )

    manifestations_if = find_manifestations_if(
        candidate
    )

    manifestations_replacement = indent_block(
        MANIFESTATIONS_IF_REPLACEMENT,
        manifestations_if.col_offset,
    )

    candidate = replace_full_lines(
        candidate,
        start_line=manifestations_if.lineno,
        end_line=manifestations_if.end_lineno,
        replacement=manifestations_replacement,
    )

    ast.parse(
        candidate
    )

    return candidate


def main() -> int:
    print("=" * 120)
    print(
        "P1-06X3-V2 - APPLY MINIMAL PER-FORMAT DIRECT FALLBACK PATCH"
    )
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH + CHECKPOINT GATES")
    print("=" * 120)

    for name, expected in EXPECTED.items():
        path = PATHS[
            name
        ]

        if not path.is_file():
            raise FileNotFoundError(
                path
            )

        actual = digest(
            path
        )

        passed = (
            actual
            == expected
        )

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

    source = TARGET.read_bytes().decode(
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

    before_ast = top_level_ast_signatures(
        source
    )

    print()
    print("=" * 120)
    print("3. BUILD PATCHED CANDIDATE IN MEMORY")
    print("=" * 120)

    candidate = build_candidate(
        source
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
        "Candidate eli_scraper.py SHA256:",
        candidate_hash,
    )

    print()
    print("=" * 120)
    print("4. PATCH SCOPE ASSERTIONS")
    print("=" * 120)

    after_ast = top_level_ast_signatures(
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
        if before_ast[
            name
        ] != after_ast[
            name
        ]
    )

    added = sorted(
        after_names
        - before_names
    )

    removed = sorted(
        before_names
        - after_names
    )

    fallback_source = ast.get_source_segment(
        candidate,
        function_nodes(
            candidate
        )[
            "_fallback_direct_formats"
        ],
    ) or ""

    checks = {
        "only_expected_functions_changed":
            changed
            == [
                "_fallback_direct_formats",
                "scrape_eli_content",
            ],

        "no_top_level_nodes_added":
            added
            == [],

        "no_top_level_nodes_removed":
            removed
            == [],

        "targeted_fallback_parameter_present":
            "formats: Optional[set[str]] = None"
            in candidate,

        "fallback_returns_stats":
            ") -> dict[str, int]:"
            in fallback_source,

        "missing_formats_computed":
            "missing_formats = {"
            in candidate,

        "only_missing_formats_requested":
            "formats=missing_formats"
            in candidate,

        "manifestations_block_remains_inside_try":
            (
                find_manifestations_if(
                    candidate
                ).col_offset
                > 0
            ),

        "successful_formats_merged_not_replaced":
            (
                "stats.get(folder, 0)"
                in candidate
                and "+ count"
                in candidate
            ),

        "celex_specific_logic_absent":
            "32014R0526"
            not in candidate,

        "http_client_untouched":
            digest(
                HTTP_CLIENT
            )
            == EXPECTED[
                "http_client"
            ],

        "rts_download_untouched":
            digest(
                RTS_DOWNLOAD
            )
            == EXPECTED[
                "rts_download"
            ],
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
            + repr(
                failing
            )
        )

    print()
    print("=" * 120)
    print("5. ATOMIC WRITE")
    print("=" * 120)

    tmp_path = TARGET.with_suffix(
        TARGET.suffix
        + ".p1_06x3.tmp"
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
            str(
                tmp_path
            ),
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
    print("6. POST-WRITE SAFETY GATES")
    print("=" * 120)

    post_source = TARGET.read_text(
        encoding="utf-8"
    )

    post_nodes = function_nodes(
        post_source
    )

    post_fallback_args = [
        arg.arg
        for arg in post_nodes[
            "_fallback_direct_formats"
        ].args.args
    ]

    post_checks = {
        "candidate_hash_exact":
            post_hash
            == candidate_hash,

        "candidate_compiles":
            True,

        "fallback_signature_extended_only":
            post_fallback_args
            == [
                "celex_id",
                "doc_path",
                "session",
                "formats",
            ],

        "per_format_fallback_wired":
            "formats=missing_formats"
            in post_source,

        "http_client_still_frozen":
            digest(
                HTTP_CLIENT
            )
            == EXPECTED[
                "http_client"
            ],

        "rts_download_still_frozen":
            digest(
                RTS_DOWNLOAD
            )
            == EXPECTED[
                "rts_download"
            ],

        "x2_checkpoint_still_sealed":
            digest(
                X2_CHECKPOINT
                / "MANIFEST.json"
            )
            == EXPECTED[
                "x2_manifest"
            ]
            and digest(
                X2_CHECKPOINT
                / "SHA256SUMS.txt"
            )
            == EXPECTED[
                "x2_sums"
            ],

        "celex_specific_logic_absent":
            "32014R0526"
            not in post_source,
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
        "Overall P1-06X3-V2 patch application:",
        "GREEN"
        if not post_failing
        else "RED",
    )

    print(
        "Pre-patch eli_scraper SHA256:",
        EXPECTED[
            "eli_prepatch"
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
        "X3 V1 classification: "
        "HARNESS DEFECT / PRODUCT UNTOUCHED / "
        "INDENTATION FIXED IN V2"
    )
    print(
        "Next required gate: "
        "P1-06X3 post-patch per-format fallback behavioral regression"
    )

    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not post_failing else 1


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
