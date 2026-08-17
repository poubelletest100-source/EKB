from __future__ import annotations

from pathlib import Path
import csv
import json


ROOT = Path(__file__).resolve().parents[1] if Path(__file__).resolve().parent.name == "tests_manual" else Path.cwd()
OUT_DIR = ROOT / "tests_manual" / "test_26"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MATRIX_CSV = OUT_DIR / "final_audit_matrix.csv"
BACKLOG_CSV = OUT_DIR / "correction_backlog.csv"
REPORT_MD = OUT_DIR / "final_audit_report.md"
SUMMARY_JSON = OUT_DIR / "summary.json"


FINDINGS = [
    {
        "id": "P0-01",
        "priority": "P0",
        "domain": "FORMEX / consolidation",
        "status": "DEFECT_CONFIRMED",
        "title": "Nested DELETED scopes can reactivate deleted content",
        "evidence": (
            "Current parser uses a boolean deletion state driven by the last processing instruction. "
            "Audit proved 32 fully deleted articles are reintroduced and Articles 92A and 510 contain deleted fragments."
        ),
        "metrics": (
            "790 raw ARTICLE; 737 active autonomous articles; 49 fully under DELETED; "
            "32 stale deleted article objects; 2 active contaminated articles; 34 contaminated article objects total."
        ),
        "impact": (
            "Legally stale text can enter Stage3, chunking, Confluence and any future RAG corpus."
        ),
        "correction": (
            "Replace boolean deletion state with a global modification stack keyed to CLG.MDFO/CLG.MDFC ID/IDREF; "
            "suppress content whenever any open frame has ACTION=DELETED; PAGE is neutral."
        ),
        "acceptance": (
            "737 active autonomous articles; 0 deleted articles promoted; Article 92A and 510 deleted signatures absent; "
            "no regression on 735 unaffected active articles."
        ),
    },
    {
        "id": "P0-02",
        "priority": "P0",
        "domain": "Chunk corpus",
        "status": "DEFECT_CONFIRMED",
        "title": "Deleted legal content propagates into chunks",
        "evidence": (
            "Production-like corrected simulation reduces current CRR chunks from 3133 to 3030."
        ),
        "metrics": (
            "103 chunks removed after legal-state correction; 102 are stale whole-article chunks; Article 92A loses one chunk."
        ),
        "impact": (
            "A future retrieval layer could answer from repealed/deleted wording."
        ),
        "correction": "Fix P0-01 before any downstream chunk or indexing optimisation.",
        "acceptance": "Corrected CRR corpus produces 3030 chunks under the unchanged current chunker.",
    },
    {
        "id": "P1-01",
        "priority": "P1",
        "domain": "External references",
        "status": "DEFECT_CONFIRMED",
        "title": "Stage4 external reference discovery is inert on natural legal citations",
        "evidence": (
            "Runtime Stage4 only recognises literal CELEX-like identifiers while CRR body text cites acts using natural legal forms."
        ),
        "metrics": (
            "CRR: 613 external citation occurrences, 51 distinct external acts, 47 modern external identities; "
            "Stage4 discovers 0/47 modern external targets. Current 53-folder corpus: 0 folders produce extracted Stage4 references."
        ),
        "impact": (
            "The POC corpus can contain useful seeded acts but does not automatically build an exhaustive body-citation graph."
        ),
        "correction": (
            "Add a natural legal citation extractor/resolver with canonical CELEX identity resolution and article-level provenance."
        ),
        "acceptance": (
            "Validated modern natural citations resolve to canonical acts, including Regulation (EU) No 1093/2010 -> 32010R1093."
        ),
    },
    {
        "id": "P1-02",
        "priority": "P1",
        "domain": "Coverage / relations",
        "status": "DEFECT_CONFIRMED",
        "title": "Stage1 relation graph does not compensate for body-citation discovery",
        "evidence": (
            "CRR body cited-act inventory was compared against Stage1 Related_to_CELEX and the final physical/Stage3/Stage4 corpus."
        ),
        "metrics": (
            "Stage1 intersection: 1/51 distinct body-cited acts. Final chunked presence: 10/51 (19.61%), all from roots; "
            "automatic relation net contribution among the 51 cited targets: 0."
        ),
        "impact": (
            "Coverage can look strong for frequently cited acts because they were preselected as roots, masking graph incompleteness."
        ),
        "correction": (
            "Keep seeded/root discovery separate from body-reference discovery and expose provenance for why each act entered the corpus."
        ),
        "acceptance": (
            "Coverage reporting distinguishes ROOT, Stage1 relation, body citation and recursive acquisition contributions."
        ),
    },
    {
        "id": "P1-03",
        "priority": "P1",
        "domain": "Internal references",
        "status": "LIMITATION_CONFIRMED",
        "title": "Internal article references remain text-only",
        "evidence": (
            "No explicit internal-reference graph is emitted by the current Stage3/Stage4 model."
        ),
        "metrics": "Article suffix semantics matter: Article 63 != Article 63A; 63a and 63A denote the same identifier.",
        "impact": "Graph navigation and precise legal-address retrieval cannot rely on explicit structured edges.",
        "correction": (
            "Create a legal-address parser for article/paragraph/point references while preserving suffixes and source provenance."
        ),
        "acceptance": "Internal references resolve to canonical legal addresses without collapsing suffix-bearing articles.",
    },
    {
        "id": "P2-01",
        "priority": "P2",
        "domain": "Pipeline orchestration",
        "status": "DEFECT_CONFIRMED",
        "title": "Pipeline success is exception-driven rather than outcome-driven",
        "evidence": (
            "T25 reproduces Stage2=[False, False], Stage3={'OLD_RESOURCE': False}, Stage4 zero content and Confluence failed stats; "
            "run_pipeline() returns True in each case when no exception is raised."
        ),
        "metrics": "All four negative-outcome scenarios return pipeline_result=True; fatal Stage3 exception correctly returns False.",
        "impact": (
            "Process-level success can be mistaken for corpus completeness or stage-level business success."
        ),
        "correction": (
            "Introduce an explicit StageResult contract, aggregate success/partial/failure counts, and derive pipeline status/exit code from outcomes."
        ),
        "acceptance": (
            "Any failed mandatory task yields non-success overall status; partial success is distinguishable from complete success."
        ),
    },
    {
        "id": "P2-02",
        "priority": "P2",
        "domain": "Run lineage",
        "status": "DEFECT_CONFIRMED",
        "title": "Runs are not isolated and pre-existing artefacts can influence the current run",
        "evidence": (
            "T25 proves Stage3 scans pre-existing directories, Stage4 chunks pre-existing JSON, and collect_all_references() "
            "can discover CELEX:32010R1093 stored only in an old JSON artefact."
        ),
        "metrics": "No run_id in run_pipeline(); global input scans confirmed dynamically.",
        "impact": (
            "Current-state files cannot prove that an artefact was acquired or generated by a specific run."
        ),
        "correction": (
            "Add run_id/run manifest, explicit stage input sets, per-run outputs or lineage metadata, and reproducible resume semantics."
        ),
        "acceptance": (
            "A fresh run processes only its declared worklist; old artefacts cannot add chunks/references unless explicitly reused and recorded."
        ),
    },
    {
        "id": "P2-03",
        "priority": "P2",
        "domain": "Pipeline resume",
        "status": "DEFECT_CONFIRMED",
        "title": "Stage3 resume is artificially coupled to Stage1 artefact loading",
        "evidence": (
            "T25 from_step=3 fails before Stage3 when _load_step1_result() raises, despite Stage3 operating on existing XML input."
        ),
        "metrics": "Stage3 call count remains 0 when Step1 reload fails.",
        "impact": "Independent restart/recovery of downstream processing is unnecessarily fragile.",
        "correction": "Make each resume entry point validate only the artefacts it actually needs.",
        "acceptance": "from_step=3 can parse a declared XML corpus without requiring a Stage1 workbook/result artefact.",
    },
    {
        "id": "P3-01",
        "priority": "P3",
        "domain": "Confluence",
        "status": "DEFECT_CONFIRMED",
        "title": "Confluence republishes chunk overlaps verbatim",
        "evidence": (
            "T24c reproduces _build_article_body() exactly on 737/737 pages and confirms source-position overlaps are concatenated twice."
        ),
        "metrics": (
            "423 true overlap boundaries; 56,626 duplicated characters; 262/737 pages affected (35.55%); "
            "262/522 multi-chunk pages affected (50.19%); ~2.93% payload inflation."
        ),
        "impact": (
            "Published regulatory text contains duplicated passages and can later create redundant indexing if Confluence becomes a source."
        ),
        "correction": (
            "Keep overlap for retrieval chunks if needed, but reconstruct Confluence article bodies from de-overlapped source spans or canonical article text."
        ),
        "acceptance": "Confluence article text contains each source span once while chunk artefacts may retain retrieval overlap separately.",
    },
    {
        "id": "P3-02",
        "priority": "P3",
        "domain": "Title / hierarchy serialization",
        "status": "DEFECT_CONFIRMED",
        "title": "Some titles and hierarchy labels are textually degraded",
        "evidence": (
            "Audit found systematic hierarchy-title construction noise and three article-title lexical mismatches caused by flattening/tag-tail handling."
        ),
        "metrics": "Article title mismatches: 90, 255, 351. Deeper hierarchy values were degraded/noisy across the audited CRR output.",
        "impact": "Metadata quality and future filtering/navigation can be weakened even when article body text remains intact.",
        "correction": "Use a structure-aware serializer that preserves element .text/.tail semantics and explicit title/subtitle boundaries.",
        "acceptance": "All active article titles and hierarchy labels match canonical FORMEX text under a defined whitespace normalisation.",
    },
    {
        "id": "P3-03",
        "priority": "P3",
        "domain": "Chunk context",
        "status": "OBSERVATION",
        "title": "Some chunks are context-poor, but Confluence page grouping restores sibling context",
        "evidence": (
            "T24b identified 32 hard-orphan chunks (30 title-only, 2 connector-only); T24c shows all 32 have sibling context on the same Article page."
        ),
        "metrics": "32/3030 hard-orphan chunks (1.06%); 32/32 have sibling context on the same Confluence article page.",
        "impact": (
            "Not a current Confluence page defect; relevance depends on a future RAG indexing design, which does not yet exist."
        ),
        "correction": "Do not optimise prematurely; revisit when the RAG/indexing unit is designed.",
        "acceptance": "Future RAG evaluation determines whether metadata/context enrichment is necessary for independently indexed chunks.",
    },
]


OUT_OF_SCOPE = [
    {
        "id": "OOS-01",
        "area": "Tables / formulas",
        "reason": (
            "Not recovered as structured objects intentionally in the current POC because chunking and Confluence rendering strategy is not yet defined."
        ),
    },
    {
        "id": "OOS-02",
        "area": "Images / other rich FORMEX structures",
        "reason": "Intentionally outside the current POC scope.",
    },
    {
        "id": "OOS-03",
        "area": "RAG / embeddings / vector store / reranking",
        "reason": "The RAG layer does not exist yet and must be implemented/tested later.",
    },
]


HARNESS_CORRECTIONS = [
    {
        "id": "HARNESS-01",
        "test": "T24a2",
        "issue": "A strict no-gap assertion treated whitespace-only source gaps as failure.",
        "resolution": "Reclassified as harness issue because non-space coverage is 100%.",
    },
    {
        "id": "HARNESS-02",
        "test": "T24b",
        "issue": "Initial unanchored-continuation detector produced false positives such as legal point marker (da).",
        "resolution": "Do not use the raw count as a product KPI; several cases are rich-structure flattening or regex limitations.",
    },
    {
        "id": "HARNESS-03",
        "test": "T24c",
        "issue": "Naive suffix/prefix string matching produced 24 false overlaps of 2-3 characters.",
        "resolution": "Use T24a2 source positions as overlap oracle. Final metrics: 423 overlaps / 56,626 duplicated chars / 262 pages.",
    },
    {
        "id": "HARNESS-04",
        "test": "Historical reference note",
        "issue": "Old statement that Stage4 supports only R/L is obsolete.",
        "resolution": "Current runtime regex/type map supports R/L/D; keep the old statement marked obsolete.",
    },
]


