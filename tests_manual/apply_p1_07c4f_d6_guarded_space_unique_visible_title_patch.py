
from __future__ import annotations
import ast, importlib.util, json, os, shutil, sys, tempfile
from hashlib import sha256
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PRODUCTION = ROOT / "modules" / "confluencer.py"
BACKUP = ROOT / "modules" / "confluencer.py.p1_07c4f_d6_pre_patch.bak"
CANDIDATE = ROOT / "tests_manual" / ".p1_07c4f_d6_confluencer_candidate.py"
EVIDENCE_JSON = ROOT / "tests_manual" / "test_p1_07c4f_d6" / "guarded_space_unique_title_patch_evidence.json"
C4F_STATE = ROOT / "tests_manual" / "test_p1_07c4f" / "real_publication_state.json"
C4F_SUBSET = ROOT / "tests_manual" / "test_p1_07c4f" / "aifmd_069A_subset_chunked.json"
STAGE4_SUMS = ROOT / "tests_manual" / "test_p1_07c1c" / "STAGE4_CHUNKED_SHA256SUMS.txt"
D2_V2_EVIDENCE = ROOT / "tests_manual" / "test_p1_07c4f_d2" / "runs" / "20260817T011554.421654Z_space_wide_title_collision_anatomy_v2.json"
D3_EVIDENCE = ROOT / "tests_manual" / "test_p1_07c4f_d3" / "runs" / "20260817T012013.028018Z_regulation_title_normalization_anatomy.json"
D4_EVIDENCE = ROOT / "tests_manual" / "test_p1_07c4f_d4" / "runs" / "20260817T012313.336770Z_full_stage4_space_unique_title_strategy_audit.json"
D5_HARNESS = ROOT / "tests_manual" / "test_p1_07c4f_d5_distinct_local_space_unique_title_contract_red.py"
D5_EVIDENCE = ROOT / "tests_manual" / "test_p1_07c4f_d5" / "20260817T012629.341095Z_distinct_local_space_unique_title_contract_red.json"

EXPECTED_PRE_PATCH_SHA256 = "b055aaf523c34947aa4346800e70e215a4211ec15898babb4c60170496ed1ac7"
EXPECTED_CP_METHOD_SHA256 = "9c99f58c9c53346d9bebff85a0bc498693ee72cc9e3c9fb69fa0cf44a9cc51e9"
EXPECTED_HASHES = {
    D2_V2_EVIDENCE: "330fc8be5e26969aa0510df1be4e508c433a102c10265ff3dc58559a41b157cd",
    D3_EVIDENCE: "c76c8c25279b35eb3a444ce315068c6ac9ae5e7f99d1d42996922b07ca87e2a7",
    D4_EVIDENCE: "b294ce5a40c97019ade7e602276a4d55f2d1fba13d8c6fb8a59ab7d6bc81a99e",
    D5_HARNESS: "41ee76ed483d2fbc73c614497c81ee57e487946e8ce3f74a8ab81f5391e56fdd",
    D5_EVIDENCE: "41ceb534b99c45fddd4067563381e202906bf401811dd89e6d3cdb24deeb02f7",
    C4F_STATE: "eba7f30209e3f991c6c89a4894bc7cfe97c70d75cad507b8d9a607b4ef2bdc34",
    STAGE4_SUMS: "be12822d97b692cb92210aace1eaece9ca43abbe5a53b42e18cf9e3e6673d0d0",
}

REG_ID = "02011L0061-20260416"
ROOT_PAGE_ID = "2981890"
RAW_REGULATION_TITLE = (
    "Directive 2011/61/EU of the European Parliament and of the Council\n"
    "of 8 June 2011\n"
    "on Alternative Investment Fund Managers and amending Directives 2003/41/EC and 2009/65/EC and Regulations (EC) No 1060/2009 and (EU) No 1095/2010\n"
    "(Text with E"
)
RAW_CHAPTER_TITLE = "CHAPTER XTRANSITIONAL AND FINAL PROVISIONS : TRANSITIONAL AND FINAL PROVISIONS"
ARTICLE_69A_TITLE = "Article 69a : Assessment of the passport regime"
ARTICLE_69_DASH_A_TITLE = "Article 69-a : Other review"
SOURCE_69A = "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69a > 069A"
SOURCE_69_DASH_A = "CL2011L0061EN0080010.0001.xml > 2011/61 > 32011L0061 > 174 > CHAPTER XTRANSITIONAL AND FINAL PROVISIONS > Article 69-a > 069A"

OLD_HOOK = '''    if control_plane is not None:
        client = _ControlPlaneClientAdapter(
            client,
            control_plane,
        )'''

