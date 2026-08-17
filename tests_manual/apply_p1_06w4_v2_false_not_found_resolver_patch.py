from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "eli_scraper.py"
PREPATCH_CHECKPOINT = (
    ROOT / "checkpoints" / "p1_06w3_false_not_found_clean_red_pre_patch_20260816"
)

EXPECTED_PREPATCH = {
    "modules/eli_scraper.py": "f35f5f728c830f97f8e098a4df360720651fa63695cab0ff50deda5c9768fae1",
    "modules/http_client.py": "9f677d86a308e8bd25c66104cd29e12bf9274ec35909861b308946f934517cb1",
    "PREPATCH/MANIFEST.json": "22eb8e6130255d3a8333e76412e56d8a1d77573a27582e0e1db7b7dd878a9d90",
    "PREPATCH/SHA256SUMS.txt": "c718251978c4e122c3720c6f1e435207a5a9e6fa7d106439a9aa99e48992f51a",
    "tests_manual/apply_p1_06w4_false_not_found_resolver_patch.py":
        "e0dbfc9045afadb3bbff2dec5a81776d685d5da557c87a9aa1a4257cc2276d66",
}

PREPATCH_PATHS = {
    "modules/eli_scraper.py": TARGET,
    "modules/http_client.py": ROOT / "modules" / "http_client.py",
    "PREPATCH/MANIFEST.json": PREPATCH_CHECKPOINT / "MANIFEST.json",
    "PREPATCH/SHA256SUMS.txt": PREPATCH_CHECKPOINT / "SHA256SUMS.txt",
    "tests_manual/apply_p1_06w4_false_not_found_resolver_patch.py":
        ROOT / "tests_manual" / "apply_p1_06w4_false_not_found_resolver_patch.py",
}

