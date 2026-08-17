from __future__ import annotations

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "modules" / "xml_parser.py"
BACKUP = ROOT / "modules" / "xml_parser.py.bak_p1_03g4"

OPS = [('GenericTag structural policy/signature', 'class GenericTag:\n    """Render generic FORMEX content using the active legal state."""\n\n    EXCLUDED_TAGS = {\n        "note",\n    }\n\n    def __init__(\n        self,\n        soup,\n        level: int = 0,\n        modification_state: FormexModificationState | None = None,\n    ):\n', 'class GenericTag:\n    """Render generic FORMEX content using the active legal state."""\n\n    EXCLUDED_TAGS = {\n        "note",\n    }\n\n    # Structural separators used only when Article rendering explicitly opts\n    # in. Inline FORMEX tags remain untouched so mathematical identifiers and\n    # ordinary inline formatting are not split.\n    STRUCTURAL_SUFFIXES = {\n        "term": " ",\n        "dlist.item": "\\n",\n        "ti.art": "\\n",\n        "sti.art": "\\n",\n        "cell": "\\t",\n        "row": "\\n",\n    }\n\n    def __init__(\n        self,\n        soup,\n        level: int = 0,\n        modification_state: FormexModificationState | None = None,\n        structural_boundaries: bool = False,\n    ):\n'), ('GenericTag structural flag', '        self.source_tag = (\n            soup\n            if isinstance(\n                soup,\n                Tag,\n            )\n            else None\n        )\n\n        self._state = (\n', '        self.source_tag = (\n            soup\n            if isinstance(\n                soup,\n                Tag,\n            )\n            else None\n        )\n\n        # P1-03G4: structural whitespace is intentionally opt-in. The policy\n        # has been validated on Article rendering only; Annex/document header\n        # rendering keeps the historical behavior.\n        self._structural_boundaries = bool(\n            structural_boundaries\n        )\n\n        self._state = (\n'), ('GenericTag child propagation', '            rendered_child = GenericTag(\n                child,\n                self.level,\n                modification_state=self._state,\n            )\n', '            rendered_child = GenericTag(\n                child,\n                self.level,\n                modification_state=self._state,\n                structural_boundaries=self._structural_boundaries,\n            )\n'), ('GenericTag structural_suffix property', '    @property\n    def emits_output(self) -> bool:\n        """Return whether this node contributes to the rendered output."""\n        return self._emits_output\n\n    def __str__(self):\n', '    @property\n    def emits_output(self) -> bool:\n        """Return whether this node contributes to the rendered output."""\n        return self._emits_output\n\n    @property\n    def structural_suffix(self) -> str:\n        """Return the validated plain-text separator for this FORMEX node.\n\n        The separator policy is deliberately enabled only for Article body\n        rendering. This keeps inline tags joined and preserves the historical\n        behavior for Annexes and document-header fields.\n        """\n        if not self._structural_boundaries:\n            return ""\n\n        return self.STRUCTURAL_SUFFIXES.get(\n            str(\n                self.tag_type or ""\n            ).casefold(),\n            "",\n        )\n\n    def __str__(self):\n'), ('GenericTag production suffix', '        if self.tag_type in {\n            "no.p",\n            "no.parag",\n        }:\n            out += " "\n\n        return out\n', '        if self.tag_type in {\n            "no.p",\n            "no.parag",\n        }:\n            out += " "\n\n        out += self.structural_suffix\n\n        return out\n'), ('Article opt-in', '            rendered = GenericTag(\n                tag,\n                level,\n                modification_state=self._state,\n            )\n', '            rendered = GenericTag(\n                tag,\n                level,\n                modification_state=self._state,\n                structural_boundaries=True,\n            )\n'), ('scope renderer structural suffix', '    if tag.tag_type in {"no.p", "no.parag"}:\n        append_text(" ")\n\n    rendered = "".join(parts)\n', '    if tag.tag_type in {"no.p", "no.parag"}:\n        append_text(" ")\n\n    # Mirror the exact production Article-rendering boundary policy. The\n    # subsequent equality check against GenericTag.__str__ remains the\n    # fail-closed guard against offset drift.\n    append_text(\n        tag.structural_suffix\n    )\n\n    rendered = "".join(parts)\n')]


def replace_once(text: str, old: str, new: str, *, label: str) -> str:
    count = text.count(old)

    if count != 1:
        raise RuntimeError(
            f"{label}: expected exactly one anchor, found {count}."
        )

    return text.replace(
        old,
        new,
        1,
    )


def main() -> int:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    source = TARGET.read_text(
        encoding="utf-8"
    )

    required_markers = (
        "FormexModificationState",
        "FormexScopeProvenanceError",
        "_render_generic_with_scope_spans",
        "legal_scopes",
    )

    missing = [
        marker
        for marker in required_markers
        if marker not in source
    ]

    if missing:
        raise RuntimeError(
            "P1-03G4 prerequisites missing from xml_parser.py: "
            + ", ".join(missing)
        )

    if "STRUCTURAL_SUFFIXES" in source:
        raise RuntimeError(
            "P1-03G4 structural-boundary policy already appears to be "
            "present; refusing to patch blindly."
        )

    if BACKUP.exists():
        raise RuntimeError(
            f"Backup already exists: {BACKUP}. Refusing to overwrite it."
        )

    shutil.copy2(
        TARGET,
        BACKUP,
    )

    try:
        for label, old, new in OPS:
            source = replace_once(
                source,
                old,
                new,
                label=label,
            )

        TARGET.write_text(
            source,
            encoding="utf-8",
        )

    except Exception:
        shutil.copy2(
            BACKUP,
            TARGET,
        )
        raise

    print(
        f"Patched: {TARGET}"
    )

    print(
        f"Backup:  {BACKUP}"
    )

    print(
        "P1-03G4 structural-boundary production patch applied."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )
