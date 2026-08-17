from __future__ import annotations

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "legal_addresses.py"
BACKUP = ROOT / "modules" / "legal_addresses.py.bak_p1_03e"


def replace_once(text: str, old: str, new: str, *, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )
    return text.replace(old, new, 1)


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    source = TARGET.read_text(encoding="utf-8")

    if "effective_scope_celex" in source:
        raise RuntimeError(
            "modules/legal_addresses.py already contains "
            "'effective_scope_celex'; refusing to apply P1-03E blindly."
        )

    if BACKUP.exists():
        raise RuntimeError(
            f"Backup already exists: {BACKUP}. Refusing to overwrite it."
        )

    shutil.copy2(TARGET, BACKUP)

    source = replace_once(
        source,
        '''    external_act_text: str = ""

    def __post_init__(self) -> None:
''',
        '''    external_act_text: str = ""
    effective_scope_celex: str = ""

    def __post_init__(self) -> None:
''',
        label="occurrence effective_scope_celex field",
    )

    source = replace_once(
        source,
        '''        object.__setattr__(
            self,
            "external_act_text",
            str(
                self.external_act_text or ""
            ).strip(),
        )

    def as_dict(self) -> dict:
''',
        '''        object.__setattr__(
            self,
            "external_act_text",
            str(
                self.external_act_text or ""
            ).strip(),
        )

        object.__setattr__(
            self,
            "effective_scope_celex",
            str(
                self.effective_scope_celex or ""
            ).strip().upper(),
        )

    def as_dict(self) -> dict:
''',
        label="occurrence effective_scope_celex normalization",
    )

    source = replace_once(
        source,
        '''    def as_dict(self) -> dict:
        """Return a JSON-serializable occurrence representation."""
        return {
''',
        '''    def as_dict(self) -> dict:
        """Return a JSON-serializable occurrence representation."""
        data = {
''',
        label="occurrence as_dict legacy-preserving start",
    )

    source = replace_once(
        source,
        '''            "external_act_text":
                self.external_act_text,
        }


# ---------------------------------------------------------------------------
# Private candidate model and normalization helpers
# ---------------------------------------------------------------------------
''',
        '''            "external_act_text":
                self.external_act_text,
        }

        if self.effective_scope_celex:
            data["effective_scope_celex"] = (
                self.effective_scope_celex
            )

        return data


# ---------------------------------------------------------------------------
# Private candidate model and normalization helpers
# ---------------------------------------------------------------------------
''',
        label="occurrence as_dict effective_scope_celex",
    )

    helper_block = r'''

@dataclass(frozen=True, slots=True)
class _ValidatedLegalScope:
    # Validated Stage3 legal-scope span used during post-processing.
    char_start: int
    char_end: int
    target_celex: str
    resolution_status: str
    scope_kind: str


class LegalScopeValidationError(ValueError):
    pass


def _canonical_scope_celex(
    value: str,
) -> str:
    # Normalize the consolidated CELEX form used by the current POC.
    text = str(
        value or ""
    ).strip().upper()

    consolidated = re.fullmatch(
        r"0(?P<year>\d{4})(?P<type>[RLD])(?P<number>\d{4})(?:-\d{8})?",
        text,
    )

    if consolidated is not None:
        return (
            "3"
            + consolidated.group("year")
            + consolidated.group("type")
            + consolidated.group("number")
        )

    return text


def _validate_legal_scopes(
    legal_scopes: Optional[Sequence[dict]],
    *,
    text_length: int,
) -> Tuple[_ValidatedLegalScope, ...]:
    # None preserves legacy behavior exactly.
    if legal_scopes is None:
        return ()

    if isinstance(
        legal_scopes,
        (
            str,
            bytes,
            dict,
        ),
    ):
        raise LegalScopeValidationError(
            "legal_scopes must be a sequence of dict objects."
        )

    validated: List[_ValidatedLegalScope] = []

    for index, raw_scope in enumerate(
        legal_scopes
    ):
        if not isinstance(
            raw_scope,
            dict,
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}] must be a dict."
            )

        start = raw_scope.get(
            "char_start"
        )

        end = raw_scope.get(
            "char_end"
        )

        if (
            not isinstance(
                start,
                int,
            )
            or isinstance(
                start,
                bool,
            )
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}].char_start must be an int."
            )

        if (
            not isinstance(
                end,
                int,
            )
            or isinstance(
                end,
                bool,
            )
        ):
            raise LegalScopeValidationError(
                f"legal_scopes[{index}].char_end must be an int."
            )

        if not (
            0
            <= start
            < end
            <= text_length
        ):
            raise LegalScopeValidationError(
                "Invalid legal-scope span at index "
                f"{index}: {start}:{end} for text length {text_length}."
            )

        status = str(
            raw_scope.get(
                "resolution_status",
                "",
            )
            or ""
        ).strip().upper()

        if status not in {
            RESOLVED,
            UNRESOLVED,
        }:
            raise LegalScopeValidationError(
                "Unsupported legal-scope resolution status at index "
                f"{index}: {status!r}."
            )

        target_celex = _canonical_scope_celex(
            str(
                raw_scope.get(
                    "target_celex",
                    "",
                )
                or ""
            )
        )

        if (
            status == RESOLVED
            and not target_celex
        ):
            raise LegalScopeValidationError(
                "Resolved legal scope must provide target_celex "
                f"at index {index}."
            )

        validated.append(
            _ValidatedLegalScope(
                char_start=start,
                char_end=end,
                target_celex=target_celex,
                resolution_status=status,
                scope_kind=str(
                    raw_scope.get(
                        "scope_kind",
                        "",
                    )
                    or ""
                ).strip(),
            )
        )

    ordered = sorted(
        validated,
        key=lambda scope: (
            scope.char_start,
            scope.char_end,
        ),
    )

    for left_index, left in enumerate(
        ordered
    ):
        for right in ordered[
            left_index + 1:
        ]:
            if right.char_start >= left.char_end:
                break

            nested = (
                (
                    left.char_start
                    <= right.char_start
                    and right.char_end
                    <= left.char_end
                )
                or (
                    right.char_start
                    <= left.char_start
                    and left.char_end
                    <= right.char_end
                )
            )

            if not nested:
                raise LegalScopeValidationError(
                    "Partially overlapping legal scopes are not supported: "
                    f"{left.char_start}:{left.char_end} and "
                    f"{right.char_start}:{right.char_end}."
                )

    return tuple(
        ordered
    )


def _effective_scope_for_occurrence(
    occurrence: InternalReferenceOccurrence,
    scopes: Sequence[_ValidatedLegalScope],
) -> Optional[_ValidatedLegalScope]:
    # Use the innermost structured scope containing the occurrence.
    containing: List[_ValidatedLegalScope] = []

    for scope in scopes:
        overlaps = not (
            occurrence.char_end
            <= scope.char_start
            or scope.char_end
            <= occurrence.char_start
        )

        if not overlaps:
            continue

        contained = (
            scope.char_start
            <= occurrence.char_start
            and occurrence.char_end
            <= scope.char_end
        )

        if not contained:
            raise LegalScopeValidationError(
                "Reference occurrence partially overlaps a legal scope: "
                f"{occurrence.char_start}:{occurrence.char_end} versus "
                f"{scope.char_start}:{scope.char_end}."
            )

        containing.append(
            scope
        )

    if not containing:
        return None

    return min(
        containing,
        key=lambda scope: (
            scope.char_end
            - scope.char_start,
            -scope.char_start,
        ),
    )


def _apply_legal_scopes(
    occurrences: Sequence[InternalReferenceOccurrence],
    *,
    source_celex: str,
    scopes: Sequence[_ValidatedLegalScope],
) -> List[InternalReferenceOccurrence]:
    # Prevent false host-act edges inside a resolved foreign legal scope.
    if not scopes:
        return list(
            occurrences
        )

    canonical_source = _canonical_scope_celex(
        source_celex
    )

    result: List[InternalReferenceOccurrence] = []

    for occurrence in occurrences:
        scope = _effective_scope_for_occurrence(
            occurrence,
            scopes,
        )

        if scope is None:
            result.append(
                occurrence
            )
            continue

        effective_scope_celex = (
            scope.target_celex
            if scope.resolution_status
            == RESOLVED
            else ""
        )

        should_externalize = (
            occurrence.resolution_status
            == RESOLVED
            and scope.resolution_status
            == RESOLVED
            and bool(
                effective_scope_celex
            )
            and effective_scope_celex
            != canonical_source
        )

        result.append(
            InternalReferenceOccurrence(
                source_celex=occurrence.source_celex,
                source_article=occurrence.source_article,
                matched_text=occurrence.matched_text,
                char_start=occurrence.char_start,
                char_end=occurrence.char_end,
                resolution_status=(
                    EXTERNAL_ACT
                    if should_externalize
                    else occurrence.resolution_status
                ),
                targets=(
                    ()
                    if should_externalize
                    else occurrence.targets
                ),
                reference_kind=occurrence.reference_kind,
                detection_pattern=occurrence.detection_pattern,
                external_act_text=occurrence.external_act_text,
                effective_scope_celex=effective_scope_celex,
            )
        )

    return result

'''

    source = replace_once(
        source,
        '''# ---------------------------------------------------------------------------
# Public extraction API
# ---------------------------------------------------------------------------
''',
        helper_block
        + '''# ---------------------------------------------------------------------------
# Public extraction API
# ---------------------------------------------------------------------------
''',
        label="legal scope helper insertion",
    )

    source = replace_once(
        source,
        '''def extract_internal_reference_occurrences(
    text: str,
    *,
    source_celex: str = "",
    source_article: str = "",
) -> List[InternalReferenceOccurrence]:
''',
        '''def extract_internal_reference_occurrences(
    text: str,
    *,
    source_celex: str = "",
    source_article: str = "",
    legal_scopes: Optional[Sequence[dict]] = None,
) -> List[InternalReferenceOccurrence]:
''',
        label="public API legal_scopes parameter",
    )

    source = replace_once(
        source,
        '''    source_text = str(
        text or ""
    )

    canonical_source_article = (
''',
        '''    source_text = str(
        text or ""
    )

    validated_scopes = _validate_legal_scopes(
        legal_scopes,
        text_length=len(
            source_text
        ),
    )

    canonical_source_article = (
''',
        label="scope validation call",
    )

    source = replace_once(
        source,
        '''    return _select_non_overlapping(
        candidates
    )
''',
        '''    occurrences = _select_non_overlapping(
        candidates
    )

    return _apply_legal_scopes(
        occurrences,
        source_celex=source_celex,
        scopes=validated_scopes,
    )
''',
        label="scope application return",
    )

    TARGET.write_text(
        source,
        encoding="utf-8",
    )

    print(
        f"Patched: {TARGET}"
    )

    print(
        f"Backup:  {BACKUP}"
    )

    print(
        "P1-03E production patch applied."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