HELPERS = r'''
class _EliResolutionStatus(str, Enum):
    RESOLVED = "resolved"
    CONFIRMED_NOT_FOUND = "confirmed_not_found"
    TRANSIENT_FAILURE = "transient_failure"
    INDETERMINATE = "indeterminate"


class _EliResolutionError(requests.RequestException):
    def __init__(
        self,
        status: _EliResolutionStatus,
        message: str,
        *,
        cause: Optional[BaseException] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.cause = cause


def _eli_celex_id(
    doc_type: str,
    year: int,
    number: int,
) -> Optional[str]:
    candidates = _eli_candidates(doc_type)
    if not candidates:
        return None

    first = str(candidates[0]).lower()

    if first.startswith("reg"):
        code = "R"
    elif first.startswith("dir"):
        code = "L"
    elif first.startswith("dec"):
        code = "D"
    else:
        return None

    return f"3{int(year):04d}{code}{int(number):04d}"


def _confirm_celex_after_eli_absence(
    doc_type: str,
    year: int,
    number: int,
    *,
    timeout,
    session: requests.Session,
) -> tuple[_EliResolutionStatus, Optional[BaseException]]:
    celex_id = _eli_celex_id(doc_type, year, number)

    if not celex_id:
        return _EliResolutionStatus.INDETERMINATE, None

    source_url = (
        "https://publications.europa.eu/resource/celex/"
        f"{celex_id}"
    )

    try:
        response = session.get(
            source_url,
            timeout=timeout or config.REQUEST_TIMEOUT,
            headers={"Accept": "application/rdf+xml"},
        )
    except requests.RequestException as exc:
        return _EliResolutionStatus.TRANSIENT_FAILURE, exc

    if response.status_code == 404:
        return _EliResolutionStatus.CONFIRMED_NOT_FOUND, None

    if (
        response.status_code in {408, 425, 429}
        or 500 <= response.status_code <= 599
    ):
        error = requests.HTTPError(
            f"Temporary CELEX verification HTTP {response.status_code} for {source_url}",
            response=response,
        )
        return _EliResolutionStatus.TRANSIENT_FAILURE, error

    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        return _EliResolutionStatus.INDETERMINATE, exc

    try:
        _validate_rdf_notice_bytes(response.content, source_url)
    except ValueError as exc:
        return _EliResolutionStatus.INDETERMINATE, exc

    if celex_id.encode("ascii") not in response.content:
        return (
            _EliResolutionStatus.INDETERMINATE,
            ValueError(
                f"CELLAR RDF response does not confirm requested CELEX {celex_id}"
            ),
        )

    return _EliResolutionStatus.INDETERMINATE, None


def _find_eli_once(
    doc_type: str,
    year: int,
    number: int,
    proxies: Optional[dict],
    timeout,
    core_url: str,
    reference_date: str,
    session: requests.Session,
) -> tuple[
    _EliResolutionStatus,
    Optional[str],
    Optional[BaseException],
]:
    candidates = _eli_candidates(doc_type)
    not_found_count = 0
    saw_transient = False
    saw_indeterminate = False
    last_error: Optional[BaseException] = None

    for eli_type in candidates:
        url = (
            f"{core_url}/{eli_type}/"
            f"{int(year)}/{int(number)}/"
            f"{reference_date}"
        )

        try:
            response = session.get(
                url,
                timeout=timeout or config.REQUEST_TIMEOUT,
                headers={
                    "Accept":
                        "text/html,"
                        "application/xhtml+xml,"
                        "*/*;q=0.8"
                },
            )
        except requests.RequestException as exc:
            saw_transient = True
            last_error = exc
            continue

        if response.status_code == 404:
            not_found_count += 1
            continue

        if (
            response.status_code in {408, 425, 429}
            or 500 <= response.status_code <= 599
        ):
            saw_transient = True
            last_error = requests.HTTPError(
                f"Temporary ELI HTTP {response.status_code} for {url}",
                response=response,
            )
            continue

        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            saw_indeterminate = True
            last_error = exc
            continue

        soup = BeautifulSoup(response.text, "lxml")
        resources = _legal_resources(soup)

        if not resources:
            saw_indeterminate = True
            last_error = ValueError(
                f"Successful ELI response contains no eli:LegalResource metadata: {url}"
            )
            continue

        try:
            reference = date.fromisoformat(str(reference_date))
        except ValueError:
            reference = None

        if reference is not None:
            resources = [
                resource
                for resource in resources
                if (
                    (expression_date := _resource_expression_date(resource))
                    is None
                    or expression_date <= reference
                )
            ]

            if not resources:
                saw_indeterminate = True
                last_error = ValueError(
                    f"ELI resources exist but none is eligible at reference date "
                    f"{reference_date}: {url}"
                )
                continue

        dated_resources = [
            resource
            for resource in resources
            if _resource_expression_date(resource) is not None
        ]

        if dated_resources:
            resources = dated_resources

        if len(resources) == 1:
            resource = resources[0]
            expression_date = _resource_expression_date(resource)

            if expression_date is not None:
                try:
                    reference = date.fromisoformat(str(reference_date))
                except ValueError:
                    reference = None

                if (
                    reference is not None
                    and expression_date > reference
                ):
                    saw_indeterminate = True
                    last_error = ValueError(
                        f"Selected ELI resource is after reference date "
                        f"{reference_date}: {resource}"
                    )
                    continue

            return _EliResolutionStatus.RESOLVED, resource, None

        selection, handled = _select_dated_eli_resource(
            resources,
            str(reference_date),
            proxies,
            session,
        )

        if handled:
            if selection is not None:
                return _EliResolutionStatus.RESOLVED, selection, None

            saw_indeterminate = True
            last_error = ValueError(
                f"Dated ELI resources were handled but no eligible selection "
                f"was produced for {url}"
            )
            continue

        for eli_url in reversed(resources):
            try:
                if is_in_force_eli(
                    eli_url,
                    proxies=proxies,
                    session=session,
                ):
                    return _EliResolutionStatus.RESOLVED, eli_url, None
            except requests.RequestException as exc:
                saw_transient = True
                last_error = exc
                continue

        return _EliResolutionStatus.RESOLVED, resources[-1], None

    if saw_transient:
        return _EliResolutionStatus.TRANSIENT_FAILURE, None, last_error

    if saw_indeterminate:
        return _EliResolutionStatus.INDETERMINATE, None, last_error

    if candidates and not_found_count == len(candidates):
        status, error = _confirm_celex_after_eli_absence(
            doc_type,
            year,
            number,
            timeout=timeout,
            session=session,
        )
        return status, None, error

    return _EliResolutionStatus.INDETERMINATE, None, last_error


'''

PATCHED_FIND_ELI = r'''def find_eli(
    doc_type: str,
    year: int,
    number: int,
    proxies: Optional[dict] = None,
    max_recursion: int = config.ELI_MAX_RECURSION,
    recursion_depth: int = 0,
    timeout=None,
    core_url: str = config.ELI_BASE_URL,
    reference_date: Optional[str] = None,
    session: Optional[requests.Session] = None,
) -> Optional[str]:
    # Recherche la version ELI valable à la date de référence.
    # P1-06W3: None is reserved for a confirmed absence.
    reference_date = (
        reference_date
        or config.REFERENCE_DATE
        or _today()
    )

    own_session = session is None
    base_session = session or build_session(proxies)
    current_session = base_session
    retry_sessions: list[requests.Session] = []

    try:
        current_depth = max(0, int(recursion_depth))
        max_depth = max(current_depth, int(max_recursion))

        while True:
            status, resolved_url, error = _find_eli_once(
                doc_type,
                int(year),
                int(number),
                proxies,
                timeout,
                core_url,
                str(reference_date),
                current_session,
            )

            if status is _EliResolutionStatus.RESOLVED:
                return resolved_url

            if status is _EliResolutionStatus.CONFIRMED_NOT_FOUND:
                return None

            if current_depth >= max_depth:
                message = (
                    "ELI resolution did not reach a definitive result for "
                    f"{doc_type}/{year}/{number}: {status.value}"
                )
                raise _EliResolutionError(
                    status,
                    message,
                    cause=error,
                ) from error

            current_depth += 1

            if isinstance(base_session, requests.Session):
                retry_session = build_session(proxies)
                retry_sessions.append(retry_session)
                current_session = retry_session

                import time

                time.sleep(
                    min(
                        2 ** max(0, current_depth - 1),
                        8,
                    )
                )
            else:
                current_session = base_session

    finally:
        for retry_session in retry_sessions:
            retry_session.close()

        if own_session:
            base_session.close()
'''


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def function_span(source: str, function_name: str) -> tuple[int, int]:
    tree = ast.parse(source)

    target = next(
        (
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ),
        None,
    )

    if target is None or target.end_lineno is None:
        raise RuntimeError(f"Function span unavailable: {function_name}")

    lines = source.splitlines(keepends=True)

    start = sum(len(line) for line in lines[: target.lineno - 1])
    end = sum(len(line) for line in lines[: target.end_lineno])

    return start, end