NEW_HOOK = '''    if control_plane is not None:
        client = _ControlPlaneClientAdapter(
            client,
            control_plane,
            reg_id,
        )
    else:
        client = _ConfluenceVisibleTitleClientAdapter(
            client,
            reg_id,
        )'''

OLD_ADAPTER = '''class _ControlPlaneClientAdapter:
    def __init__(
        self,
        delegate,
        control_plane,
    ):
        self._delegate = delegate
        self._control_plane = control_plane

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        operation_key = _control_plane_operation_key(
            title,
            body,
            parent_id,
        )

        return self._control_plane.create_or_update_page(
            operation_key,
            title,
            body,
            parent_id,
        )

    def __getattr__(
        self,
        name,
    ):
        return getattr(
            self._delegate,
            name,
        )'''

NEW_ADAPTER = '''def _confluence_visible_title(
    title,
    reg_id,
):
    # Return the space-unique human-visible Confluence page title.
    base_title = (
        str(title)
        .replace("\\r\\n", " ")
        .replace("\\r", " ")
        .replace("\\n", " ")
    )
    reg_id = str(reg_id)

    if not reg_id:
        raise ValueError(
            "reg_id must not be empty when rendering a Confluence page title"
        )

    return base_title + " — " + reg_id


class _ConfluenceVisibleTitleClientAdapter:
    # Apply visible-title rendering on the legacy client path only.

    def __init__(
        self,
        delegate,
        reg_id,
    ):
        self._delegate = delegate
        self._reg_id = str(reg_id)

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        return self._delegate.create_or_update_page(
            _confluence_visible_title(
                title,
                self._reg_id,
            ),
            body,
            parent_id,
        )

    def __getattr__(
        self,
        name,
    ):
        return getattr(
            self._delegate,
            name,
        )


class _ControlPlaneClientAdapter:
    def __init__(
        self,
        delegate,
        control_plane,
        reg_id,
    ):
        self._delegate = delegate
        self._control_plane = control_plane
        self._reg_id = str(reg_id)

    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):
        operation_key = _control_plane_operation_key(
            title,
            body,
            parent_id,
        )

        visible_title = _confluence_visible_title(
            title,
            self._reg_id,
        )

        return self._control_plane.create_or_update_page(
            operation_key,
            visible_title,
            body,
            parent_id,
        )

    def __getattr__(
        self,
        name,
    ):
        return getattr(
            self._delegate,
            name,
        )'''

def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()

def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")

def top_classes(tree):
    return {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}

def class_methods(node):
    return {n.name: n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}

def node_source(source, node):
    return ast.get_source_segment(source, node) or ""

def node_hash(source, node):
    return sha256(node_source(source, node).encode("utf-8")).hexdigest()

def cp_method_hash(source: str) -> str:
    tree = ast.parse(source)
    cls = top_classes(tree).get("PublicationControlPlane")
    if cls is None:
        raise RuntimeError("PublicationControlPlane missing")
    method = class_methods(cls).get("create_or_update_page")
    if method is None:
        raise RuntimeError("PublicationControlPlane.create_or_update_page missing")
    return node_hash(source, method)

def build_candidate(source: str) -> str:
    if source.count(OLD_ADAPTER) != 1:
        raise RuntimeError(f"OLD_ADAPTER replacement count must be 1, got {source.count(OLD_ADAPTER)}")
    if source.count(OLD_HOOK) != 1:
        raise RuntimeError(f"OLD_HOOK replacement count must be 1, got {source.count(OLD_HOOK)}")
    if "_ConfluenceVisibleTitleClientAdapter" in source or "def _confluence_visible_title(" in source:
        raise RuntimeError("Visible-title patch already appears present")

    updated = source.replace(OLD_ADAPTER, NEW_ADAPTER, 1)
    updated = updated.replace(OLD_HOOK, NEW_HOOK, 1)
    compile(updated, str(PRODUCTION), "exec")

    reverse = updated.replace(NEW_ADAPTER, OLD_ADAPTER, 1).replace(NEW_HOOK, OLD_HOOK, 1)
    if reverse != source:
        raise RuntimeError("Candidate contains changes outside the two allowed replacements")
    if cp_method_hash(updated) != cp_method_hash(source):
        raise RuntimeError("PublicationControlPlane.create_or_update_page changed")
    return updated