BACKLOG = [
    {
        "order": 1,
        "phase": "P0 - Legal integrity",
        "item": "Implement global FORMEX modification stack",
        "depends_on": "",
        "why_first": "All downstream text/chunks must be legally active before any graph or retrieval work.",
        "verification": "Re-run T13/T22/T24a2 regression suite; zero stale deleted content.",
    },
    {
        "order": 2,
        "phase": "P1 - Legal references",
        "item": "Implement natural external citation extraction + canonical resolver",
        "depends_on": "1",
        "why_first": "Current Stage4 body-reference recursion is inert on the actual corpus.",
        "verification": "CRR cited-act coverage and Article 255 examples; provenance to source article/span.",
    },
    {
        "order": 3,
        "phase": "P1 - Legal references",
        "item": "Implement internal legal-address parser/graph",
        "depends_on": "1",
        "why_first": "Needed for article/paragraph/point navigation and future graph/RAG use.",
        "verification": "Suffix-sensitive tests: 63 != 63A; 63a == 63A.",
    },
    {
        "order": 4,
        "phase": "P2 - Pipeline contract",
        "item": "Introduce StageResult and outcome-driven pipeline status",
        "depends_on": "",
        "why_first": "A completed process must not be confused with complete acquisition/processing.",
        "verification": "T25 negative outcomes produce partial/failure status and appropriate exit code.",
    },
    {
        "order": 5,
        "phase": "P2 - Lineage",
        "item": "Add run_id / manifest / explicit worklists and isolate stage inputs",
        "depends_on": "4",
        "why_first": "Required for reproducibility and trustworthy coverage metrics.",
        "verification": "Old artefacts cannot influence a new run unless declared in the manifest.",
    },
    {
        "order": 6,
        "phase": "P2 - Resume",
        "item": "Decouple resume stages from unrelated upstream artefacts",
        "depends_on": "4,5",
        "why_first": "Makes restart/recovery deterministic and stage-specific.",
        "verification": "from_step=3 processes declared XML without loading Stage1 result.",
    },
    {
        "order": 7,
        "phase": "P3 - Document output",
        "item": "De-overlap Confluence reconstruction",
        "depends_on": "1",
        "why_first": "Avoid duplicated regulatory passages in published pages.",
        "verification": "T24c equivalent reports zero duplicated source spans in reconstructed pages.",
    },
    {
        "order": 8,
        "phase": "P3 - Metadata fidelity",
        "item": "Fix title/hierarchy serializer",
        "depends_on": "1",
        "why_first": "Improves navigation/filtering without changing legal body semantics.",
        "verification": "Canonical title/hierarchy comparison passes for all active articles.",
    },
    {
        "order": 9,
        "phase": "Future product scope",
        "item": "Design structured tables/formulas/images support",
        "depends_on": "Product decision",
        "why_first": "Intentionally deferred in the current POC.",
        "verification": "Dedicated design + tests only if scope is expanded.",
    },
    {
        "order": 10,
        "phase": "Future RAG",
        "item": "Implement retrieval/indexing layer and quantitative RAG evaluation",
        "depends_on": "1-8",
        "why_first": "RAG should be evaluated on a legally clean, traceable corpus.",
        "verification": (
            "Controlled questions include Article 510 current deadlines, Article 255 external acts, and Article 165 active-status behaviour."
        ),
    },
]