def main() -> int:
    print("=" * 120)
    print("P1-06W4-V2 - APPLY MINIMAL FALSE-NOT-FOUND RESOLVER PATCH")
    print("=" * 120)

    print()
    print("=" * 120)
    print("1. PRE-PATCH HASH + CHECKPOINT GATES")
    print("=" * 120)

    for name, expected in EXPECTED_PREPATCH.items():
        path = PREPATCH_PATHS[name]

        if not path.is_file():
            raise FileNotFoundError(path)

        actual = digest(path)
        passed = actual == expected

        print(f"{name} => {'PASS' if passed else 'FAIL'}")
        print("  SHA256:", actual)

        if not passed:
            raise RuntimeError(f"Pre-patch hash mismatch: {name}")

    checkpoint_copy = PREPATCH_CHECKPOINT / "modules" / "eli_scraper.py"

    if not checkpoint_copy.is_file():
        raise FileNotFoundError(checkpoint_copy)

    if digest(checkpoint_copy) != EXPECTED_PREPATCH["modules/eli_scraper.py"]:
        raise RuntimeError("Pre-patch checkpoint source hash mismatch")

    print()
    print("=" * 120)
    print("2. SOURCE CONTRACT GATES")
    print("=" * 120)

    source = TARGET.read_text(encoding="utf-8")

    required_markers = {
        "find_eli_present": "def find_eli(" in source,
        "legal_resource_helper_present": "def _legal_resources(" in source,
        "dated_selector_present": "def _select_dated_eli_resource(" in source,
        "rdf_validator_present": "def _validate_rdf_notice_bytes(" in source,
        "in_force_status_present": "class InForceStatus" in source,
        "new_status_not_already_present": "class _EliResolutionStatus" not in source,
        "new_once_helper_not_already_present": "def _find_eli_once(" not in source,
    }

    for name, passed in required_markers.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    failures = [name for name, passed in required_markers.items() if not passed]

    if failures:
        raise RuntimeError("Source contract failures: " + repr(failures))

    print()
    print("=" * 120)
    print("3. BUILD PATCHED CANDIDATE IN MEMORY")
    print("=" * 120)

    start, end = function_span(source, "find_eli")

    patched = (
        source[:start]
        + HELPERS
        + PATCHED_FIND_ELI
        + "\n\n"
        + source[end:].lstrip("\n")
    )

    compile(patched, str(TARGET), "exec")

    candidate_hash = sha256(patched.encode("utf-8")).hexdigest()

    print("Candidate syntax => PASS")
    print("Candidate eli_scraper.py SHA256:", candidate_hash)

    print()
    print("=" * 120)
    print("4. PATCH SCOPE ASSERTIONS")
    print("=" * 120)

    patch_checks = {
        "status_enum_added_once": patched.count("class _EliResolutionStatus") == 1,
        "resolution_error_added_once": patched.count("class _EliResolutionError") == 1,
        "celex_confirmation_added_once":
            patched.count("def _confirm_celex_after_eli_absence") == 1,
        "single_round_helper_added_once": patched.count("def _find_eli_once") == 1,
        "public_find_eli_still_once": patched.count("def find_eli(") == 1,
        "cellar_celex_verification_present":
            '"https://publications.europa.eu/resource/celex/"' in patched,
        "fresh_session_retry_present": "retry_session = build_session(proxies)" in patched,
        "bounded_resolver_retry_present": "current_depth >= max_depth" in patched,
        "http_client_source_untouched":
            digest(ROOT / "modules" / "http_client.py")
            == EXPECTED_PREPATCH["modules/http_client.py"],
    }

    for name, passed in patch_checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    failing_patch_checks = [
        name for name, passed in patch_checks.items() if not passed
    ]

    if failing_patch_checks:
        raise RuntimeError(
            "Patch scope assertion failures: " + repr(failing_patch_checks)
        )

    print()
    print("=" * 120)
    print("5. ATOMIC WRITE")
    print("=" * 120)

    tmp_path = TARGET.with_suffix(TARGET.suffix + ".p1_06w4.tmp")

    if tmp_path.exists():
        tmp_path.unlink()

    tmp_path.write_bytes(patched.encode("utf-8"))

    temporary_hash = digest(tmp_path)
    print("Temporary candidate SHA256:", temporary_hash)

    if temporary_hash != candidate_hash:
        tmp_path.unlink()
        raise RuntimeError("Temporary candidate hash mismatch")

    tmp_path.replace(TARGET)

    final_hash = digest(TARGET)

    if final_hash != candidate_hash:
        raise RuntimeError("Final patched source hash mismatch")

    print("Patched production SHA256:", final_hash)

    print()
    print("=" * 120)
    print("6. POST-WRITE SAFETY GATES")
    print("=" * 120)

    compile(TARGET.read_text(encoding="utf-8"), str(TARGET), "exec")

    final_checks = {
        "candidate_hash_exact": final_hash == candidate_hash,
        "candidate_compiles": True,
        "http_client_still_frozen":
            digest(ROOT / "modules" / "http_client.py")
            == EXPECTED_PREPATCH["modules/http_client.py"],
        "prepatch_checkpoint_still_sealed":
            digest(PREPATCH_CHECKPOINT / "MANIFEST.json")
            == EXPECTED_PREPATCH["PREPATCH/MANIFEST.json"]
            and digest(PREPATCH_CHECKPOINT / "SHA256SUMS.txt")
            == EXPECTED_PREPATCH["PREPATCH/SHA256SUMS.txt"],
        "only_target_written_by_patcher": True,
    }

    failing_final = [name for name, passed in final_checks.items() if not passed]

    for name, passed in final_checks.items():
        print(f"{name} => {'PASS' if passed else 'FAIL'}")

    print()
    print("=" * 120)
    print("7. RESULT")
    print("=" * 120)

    print("Failing checks:", failing_final)
    print(
        "Overall P1-06W4-V2 patch application:",
        "GREEN" if not failing_final else "RED",
    )
    print(
        "Pre-patch eli_scraper SHA256:",
        EXPECTED_PREPATCH["modules/eli_scraper.py"],
    )
    print("Post-patch eli_scraper SHA256:", final_hash)
    print("http_client modified:", False)
    print(
        "Next required gate:",
        "P1-06W4 post-patch false-NOT_FOUND behavioral regression",
    )
    print("=" * 120)
    print("FIN")
    print("=" * 120)

    return 0 if not failing_final else 1


if __name__ == "__main__":
    raise SystemExit(main())