def import_module_from_path(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Could not create candidate import spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class RecordingCP:
    def __init__(self):
        self.calls = []
        self.counter = 0
    def create_or_update_page(self, operation_key, title, body, parent_id):
        self.counter += 1
        result = (f"d6-page-{self.counter}", "created")
        self.calls.append({"operation_key": str(operation_key), "title": str(title), "body": str(body), "parent_id": str(parent_id)})
        return result

class RecordingLegacy:
    def __init__(self):
        self.calls = []
        self.counter = 0
    def create_or_update_page(self, title, body, parent_id):
        self.counter += 1
        result = (f"d6-page-{self.counter}", "created")
        self.calls.append({"title": str(title), "body": str(body), "parent_id": str(parent_id)})
        return result

class Bypass:
    def __init__(self):
        self.calls = []
    def create_or_update_page(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        raise AssertionError("publish_regulation bypassed control plane")

def normalize_title(value: str) -> str:
    return str(value).replace("\r\n", " ").replace("\r", " ").replace("\n", " ")

def target_titles():
    suffix = " — " + REG_ID
    return [
        normalize_title(RAW_REGULATION_TITLE) + suffix,
        normalize_title(RAW_CHAPTER_TITLE) + suffix,
        normalize_title(ARTICLE_69A_TITLE) + suffix,
        normalize_title(ARTICLE_69_DASH_A_TITLE) + suffix,
    ]

def target_keys():
    return [
        "page:" + ROOT_PAGE_ID + ":" + RAW_REGULATION_TITLE,
        "page:d6-page-1:" + RAW_CHAPTER_TITLE,
        "source:" + SOURCE_69A,
        "source:" + SOURCE_69_DASH_A,
    ]

def validate_behavior(path: Path) -> dict[str, Any]:
    module = import_module_from_path(path, "modules._p1_07c4f_d6_candidate")
    publish = getattr(module, "publish_regulation")
    cp = RecordingCP()
    bypass = Bypass()
    r1 = publish(REG_ID, C4F_SUBSET, bypass, ROOT_PAGE_ID, control_plane=cp)
    cp_titles = [r["title"] for r in cp.calls]
    cp_keys = [r["operation_key"] for r in cp.calls]
    cp_checks = {
        "result_exact": r1 == {"created": 4, "updated": 0, "failed": 0},
        "four_calls": len(cp.calls) == 4,
        "bypass_zero": bypass.calls == [],
        "operation_keys_exact_legacy": cp_keys == target_keys(),
        "visible_titles_exact": cp_titles == target_titles(),
        "visible_titles_crlf_free": all("\n" not in t and "\r" not in t for t in cp_titles),
        "bodies_nonempty": all(bool(r["body"]) for r in cp.calls),
        "hierarchy_exact": (
            cp.calls[0]["parent_id"] == ROOT_PAGE_ID and
            cp.calls[1]["parent_id"] == "d6-page-1" and
            cp.calls[2]["parent_id"] == "d6-page-2" and
            cp.calls[3]["parent_id"] == "d6-page-2"
        ),
    }

    legacy = RecordingLegacy()
    r2 = publish(REG_ID, C4F_SUBSET, legacy, ROOT_PAGE_ID)
    legacy_titles = [r["title"] for r in legacy.calls]
    legacy_checks = {
        "result_exact": r2 == {"created": 4, "updated": 0, "failed": 0},
        "four_calls": len(legacy.calls) == 4,
        "visible_titles_exact": legacy_titles == target_titles(),
        "visible_titles_crlf_free": all("\n" not in t and "\r" not in t for t in legacy_titles),
        "bodies_nonempty": all(bool(r["body"]) for r in legacy.calls),
    }
    return {
        "green": all(cp_checks.values()) and all(legacy_checks.values()),
        "control_plane": {"checks": cp_checks, "titles": cp_titles, "operation_keys": cp_keys, "result": r1},
        "legacy": {"checks": legacy_checks, "titles": legacy_titles, "result": r2},
    }

def gate_chain() -> dict[str, bool]:
    d2, d3, d4, d5 = map(load_json, [D2_V2_EVIDENCE, D3_EVIDENCE, D4_EVIDENCE, D5_EVIDENCE])
    d5_target = d5.get("target_checks") or {}
    return {
        "D2_collision_confirmed": (
            d2.get("status") == "DIAGNOSTIC_COMPLETE" and
            d2.get("classification") == "CONFLUENCE_SPACE_WIDE_ARTICLE_TITLE_COLLISION_CONFIRMED"
        ),
        "D3_normalization_confirmed": (
            d3.get("status") == "DIAGNOSTIC_COMPLETE" and
            d3.get("classification") == "CONFLUENCE_REGULATION_TITLE_NEWLINE_TO_SPACE_NORMALIZATION_CONFIRMED"
        ),
        "D4_full_stage4_strategy_green": (
            d4.get("status") == "GREEN" and
            d4.get("classification") == "FULL_STAGE4_SPACE_UNIQUE_REG_ID_SUFFIX_STRATEGY_GREEN" and
            (d4.get("candidate_audit") or {}).get("exact_group_count") == 0 and
            (d4.get("candidate_audit") or {}).get("casefold_group_count") == 0
        ),
        "D5_clean_product_red": (
            d5.get("status") == "RED" and
            d5.get("classification") == "CLEAN_PRODUCT_SPACE_UNIQUE_TITLE_CONTRACT_RED" and
            d5_target.get("all_visible_titles_end_with_reg_id_suffix") is False and
            d5_target.get("all_visible_titles_have_no_cr_lf") is False and
            d5_target.get("exact_four_target_titles") is False and
            d5_target.get("target_titles_unique_exact") is True and
            d5_target.get("target_titles_unique_nfc_casefold") is True and
            d5_target.get("legacy_unsuffixed_article_titles_not_emitted") is False
        ),
    }

def atomic_write(path: Path, data: bytes) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()

def main() -> int:
    print("=" * 120)
    print("P1-07C4F-D6 — GUARDED SPACE-UNIQUE CONFLUENCE VISIBLE-TITLE PATCH")
    print("=" * 120)
    evidence = {"phase": "P1-07C4F-D6", "status": "RUNNING", "classification": None, "checks": {}, "error": None}
    backup_written = False
    production_written = False
    try:
        print("\n1. FROZEN PRE-PATCH / RED GATES")
        print("-" * 120)
        if digest(PRODUCTION) != EXPECTED_PRE_PATCH_SHA256:
            raise RuntimeError("Production pre-patch SHA256 mismatch")
        for path, expected in EXPECTED_HASHES.items():
            actual = digest(path) if path.is_file() else None
            ok = actual == expected
            print(path.relative_to(ROOT), "PASS" if ok else "FAIL")
            if not ok:
                raise RuntimeError(f"Frozen hash mismatch: {path.relative_to(ROOT)}")
        gates = gate_chain()
        for name, ok in gates.items():
            print(name + ":", "PASS" if ok else "FAIL")
        if not all(gates.values()):
            raise RuntimeError("Semantic D2/D3/D4/D5 gate failed")
        if BACKUP.exists() or EVIDENCE_JSON.exists():
            raise RuntimeError("D6 backup/evidence already exists; refusing immutable overwrite")

        pre_source = PRODUCTION.read_bytes().decode("utf-8")
        state_before = C4F_STATE.read_bytes()
        stage4_before = STAGE4_SUMS.read_bytes()
        pre_cp_hash = cp_method_hash(pre_source)
        print("pre-patch SHA256:", digest(PRODUCTION))
        print("control-plane method SHA256:", pre_cp_hash)
        if pre_cp_hash != EXPECTED_CP_METHOD_SHA256:
            raise RuntimeError("Certified PublicationControlPlane method hash changed")

        print("\n2. BUILD / COMPILE CANDIDATE")
        print("-" * 120)
        candidate_source = build_candidate(pre_source)
        candidate_bytes = candidate_source.encode("utf-8")
        candidate_sha = sha256(candidate_bytes).hexdigest()
        CANDIDATE.parent.mkdir(parents=True, exist_ok=True)
        CANDIDATE.write_bytes(candidate_bytes)
        print("candidate SHA256:", candidate_sha)
        print("candidate compile: PASS")
        print("control-plane method unchanged:", cp_method_hash(candidate_source) == pre_cp_hash)

        print("\n3. PRE-WRITE BEHAVIORAL VALIDATION")
        print("-" * 120)
        behavior = validate_behavior(CANDIDATE)
        for route in ["control_plane", "legacy"]:
            print(route + ":")
            for name, ok in behavior[route]["checks"].items():
                print("  " + name + ":", "PASS" if ok else "FAIL")
        if not behavior["green"]:
            raise RuntimeError("Candidate behavioral validation failed")

        prewrite = {
            "production_exact_prepatch": digest(PRODUCTION) == EXPECTED_PRE_PATCH_SHA256,
            "checkpoint_exact": digest(C4F_STATE) == EXPECTED_HASHES[C4F_STATE],
            "stage4_exact": digest(STAGE4_SUMS) == EXPECTED_HASHES[STAGE4_SUMS],
            "candidate_file_exact": digest(CANDIDATE) == candidate_sha,
            "candidate_differs_from_prepatch": candidate_sha != EXPECTED_PRE_PATCH_SHA256,
        }
        for name, ok in prewrite.items():
            print(name + ":", "PASS" if ok else "FAIL")
        if not all(prewrite.values()):
            raise RuntimeError("Pre-write immutability gate failed")

        print("\n4. BACKUP / GUARDED PRODUCTION WRITE")
        print("-" * 120)
        shutil.copyfile(PRODUCTION, BACKUP)
        backup_written = True
        if digest(BACKUP) != EXPECTED_PRE_PATCH_SHA256:
            raise RuntimeError("Backup hash mismatch; production write aborted")
        print("backup SHA256:", digest(BACKUP))

        atomic_write(PRODUCTION, candidate_bytes)
        production_written = True
        post_sha = digest(PRODUCTION)
        print("post-patch SHA256:", post_sha)
        if post_sha != candidate_sha:
            raise RuntimeError("Production does not equal validated candidate")

        print("\n5. POST-WRITE SEAL / SMOKE")
        print("-" * 120)
        post_source = PRODUCTION.read_bytes().decode("utf-8")
        post_behavior = validate_behavior(PRODUCTION)
        post_checks = {
            "production_matches_candidate": post_sha == candidate_sha,
            "backup_exact_prepatch": digest(BACKUP) == EXPECTED_PRE_PATCH_SHA256,
            "control_plane_method_unchanged": cp_method_hash(post_source) == EXPECTED_CP_METHOD_SHA256,
            "checkpoint_byte_identical": C4F_STATE.read_bytes() == state_before,
            "stage4_byte_identical": STAGE4_SUMS.read_bytes() == stage4_before,
            "post_behavioral_smoke_green": post_behavior["green"],
        }
        for name, ok in post_checks.items():
            print(name + ":", "PASS" if ok else "FAIL")
        if not all(post_checks.values()):
            raise RuntimeError("Post-write seal failed")

        evidence.update({
            "status": "PATCH_APPLIED_GUARDED_GREEN",
            "classification": "GUARDED_SPACE_UNIQUE_VISIBLE_TITLE_PATCH_GREEN",
            "pre_patch_sha256": EXPECTED_PRE_PATCH_SHA256,
            "post_patch_sha256": post_sha,
            "candidate_sha256": candidate_sha,
            "backup_sha256": digest(BACKUP),
            "control_plane_method_sha256": cp_method_hash(post_source),
            "c4f_state_sha256": digest(C4F_STATE),
            "stage4_sums_sha256": digest(STAGE4_SUMS),
            "gates": gates,
            "checks": {**prewrite, **post_checks, "prewrite_behavior_green": behavior["green"]},
            "prewrite_behavior": behavior,
            "postwrite_behavior": post_behavior,
        })
        print("classification:", evidence["classification"])

    except Exception as exc:
        evidence["status"] = "PATCH_APPLICATOR_RED"
        evidence["classification"] = "C4F_D6_GUARDED_PATCH_APPLICATOR_RED"
        evidence["error"] = f"{type(exc).__name__}: {exc}"
        print("\nP1-07C4F-D6 RED:", evidence["error"])
        print("Production write reached:", production_written)
        if production_written:
            print("IMPORTANT: preserve production/backup state; do not silently restore or rerun.")
    finally:
        evidence["backup_write_reached"] = backup_written
        evidence["production_write_reached"] = production_written
        evidence["production_sha256_final"] = digest(PRODUCTION) if PRODUCTION.is_file() else None
        evidence["backup_sha256_final"] = digest(BACKUP) if BACKUP.is_file() else None
        evidence["candidate_sha256_final"] = digest(CANDIDATE) if CANDIDATE.is_file() else None
        evidence["c4f_state_sha256_final"] = digest(C4F_STATE) if C4F_STATE.is_file() else None
        evidence["stage4_sums_sha256_final"] = digest(STAGE4_SUMS) if STAGE4_SUMS.is_file() else None
        if not EVIDENCE_JSON.exists():
            write_json(EVIDENCE_JSON, evidence)
            print("Evidence:", EVIDENCE_JSON.relative_to(ROOT))
            print("Evidence SHA256:", digest(EVIDENCE_JSON))
        else:
            print("Evidence exists; not overwritten:", EVIDENCE_JSON.relative_to(ROOT))
        print("Production SHA256:", evidence["production_sha256_final"])
        print("C4F state SHA256:", evidence["c4f_state_sha256_final"])
        print("Stage4 sums SHA256:", evidence["stage4_sums_sha256_final"])

    if evidence["status"] == "PATCH_APPLIED_GUARDED_GREEN":
        print("P1-07C4F-D6: GUARDED PATCH GREEN — independent post-patch behavioral certification still required.")
        return 0
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
