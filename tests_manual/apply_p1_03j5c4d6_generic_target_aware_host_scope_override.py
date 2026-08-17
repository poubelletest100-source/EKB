from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]

TARGET = (
    ROOT
    / "modules"
    / "legal_addresses.py"
)

BACKUP = (
    ROOT
    / "modules"
    / "legal_addresses.py.bak_p1_03j5c4d6_target_aware_host_scope"
)

EXPECTED_SHA256 = (
    "49887369a116b2de8f8802842f7edf879c05744e92e041cf72088af054b294f7"
)

HELPER_BLOCK = '\ndef _strict_host_scope_override_spans(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n    structure_context: object,\n    scopes: Sequence[object],\n) -> Tuple[\n    Tuple[\n        int,\n        int,\n    ],\n    ...,\n]:\n    """Return strict spans whose local antecedent proves the host act.\n\n    A resolved foreign legal scope normally prevents host-act structural\n    resolution.  The exception is evidence-driven: the strict segment must\n    have one unique active host-hierarchy target and a trailing\n    ``of that Regulation/Directive/Decision`` whose nearest explicit\n    antecedent, resolved from the foreign scope\'s point of view, is the\n    actual ``source_celex``.\n    """\n    canonical_source = _canonical_scope_celex(\n        source_celex\n    )\n\n    if not canonical_source:\n        return ()\n\n    source_path, active_paths = (\n        _strict_context_paths(\n            structure_context\n        )\n    )\n\n    if not active_paths:\n        return ()\n\n    matches = list(\n        _STRICT_STRUCTURE_RE.finditer(\n            text\n        )\n    )\n\n    records: List[\n        dict\n    ] = []\n\n    for match in matches:\n        kind = _strict_structure_kind(\n            match.group(0)\n        )\n\n        records.append(\n            {\n                "match":\n                    match,\n                "kind":\n                    kind,\n                "identifier":\n                    _strict_match_identifier(\n                        match.group(0),\n                        kind,\n                    ),\n                "char_start":\n                    match.start(),\n                "char_end":\n                    match.end(),\n            }\n        )\n\n    override_spans = set()\n\n    for segment in _strict_segments(\n        text,\n        records,\n    ):\n        if not segment:\n            continue\n\n        segment_start = min(\n            int(\n                row[\n                    "char_start"\n                ]\n            )\n            for row\n            in segment\n        )\n\n        segment_end = max(\n            int(\n                row[\n                    "char_end"\n                ]\n            )\n            for row\n            in segment\n        )\n\n        containing_foreign = []\n\n        for scope in scopes:\n            status = str(\n                getattr(\n                    scope,\n                    "resolution_status",\n                    "",\n                )\n            ).upper()\n\n            target = _canonical_scope_celex(\n                str(\n                    getattr(\n                        scope,\n                        "target_celex",\n                        "",\n                    )\n                    or ""\n                )\n            )\n\n            if (\n                status != RESOLVED\n                or not target\n                or target == canonical_source\n            ):\n                continue\n\n            scope_start = int(\n                getattr(\n                    scope,\n                    "char_start",\n                    -1,\n                )\n            )\n\n            scope_end = int(\n                getattr(\n                    scope,\n                    "char_end",\n                    -1,\n                )\n            )\n\n            if (\n                scope_start\n                <= segment_start\n                and segment_end\n                <= scope_end\n            ):\n                containing_foreign.append(\n                    scope\n                )\n\n        if not containing_foreign:\n            continue\n\n        scope = min(\n            containing_foreign,\n            key=lambda item: (\n                int(\n                    getattr(\n                        item,\n                        "char_end",\n                        -1,\n                    )\n                )\n                - int(\n                    getattr(\n                        item,\n                        "char_start",\n                        -1,\n                    )\n                ),\n                -int(\n                    getattr(\n                        item,\n                        "char_start",\n                        -1,\n                    )\n                ),\n            ),\n        )\n\n        candidates, target_depth = (\n            _strict_candidates_for_segment(\n                segment,\n                active_paths,\n            )\n        )\n\n        selected = _strict_choose_candidate(\n            candidates,\n            source_path,\n            target_depth,\n        )\n\n        if selected is None:\n            continue\n\n        suffix = text[\n            segment_end:\n            min(\n                len(\n                    text\n                ),\n                segment_end + 120,\n            )\n        ]\n\n        suffix_match = re.match(\n            r"\\A\\s+of\\s+that\\s+"\n            r"(?P<act_type>Regulation|Directive|Decision)\\b",\n            suffix,\n        )\n\n        if suffix_match is None:\n            continue\n\n        target_celex = (\n            _resolve_pronominal_external_target(\n                text,\n                candidate_start=segment_start,\n                act_type=suffix_match.group(\n                    "act_type"\n                ),\n                source_article=source_article,\n                effective_source_celex=(\n                    _canonical_scope_celex(\n                        str(\n                            getattr(\n                                scope,\n                                "target_celex",\n                                "",\n                            )\n                            or ""\n                        )\n                    )\n                ),\n            )\n        )\n\n        if (\n            _canonical_scope_celex(\n                target_celex\n            )\n            != canonical_source\n        ):\n            continue\n\n        for row in segment:\n            override_spans.add(\n                (\n                    int(\n                        row[\n                            "char_start"\n                        ]\n                    ),\n                    int(\n                        row[\n                            "char_end"\n                        ]\n                    ),\n                )\n            )\n\n    return tuple(\n        sorted(\n            override_spans\n        )\n    )\n\n\n'
OLD_STRICT_HEADER = 'def _strict_structure_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n    structure_context: object,\n    scopes: Sequence[object],\n) -> Iterable[_Candidate]:\n    """Yield strict structural references with generic hierarchy resolution."""\n    source_path, active_paths = (\n        _strict_context_paths(\n            structure_context\n        )\n    )\n'
NEW_STRICT_HEADER = 'def _strict_structure_candidates(\n    text: str,\n    *,\n    source_celex: str,\n    source_article: str,\n    structure_context: object,\n    scopes: Sequence[object],\n    host_scope_override_spans: Sequence[\n        Tuple[\n            int,\n            int,\n        ]\n    ] = (),\n) -> Iterable[_Candidate]:\n    """Yield strict structural references with generic hierarchy resolution."""\n    source_path, active_paths = (\n        _strict_context_paths(\n            structure_context\n        )\n    )\n\n    host_scope_override_span_set = set(\n        host_scope_override_spans\n    )\n'
OLD_SCOPE_GATE = '            if _strict_segment_in_resolved_external_scope(\n                segment,\n                scopes,\n                source_celex=source_celex,\n            ):\n                continue\n'
NEW_SCOPE_GATE = '            if _strict_segment_in_resolved_external_scope(\n                segment,\n                scopes,\n                source_celex=source_celex,\n            ):\n                segment_spans = {\n                    (\n                        int(\n                            row[\n                                "char_start"\n                            ]\n                        ),\n                        int(\n                            row[\n                                "char_end"\n                            ]\n                        ),\n                    )\n                    for row\n                    in segment\n                }\n\n                if not segment_spans.issubset(\n                    host_scope_override_span_set\n                ):\n                    continue\n'
OLD_APPLY_HEADER = 'def _apply_legal_scopes(\n    occurrences: Sequence[InternalReferenceOccurrence],\n    *,\n    source_celex: str,\n    scopes: Sequence[_ValidatedLegalScope],\n) -> List[InternalReferenceOccurrence]:\n    # Prevent false host-act edges inside a resolved foreign legal scope.\n'
NEW_APPLY_HEADER = 'def _apply_legal_scopes(\n    occurrences: Sequence[InternalReferenceOccurrence],\n    *,\n    source_celex: str,\n    scopes: Sequence[_ValidatedLegalScope],\n    host_scope_override_spans: Sequence[\n        Tuple[\n            int,\n            int,\n        ]\n    ] = (),\n) -> List[InternalReferenceOccurrence]:\n    # Prevent false host-act edges inside a resolved foreign legal scope.\n'
OLD_APPLY_SOURCE = '    canonical_source = _canonical_scope_celex(\n        source_celex\n    )\n\n    result: List[InternalReferenceOccurrence] = []\n'
NEW_APPLY_SOURCE = '    canonical_source = _canonical_scope_celex(\n        source_celex\n    )\n\n    host_scope_override_span_set = set(\n        host_scope_override_spans\n    )\n\n    result: List[InternalReferenceOccurrence] = []\n'
OLD_SHOULD_EXTERNALIZE = '        should_externalize = (\n            occurrence.resolution_status\n            == RESOLVED\n            and scope.resolution_status\n            == RESOLVED\n            and bool(\n                effective_scope_celex\n            )\n            and effective_scope_celex\n            != canonical_source\n        )\n'
NEW_SHOULD_EXTERNALIZE = '        host_scope_override = (\n            (\n                occurrence.char_start,\n                occurrence.char_end,\n            )\n            in host_scope_override_span_set\n        )\n\n        should_externalize = (\n            occurrence.resolution_status\n            == RESOLVED\n            and scope.resolution_status\n            == RESOLVED\n            and bool(\n                effective_scope_celex\n            )\n            and effective_scope_celex\n            != canonical_source\n            and not host_scope_override\n        )\n'
OLD_CANDIDATE_ANCHOR = '    candidates: List[\n        _Candidate\n    ] = []\n\n    candidate_iterators = (\n'
NEW_CANDIDATE_ANCHOR = '    candidates: List[\n        _Candidate\n    ] = []\n\n    host_scope_override_spans: Sequence[\n        Tuple[\n            int,\n            int,\n        ]\n    ] = ()\n\n    if structure_context is not None:\n        host_scope_override_spans = (\n            _strict_host_scope_override_spans(\n                source_text,\n                source_celex=source_celex,\n                source_article=canonical_source_article,\n                structure_context=structure_context,\n                scopes=validated_scopes,\n            )\n        )\n\n    candidate_iterators = (\n'
OLD_STRICT_CALL = '                _strict_structure_candidates(\n                    source_text,\n                    source_celex=source_celex,\n                    source_article=canonical_source_article,\n                    structure_context=structure_context,\n                    scopes=validated_scopes,\n                ),\n'
NEW_STRICT_CALL = '                _strict_structure_candidates(\n                    source_text,\n                    source_celex=source_celex,\n                    source_article=canonical_source_article,\n                    structure_context=structure_context,\n                    scopes=validated_scopes,\n                    host_scope_override_spans=(\n                        host_scope_override_spans\n                    ),\n                ),\n'
OLD_APPLY_CALL = '    scoped_occurrences = _apply_legal_scopes(\n        occurrences,\n        source_celex=source_celex,\n        scopes=validated_scopes,\n    )\n'
NEW_APPLY_CALL = '    scoped_occurrences = _apply_legal_scopes(\n        occurrences,\n        source_celex=source_celex,\n        scopes=validated_scopes,\n        host_scope_override_spans=(\n            host_scope_override_spans\n        ),\n    )\n'