BUSINESS_STATEMENT = (
    "Le POC a validé la valeur du RAG sur un corpus présélectionné, mais l’audit montre que la fiabilité juridique "
    "de la consolidation et l’exhaustivité automatique des relations n’ont pas encore été validées."
)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def md_escape(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


write_csv(MATRIX_CSV, FINDINGS)
write_csv(BACKLOG_CSV, BACKLOG)

priority_counts: dict[str, int] = {}
status_counts: dict[str, int] = {}
for finding in FINDINGS:
    priority_counts[finding["priority"]] = priority_counts.get(finding["priority"], 0) + 1
    status_counts[finding["status"]] = status_counts.get(finding["status"], 0) + 1

summary = {
    "business_statement": BUSINESS_STATEMENT,
    "findings_total": len(FINDINGS),
    "priority_counts": priority_counts,
    "status_counts": status_counts,
    "out_of_scope": OUT_OF_SCOPE,
    "harness_corrections": HARNESS_CORRECTIONS,
    "backlog_items": len(BACKLOG),
    "correction_order": [item["item"] for item in BACKLOG],
    "production_code_modified": False,
    "network_used": False,
}

SUMMARY_JSON.write_text(
    json.dumps(summary, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

lines: list[str] = []
lines.append("# T26 — Synthèse finale de l’audit EKB/RKB")
lines.append("")
lines.append("## Conclusion exécutive")
lines.append("")
lines.append(BUSINESS_STATEMENT)
lines.append("")
lines.append(
    "La priorité est d’abord l’intégrité juridique du texte consolidé, puis l’exhaustivité et la provenance des relations, "
    "ensuite l’orchestration/lineage, et enfin les améliorations documentaires. Les structures riches et le RAG restent hors périmètre actuel."
)
lines.append("")
lines.append("## Matrice des constats")
lines.append("")
lines.append("| ID | Priorité | Domaine | Statut | Constat | Métriques clés |")
lines.append("|---|---|---|---|---|---|")
for finding in FINDINGS:
    lines.append(
        "| "
        + " | ".join(
            md_escape(finding[key])
            for key in ["id", "priority", "domain", "status", "title", "metrics"]
        )
        + " |"
    )

lines.append("")
lines.append("## Détail et critères d’acceptation")
lines.append("")
for finding in FINDINGS:
    lines.append(f"### {finding['id']} — {finding['title']}")
    lines.append("")
    lines.append(f"- **Priorité :** {finding['priority']}")
    lines.append(f"- **Statut :** {finding['status']}")
    lines.append(f"- **Preuve :** {finding['evidence']}")
    lines.append(f"- **Métriques :** {finding['metrics']}")
    lines.append(f"- **Impact :** {finding['impact']}")
    lines.append(f"- **Correction future :** {finding['correction']}")
    lines.append(f"- **Critère d’acceptation :** {finding['acceptance']}")
    lines.append("")

lines.append("## Hors périmètre volontaire")
lines.append("")
for item in OUT_OF_SCOPE:
    lines.append(f"- **{item['id']} — {item['area']} :** {item['reason']}")

lines.append("")
lines.append("## Corrections de harnais / reclassifications")
lines.append("")
for item in HARNESS_CORRECTIONS:
    lines.append(
        f"- **{item['id']} ({item['test']}) :** {item['issue']}  **Résolution :** {item['resolution']}"
    )

lines.append("")
lines.append("## Ordre de correction recommandé")
lines.append("")
lines.append("| Ordre | Phase | Correction | Dépendances | Vérification |")
lines.append("|---:|---|---|---|---|")
for item in BACKLOG:
    lines.append(
        "| "
        + " | ".join(
            md_escape(item[key])
            for key in ["order", "phase", "item", "depends_on", "verification"]
        )
        + " |"
    )

lines.append("")
lines.append("## Questions métier à réutiliser après implémentation du RAG")
lines.append("")
lines.append("1. **Article 510** — Quelles sont les échéances actuellement prévues par l’Article 510 du CRR ?")
lines.append("2. **Article 255** — Quels textes externes sont référencés par l’Article 255 ?")
lines.append("3. **Article 165** — Que prévoit actuellement l’Article 165 du CRR ?")
lines.append("")
lines.append(
    "Ces questions ne constituent pas encore un test RAG : la couche RAG n’existe pas. Elles servent de futurs cas de validation "
    "avant/après une fois le corpus corrigé et l’indexation implémentée."
)

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("=" * 120)
print("T26 - SYNTHESE FINALE DE L'AUDIT EKB/RKB")
print("=" * 120)
print()
print(BUSINESS_STATEMENT)
print()
print("Findings total :", len(FINDINGS))
print("Priority counts :", priority_counts)
print("Status counts :", status_counts)
print("Out-of-scope items :", len(OUT_OF_SCOPE))
print("Harness corrections :", len(HARNESS_CORRECTIONS))
print("Backlog items :", len(BACKLOG))
print()
print("CORRECTION ORDER")
for item in BACKLOG:
    print(f"{item['order']:>2}. {item['phase']} -> {item['item']}")
print()
print("Safety: network=False; production_code_modified=False")
print()
print("Outputs:")
print("-", MATRIX_CSV)
print("-", BACKLOG_CSV)
print("-", REPORT_MD)
print("-", SUMMARY_JSON)
print("=" * 120)
