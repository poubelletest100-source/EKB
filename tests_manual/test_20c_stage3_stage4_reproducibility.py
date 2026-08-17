from __future__ import annotations

from pathlib import Path
import copy
import hashlib
import json
import shutil
import sys
import tempfile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.xml_parser as xml_parser
import modules.chunking as chunking


print("=" * 120)
print("TEST 20c — REPRODUCTIBILITE COMPLETE LOCALE STAGE 3 -> STAGE 4")
print("=" * 120)


DOC_ID = "02013R0575-20260626"

SOURCE_DOC = (
    PROJECT_ROOT
    / "data"
    / "input"
    / DOC_ID
)


if not SOURCE_DOC.is_dir():
    raise FileNotFoundError(
        f"Package source absent : {SOURCE_DOC}"
    )


SOURCE_XML = SOURCE_DOC / "xml"

if not SOURCE_XML.is_dir():
    raise FileNotFoundError(
        f"Dossier XML source absent : {SOURCE_XML}"
    )


# =============================================================================
# HELPERS
# =============================================================================

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as handle:
        for block in iter(
            lambda: handle.read(1024 * 1024),
            b"",
        ):
            digest.update(block)

    return digest.hexdigest()


def load_json(path: Path):
    with path.open(
        "r",
        encoding="utf-8",
    ) as handle:
        return json.load(handle)


def snapshot_files(root: Path) -> dict:
    result = {}

    for path in sorted(
        p
        for p in root.rglob("*")
        if p.is_file()
    ):
        relative = str(
            path.relative_to(root)
        )

        result[relative] = {
            "size": path.stat().st_size,
            "sha256": sha256_file(path),
        }

    return result


def find_output_file(
    document_root: Path,
    suffix: str,
) -> Path | None:

    matches = sorted(
        document_root.rglob(
            f"*{suffix}"
        )
    )

    return (
        matches[0]
        if matches
        else None
    )


def extract_article_ids(data) -> list[str]:
    ids = []

    if not isinstance(data, list):
        return ids

    for item in data:

        if not isinstance(item, dict):
            continue

        metadata = item.get(
            "metadata"
        )

        if not isinstance(metadata, dict):
            continue

        value = metadata.get(
            "id"
        )

        if value not in (None, ""):
            ids.append(
                str(value)
            )

    return ids


def extract_chunk_signature(data) -> list[dict]:
    """
    Signature logique complète des chunks dans leur ordre.
    On conserve metadata + text + text_length.
    """

    result = []

    if not isinstance(data, list):
        return result

    for index, item in enumerate(
        data
    ):

        if not isinstance(item, dict):

            result.append(
                {
                    "index": index,
                    "raw": item,
                }
            )

            continue

        result.append(
            {
                "index": index,
                "metadata": copy.deepcopy(
                    item.get(
                        "metadata"
                    )
                ),
                "text": item.get(
                    "text"
                ),
                "text_length": item.get(
                    "text_length"
                ),
            }
        )

    return result


# =============================================================================
# PATCH DATA_PATH
# =============================================================================

class DataPathPatch:

    def __init__(
        self,
        new_path: Path,
    ):
        self.new_path = new_path
        self.saved = []


    def __enter__(self):

        targets = [
            config,
            xml_parser,
            chunking,
        ]

        for target in targets:

            # Cas "import config"
            sub_config = getattr(
                target,
                "config",
                None,
            )

            if (
                sub_config is not None
                and hasattr(
                    sub_config,
                    "DATA_PATH",
                )
            ):
                self.saved.append(
                    (
                        sub_config,
                        "DATA_PATH",
                        getattr(
                            sub_config,
                            "DATA_PATH",
                        ),
                    )
                )

                setattr(
                    sub_config,
                    "DATA_PATH",
                    self.new_path,
                )

            # Cas "from config import DATA_PATH"
            if hasattr(
                target,
                "DATA_PATH",
            ):
                self.saved.append(
                    (
                        target,
                        "DATA_PATH",
                        getattr(
                            target,
                            "DATA_PATH",
                        ),
                    )
                )

                setattr(
                    target,
                    "DATA_PATH",
                    self.new_path,
                )

        return self


    def __exit__(
        self,
        exc_type,
        exc,
        traceback,
    ):

        for (
            target,
            name,
            old_value,
        ) in reversed(
            self.saved
        ):
            setattr(
                target,
                name,
                old_value,
            )


# =============================================================================
# NEUTRALISATION DE LA RECURSION EXTERNE STAGE 4
# =============================================================================