FORBIDDEN_HARDCODING = (
    "32012R0648",
    "32013R0575",
    'source_article == "520"',
    "source_article == '520'",
)


def digest(path: Path) -> str:
    return sha256(
        path.read_bytes()
    ).hexdigest()


def replace_exact(
    source: str,
    old: str,
    new: str,
    *,
    expected_count: int,
    label: str,
) -> str:
    count = source.count(
        old
    )

    print(
        f"{label} anchor count:",
        count,
    )

    if count != expected_count:
        raise RuntimeError(
            f"{label}: expected {expected_count} exact anchor(s), found {count}."
        )

    return source.replace(
        old,
        new,
        expected_count,
    )


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(
            TARGET
        )

    current_hash = digest(
        TARGET
    )

    print(
        "Current legal_addresses.py SHA256:",
        current_hash,
    )

    if current_hash != EXPECTED_SHA256:
        raise RuntimeError(
            "Refusing P1-03J5C4D6 patch: legal_addresses.py "
            "does not match the exact D5 GREEN state."
        )

    source = TARGET.read_text(
        encoding="utf-8"
    )

    helper_anchor = "\ndef _strict_structure_candidates(\n"

    if source.count(
        helper_anchor
    ) != 1:
        raise RuntimeError(
            "Expected exactly one _strict_structure_candidates definition anchor."
        )

    if "_strict_host_scope_override_spans" in source:
        raise RuntimeError(
            "Refusing patch: host-scope override helper already exists."
        )

    patched = source.replace(
        helper_anchor,
        "\n"
        + HELPER_BLOCK
        + "def _strict_structure_candidates(\n",
        1,
    )

    patched = replace_exact(
        patched,
        OLD_STRICT_HEADER,
        NEW_STRICT_HEADER,
        expected_count=1,
        label="strict signature/context",
    )

    patched = replace_exact(
        patched,
        OLD_SCOPE_GATE,
        NEW_SCOPE_GATE,
        expected_count=1,
        label="strict foreign-scope gate",
    )

    patched = replace_exact(
        patched,
        OLD_APPLY_HEADER,
        NEW_APPLY_HEADER,
        expected_count=1,
        label="apply legal scopes signature",
    )

    patched = replace_exact(
        patched,
        OLD_APPLY_SOURCE,
        NEW_APPLY_SOURCE,
        expected_count=1,
        label="apply legal scopes override set",
    )

    patched = replace_exact(
        patched,
        OLD_SHOULD_EXTERNALIZE,
        NEW_SHOULD_EXTERNALIZE,
        expected_count=1,
        label="apply legal scopes externalization gate",
    )

    patched = replace_exact(
        patched,
        OLD_CANDIDATE_ANCHOR,
        NEW_CANDIDATE_ANCHOR,
        expected_count=1,
        label="extract override collector",
    )

    patched = replace_exact(
        patched,
        OLD_STRICT_CALL,
        NEW_STRICT_CALL,
        expected_count=1,
        label="strict candidate override argument",
    )

    patched = replace_exact(
        patched,
        OLD_APPLY_CALL,
        NEW_APPLY_CALL,
        expected_count=1,
        label="legal scopes override argument",
    )

    inserted_region = (
        HELPER_BLOCK
        + NEW_STRICT_HEADER
        + NEW_SCOPE_GATE
        + NEW_APPLY_HEADER
        + NEW_APPLY_SOURCE
        + NEW_SHOULD_EXTERNALIZE
        + NEW_CANDIDATE_ANCHOR
        + NEW_STRICT_CALL
        + NEW_APPLY_CALL
    )

    forbidden_found = [
        token
        for token
        in FORBIDDEN_HARDCODING
        if token in inserted_region
    ]

    print(
        "Forbidden CELEX/article hardcoding in inserted code:",
        forbidden_found,
    )

    if forbidden_found:
        raise RuntimeError(
            "Refusing patch: inserted code contains forbidden hardcoding."
        )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    TARGET.write_text(
        patched,
        encoding="utf-8",
    )

    new_hash = digest(
        TARGET
    )

    print(
        "Patched:",
        TARGET,
    )
    print(
        "Backup:",
        BACKUP,
    )
    print(
        "New legal_addresses.py SHA256:",
        new_hash,
    )
    print()
    print(
        "P1-03J5C4D6 applied."
    )
    print(
        "- No CELEX or Article number is hard-coded in production logic."
    )
    print(
        "- Override eligibility is derived from runtime source_celex, "
        "resolved foreign scope, unique host hierarchy target, and textual antecedent."
    )
    print(
        "- The same private override span set is used by strict resolution "
        "and legal-scope externalization."
    )
    print(
        "- effective_scope_celex remains the foreign scope CELEX."
    )
    print(
        "- external_target_celex semantics are unchanged."
    )
    print(
        "- No network used."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