class ExternalRecursionPatch:

    def __init__(self):
        self.saved = []


    def patch_attribute(
        self,
        obj,
        name,
        replacement,
    ):

        if (
            obj is not None
            and hasattr(
                obj,
                name,
            )
        ):
            self.saved.append(
                (
                    obj,
                    name,
                    getattr(
                        obj,
                        name,
                    ),
                )
            )

            setattr(
                obj,
                name,
                replacement,
            )


    def __enter__(self):

        possible_eli_modules = [
            getattr(
                chunking,
                "eli_scraper",
                None,
            ),
        ]


        # Empêche tout téléchargement externe éventuel.
        for module in possible_eli_modules:

            self.patch_attribute(
                module,
                "scrape_from_tuple",
                lambda *args, **kwargs: False,
            )

            self.patch_attribute(
                module,
                "run",
                lambda *args, **kwargs: [],
            )


        # Cas où les fonctions auraient été importées directement.
        self.patch_attribute(
            chunking,
            "scrape_from_tuple",
            lambda *args, **kwargs: False,
        )


        return self


    def __exit__(
        self,
        exc_type,
        exc,
        traceback,
    ):

        for (
            obj,
            name,
            old_value,
        ) in reversed(
            self.saved
        ):
            setattr(
                obj,
                name,
                old_value,
            )


# =============================================================================
# PREPARATION D'UN RUN
# =============================================================================

def prepare_run(
    root: Path,
) -> Path:

    input_root = (
        root
        / config.INPUTS_FOLDER
    )

    input_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    document_root = (
        input_root
        / DOC_ID
    )

    document_root.mkdir(
        parents=True,
        exist_ok=True,
    )

    shutil.copytree(
        SOURCE_XML,
        document_root / "xml",
    )

    eli_file = (
        SOURCE_DOC
        / "eli_url.txt"
    )

    if eli_file.is_file():

        shutil.copy2(
            eli_file,
            document_root / "eli_url.txt",
        )

    return document_root

# =============================================================================
# EXECUTION D'UN RUN
# =============================================================================

def execute_run(
    name: str,
    root: Path,
) -> dict:

    print()
    print("=" * 120)
    print(
        f"RUN {name}"
    )
    print("=" * 120)


    document_root = prepare_run(
        root
    )


    print(
        "DATA_PATH temporaire :",
        root,
    )

    print(
        "Document :",
        document_root,
    )


    # =========================================================================
    # STAGE 3
    # =========================================================================

    print()
    print("-" * 120)
    print("STAGE 3 — xml_parser.run()")
    print("-" * 120)


    stage3_exception = None
    stage3_result = None


    try:

        with DataPathPatch(
            root
        ):

            stage3_result = (
                xml_parser.run()
            )


    except Exception as exc:

        stage3_exception = exc


    print(
        "Retour Stage 3 :",
        stage3_result,
    )

    print(
        "Exception Stage 3 :",
        (
            repr(
                stage3_exception
            )
            if stage3_exception
            else None
        ),
    )


    if stage3_exception is not None:
        raise stage3_exception


    json_path = (
        document_root
        / "json"
        / f"{DOC_ID}.json"
    )


    print(
        "JSON Stage 3 :",
        json_path,
    )

    print(
        "JSON existe :",
        json_path.is_file(),
    )


    if not json_path.is_file():
        raise FileNotFoundError(
            f"JSON Stage 3 non produit : {json_path}"
        )


    stage3_sha = sha256_file(
        json_path
    )

    stage3_data = load_json(
        json_path
    )

    article_ids = extract_article_ids(
        stage3_data
    )


    print(
        "SHA256 JSON Stage 3 :",
        stage3_sha,
    )

    print(
        "Objets Stage 3 :",
        len(stage3_data)
        if isinstance(
            stage3_data,
            list,
        )
        else None,
    )

    print(
        "IDs Stage 3 :",
        len(article_ids),
    )


    # =========================================================================
    # STAGE 4
    # =========================================================================

    print()
    print("-" * 120)
    print("STAGE 4 — chunking.run()")
    print("-" * 120)


    stage4_exception = None
    stage4_result = None


    try:

        with (
            DataPathPatch(root),
            ExternalRecursionPatch(),
        ):

            stage4_result = (
                chunking.run()
            )


    except Exception as exc:

        stage4_exception = exc


    print(
        "Retour Stage 4 :",
        stage4_result,
    )

    print(
        "Exception Stage 4 :",
        (
            repr(
                stage4_exception
            )
            if stage4_exception
            else None
        ),
    )


    if stage4_exception is not None:
        raise stage4_exception


    chunked_path = (
        document_root
        / "json"
        / f"{DOC_ID}_chunked.json"
    )


    print(
        "JSON chunked :",
        chunked_path,
    )

    print(
        "Chunked existe :",
        chunked_path.is_file(),
    )


    if not chunked_path.is_file():

        candidates = sorted(
            document_root.rglob(
                "*chunked*.json"
            )
        )

        print(
            "Candidats chunked :",
            candidates,
        )

        raise FileNotFoundError(
            f"Chunked JSON non produit : {chunked_path}"
        )


    stage4_sha = sha256_file(
        chunked_path
    )

    stage4_data = load_json(
        chunked_path
    )

    chunk_signature = (
        extract_chunk_signature(
            stage4_data
        )
    )


    print(
        "SHA256 JSON Stage 4 :",
        stage4_sha,
    )

    print(
        "Chunks :",
        len(stage4_data)
        if isinstance(
            stage4_data,
            list,
        )
        else None,
    )


    # =========================================================================
    # SNAPSHOT
    # =========================================================================

    snapshot = snapshot_files(
        document_root
    )


    return {
        "name": name,
        "root": root,
        "document_root": document_root,

        "stage3_result": stage3_result,
        "stage3_sha": stage3_sha,
        "stage3_data": stage3_data,
        "article_ids": article_ids,

        "stage4_result": stage4_result,
        "stage4_sha": stage4_sha,
        "stage4_data": stage4_data,
        "chunk_signature": chunk_signature,

        "snapshot": snapshot,
    }


# =============================================================================
# EXECUTION A / B
# =============================================================================

with tempfile.TemporaryDirectory(
    prefix="ekb_rpc_20c_"
) as temp_dir:

    temp_root = Path(
        temp_dir
    )

    run_a_root = (
        temp_root
        / "A"
    )

    run_b_root = (
        temp_root
        / "B"
    )

    run_a_root.mkdir()
    run_b_root.mkdir()


    run_a = execute_run(
        "A",
        run_a_root,
    )

    run_b = execute_run(
        "B",
        run_b_root,
    )


    # =========================================================================
    # COMPARAISON STAGE 3
    # =========================================================================

    print()
    print("=" * 120)
    print("COMPARAISON STAGE 3")
    print("=" * 120)


    stage3_bytes_equal = (
        run_a["stage3_sha"]
        == run_b["stage3_sha"]
    )

    stage3_semantic_equal = (
        run_a["stage3_data"]
        == run_b["stage3_data"]
    )

    article_ids_equal = (
        run_a["article_ids"]
        == run_b["article_ids"]
    )

    article_id_sets_equal = (
        set(
            run_a["article_ids"]
        )
        ==
        set(
            run_b["article_ids"]
        )
    )


    print(
        "SHA JSON identique :",
        stage3_bytes_equal,
    )

    print(
        "JSON sémantiquement identique :",
        stage3_semantic_equal,
    )

    print(
        "Séquence IDs identique :",
        article_ids_equal,
    )

    print(
        "Ensemble IDs identique :",
        article_id_sets_equal,
    )

    print(
        "Nombre objets A :",
        len(
            run_a["stage3_data"]
        ),
    )

    print(
        "Nombre objets B :",
        len(
            run_b["stage3_data"]
        ),
    )


    # =========================================================================
    # COMPARAISON STAGE 4
    # =========================================================================

    print()
    print("=" * 120)
    print("COMPARAISON STAGE 4")
    print("=" * 120)


    stage4_bytes_equal = (
        run_a["stage4_sha"]
        == run_b["stage4_sha"]
    )

    stage4_semantic_equal = (
        run_a["stage4_data"]
        == run_b["stage4_data"]
    )

    chunk_signature_equal = (
        run_a["chunk_signature"]
        == run_b["chunk_signature"]
    )


    print(
        "SHA chunked identique :",
        stage4_bytes_equal,
    )

    print(
        "Chunked JSON sémantiquement identique :",
        stage4_semantic_equal,
    )

    print(
        "Ordre + metadata + texte chunks identiques :",
        chunk_signature_equal,
    )

    print(
        "Nombre chunks A :",
        len(
            run_a["stage4_data"]
        ),
    )

    print(
        "Nombre chunks B :",
        len(
            run_b["stage4_data"]
        ),
    )


    # =========================================================================
    # PREMIERE DIFFERENCE EVENTUELLE STAGE 3
    # =========================================================================

    if not stage3_semantic_equal:

        print()
        print("-" * 120)
        print("PREMIERE DIFFERENCE STAGE 3")
        print("-" * 120)

        max_len = max(
            len(run_a["stage3_data"]),
            len(run_b["stage3_data"]),
        )

        for index in range(
            max_len
        ):

            a = (
                run_a["stage3_data"][index]
                if index < len(
                    run_a["stage3_data"]
                )
                else None
            )

            b = (
                run_b["stage3_data"][index]
                if index < len(
                    run_b["stage3_data"]
                )
                else None
            )

            if a != b:

                print(
                    "Index :",
                    index,
                )

                print(
                    "A :",
                    repr(a)[:5000],
                )

                print(
                    "B :",
                    repr(b)[:5000],
                )

                break


    # =========================================================================
    # PREMIERE DIFFERENCE EVENTUELLE STAGE 4
    # =========================================================================

    if not stage4_semantic_equal:

        print()
        print("-" * 120)
        print("PREMIERE DIFFERENCE STAGE 4")
        print("-" * 120)

        max_len = max(
            len(run_a["stage4_data"]),
            len(run_b["stage4_data"]),
        )

        for index in range(
            max_len
        ):

            a = (
                run_a["stage4_data"][index]
                if index < len(
                    run_a["stage4_data"]
                )
                else None
            )

            b = (
                run_b["stage4_data"][index]
                if index < len(
                    run_b["stage4_data"]
                )
                else None
            )

            if a != b:

                print(
                    "Index :",
                    index,
                )

                print(
                    "A :",
                    repr(a)[:5000],
                )

                print(
                    "B :",
                    repr(b)[:5000],
                )

                break


    # =========================================================================
    # COMPARAISON FICHIERS GENERES
    # =========================================================================

    print()
    print("=" * 120)
    print("COMPARAISON SNAPSHOTS DISQUE")
    print("=" * 120)


    common_files = (
        set(
            run_a["snapshot"]
        )
        &
        set(
            run_b["snapshot"]
        )
    )

    only_a = (
        set(
            run_a["snapshot"]
        )
        -
        set(
            run_b["snapshot"]
        )
    )

    only_b = (
        set(
            run_b["snapshot"]
        )
        -
        set(
            run_a["snapshot"]
        )
    )


    differing_common_files = []


    for relative in sorted(
        common_files
    ):

        if (
            run_a["snapshot"][relative]
            != run_b["snapshot"][relative]
        ):

            differing_common_files.append(
                relative
            )


    print(
        "Fichiers A :",
        len(
            run_a["snapshot"]
        ),
    )

    print(
        "Fichiers B :",
        len(
            run_b["snapshot"]
        ),
    )

    print(
        "Seulement A :",
        len(
            only_a
        ),
    )

    print(
        "Seulement B :",
        len(
            only_b
        ),
    )

    print(
        "Fichiers communs différents :",
        len(
            differing_common_files
        ),
    )


    if only_a:

        print(
            "Exemples seulement A :",
            sorted(
                only_a
            )[:20],
        )


    if only_b:

        print(
            "Exemples seulement B :",
            sorted(
                only_b
            )[:20],
        )


    if differing_common_files:

        print()
        print(
            "Exemples fichiers différents :"
        )

        for relative in (
            differing_common_files[:20]
        ):

            print()
            print(
                relative
            )

            print(
                "  A :",
                run_a[
                    "snapshot"
                ][relative],
            )

            print(
                "  B :",
                run_b[
                    "snapshot"
                ][relative],
            )


    disk_snapshot_equal = (
        not only_a
        and not only_b
        and not differing_common_files
    )


    # =========================================================================
    # SYNTHESE
    # =========================================================================

    print()
    print("=" * 120)
    print("SYNTHESE TEST 20c")
    print("=" * 120)


    print(
        "stage3_bytes_equal :",
        stage3_bytes_equal,
    )

    print(
        "stage3_semantic_equal :",
        stage3_semantic_equal,
    )

    print(
        "article_ids_equal_ordered :",
        article_ids_equal,
    )

    print(
        "article_id_sets_equal :",
        article_id_sets_equal,
    )

    print(
        "stage4_bytes_equal :",
        stage4_bytes_equal,
    )

    print(
        "stage4_semantic_equal :",
        stage4_semantic_equal,
    )

    print(
        "chunk_signature_equal :",
        chunk_signature_equal,
    )

    print(
        "disk_snapshot_equal :",
        disk_snapshot_equal,
    )


    reproducible_core = all(
        [
            stage3_semantic_equal,
            article_ids_equal,
            stage4_semantic_equal,
            chunk_signature_equal,
        ]
    )


    reproducible_byte_for_byte = all(
        [
            stage3_bytes_equal,
            stage4_bytes_equal,
            disk_snapshot_equal,
        ]
    )


    print()
    print(
        "REPRODUCTIBILITE LOGIQUE COMPLETE :",
        reproducible_core,
    )

    print(
        "REPRODUCTIBILITE OCTET-PAR-OCTET COMPLETE :",
        reproducible_byte_for_byte,
    )


print()
print("=" * 120)
print("FIN")
print("=" * 120)