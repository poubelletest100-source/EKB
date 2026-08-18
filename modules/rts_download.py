"""Étape 1 : chargement Excel, téléchargement PDF et extraction des liens."""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import deque
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import PyPDF2
import requests

import config
from modules.http_client import build_session


URL_COLUMN_CANDIDATES = (
    "URL_RTS",
    "URL",
    "url",
    "rts_url",
    "download_url",
    "URL RTS",
)

TYPE_TO_CELEX_CODE = {
    "regulation": "R",
    "directive": "L",
    "decision": "D",
    "delegated regulation": "R",
    "implementing regulation": "R",
    "delegated directive": "L",
    "implementing directive": "L",
}

CELEX_CODE_TO_TYPE = {
    "R": "Regulation",
    "L": "Directive",
    "D": "Decision",
}


def _clean_celex(value: object) -> str:
    text = str(value).strip().upper()
    text = re.sub(r"^CELEX\s*:\s*", "", text)
    if text.endswith(".0"):
        text = text[:-2]
    return text


def parse_celex_id(value: object) -> tuple[str, int, str, int]:
    """Parse 32013R0575 -> (id, 2013, R, 575)."""
    celex = _clean_celex(value)
    match = re.fullmatch(r"3(\d{4})([A-Z])(\d+)", celex)
    if not match:
        raise ValueError(f"CELEX non supporté ou invalide : {value!r}")
    return celex, int(match.group(1)), match.group(2), int(match.group(3))


def _normalize_type(value: object) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError("Type vide.")
    key = text.lower()
    if key in TYPE_TO_CELEX_CODE:
        return text
    # Accepte directement R / L / D.
    if text.upper() in CELEX_CODE_TO_TYPE:
        return CELEX_CODE_TO_TYPE[text.upper()]
    raise ValueError(f"Type de document non supporté : {value!r}")


def construct_celex_id(row: pd.Series) -> str:
    """Construit un CELEX à partir de Type / Year / Number."""
    doc_type = _normalize_type(row["Type"])
    code = TYPE_TO_CELEX_CODE[doc_type.lower()]
    year = int(row["Year"])
    number = int(row["Number"])
    return f"3{year:04d}{code}{number:04d}"


def construct_celex(row: pd.Series) -> str:
    """Compatibilité avec l'ancien code : retourne CELEX:<id>."""
    return f"CELEX:{construct_celex_id(row)}"


def build_eurlex_pdf_url(celex_id: str) -> str:
    celex_id = _clean_celex(celex_id)
    return (
        f"{config.EURLEX_BASE_URL}/legal-content/EN/TXT/PDF/"
        f"?uri=CELEX:{celex_id}"
    )


def _find_column(df: pd.DataFrame, candidates: tuple[str, ...]) -> Optional[str]:
    lookup = {str(c).strip().lower(): c for c in df.columns}
    for candidate in candidates:
        found = lookup.get(candidate.strip().lower())
        if found is not None:
            return found
    return None


def load_reference_excel(
    ref_file_path: str | Path = config.REF_FILE_PATH,
) -> pd.DataFrame:
    """Charge TEXTS_EURLEX.xlsx et normalise les colonnes nécessaires.

    Formats acceptés :
    - une colonne CELEX ;
    - ou les colonnes Type / Year / Number.

    Seules les URL_RTS HTTPS sont éligibles au téléchargement RTS ; toute
    valeur absente, vide ou non-HTTPS est normalisée en chaîne vide.
    """
    path = Path(ref_file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Fichier Excel introuvable : {path}")

    df = pd.read_excel(path, engine="openpyxl")
    df.columns = [str(c).strip() for c in df.columns]

    celex_col = _find_column(df, ("CELEX", "celex_id", "CELEX_ID"))
    type_col = _find_column(df, ("Type", "Document Type", "doc_type"))
    year_col = _find_column(df, ("Year", "Année", "Annee"))
    number_col = _find_column(df, ("Number", "Numero", "Numéro", "No"))

    if celex_col is None and not all((type_col, year_col, number_col)):
        raise ValueError(
            "Le fichier doit contenir soit une colonne CELEX, soit "
            "les colonnes Type, Year et Number. "
            f"Colonnes trouvées : {df.columns.tolist()}"
        )

    if celex_col is not None:
        parsed_rows = []
        for idx, value in df[celex_col].items():
            try:
                celex, year, code, number = parse_celex_id(value)
            except ValueError as exc:
                raise ValueError(f"Ligne Excel {idx + 2}: {exc}") from exc
            parsed_rows.append(
                {
                    "CELEX": celex,
                    "Year": year,
                    "Type": CELEX_CODE_TO_TYPE.get(code, code),
                    "Number": number,
                }
            )
        parsed = pd.DataFrame(parsed_rows, index=df.index)
        for col in ("CELEX", "Year", "Type", "Number"):
            df[col] = parsed[col]
    else:
        rename = {
            type_col: "Type",
            year_col: "Year",
            number_col: "Number",
        }
        df = df.rename(columns=rename)
        df["Type"] = df["Type"].map(_normalize_type)
        df["Year"] = pd.to_numeric(df["Year"], errors="raise").astype(int)
        df["Number"] = pd.to_numeric(df["Number"], errors="raise").astype(int)
        df["CELEX"] = df.apply(construct_celex_id, axis=1)

    url_col = _find_column(df, URL_COLUMN_CANDIDATES)
    if url_col is not None and url_col != "URL_RTS":
        df = df.rename(columns={url_col: "URL_RTS"})
    elif url_col is None:
        df["URL_RTS"] = pd.NA

    def resolve_url(row: pd.Series) -> str:
        value = row.get("URL_RTS")
        if pd.isna(value):
            return ""
        url = str(value).strip()
        if not url.lower().startswith("https://"):
            return ""
        return url

    df["URL_RTS"] = df.apply(resolve_url, axis=1)
    df["filename"] = df["CELEX"].astype(str) + ".pdf"

    # Colonnes clés en premier, sans perdre les colonnes métier originales.
    first = ["CELEX", "Type", "Year", "Number", "URL_RTS", "filename"]
    remaining = [c for c in df.columns if c not in first]
    return df[first + remaining]


def download_rts_pdf(
    url: Optional[str],
    name: str,
    path_to_save: str | Path,
    proxies: Optional[dict] = None,
    timeout=None,
    session: Optional[requests.Session] = None,
) -> str:
    """Télécharge un PDF et vérifie qu'il commence bien par %PDF-."""
    if url is None or pd.isna(url) or not str(url).strip():
        return "NA"

    output_dir = Path(path_to_save)
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = name if str(name).lower().endswith(".pdf") else f"{name}.pdf"
    filepath = output_dir / filename
    tmp_path = filepath.with_suffix(filepath.suffix + ".part")

    own_session = session is None
    session = session or build_session(proxies)

    try:
        response = session.get(
            str(url),
            stream=True,
            timeout=timeout or config.DOWNLOAD_TIMEOUT,
            headers={
                "Accept": "application/pdf,application/octet-stream,*/*;q=0.8",
            },
        )
        response.raise_for_status()

        with tmp_path.open("wb") as fh:
            for chunk in response.iter_content(chunk_size=64 * 1024):
                if chunk:
                    fh.write(chunk)

        if tmp_path.stat().st_size == 0:
            tmp_path.unlink(missing_ok=True)
            print(f"[rts_download] Fichier vide : {url}")
            return "Not Found"

        with tmp_path.open("rb") as fh:
            magic = fh.read(5)

        if magic != b"%PDF-":
            tmp_path.unlink(missing_ok=True)
            content_type = response.headers.get("Content-Type", "")
            print(
                "[rts_download] Réponse non PDF refusée : "
                f"{url} | Content-Type={content_type!r}"
            )
            return "Not Found"

        tmp_path.replace(filepath)
        return filename

    except requests.RequestException as exc:
        tmp_path.unlink(missing_ok=True)
        print(f"[rts_download] Échec HTTP pour {url} : {exc}")
        return "Not Found"
    except OSError as exc:
        tmp_path.unlink(missing_ok=True)
        print(f"[rts_download] Échec fichier pour {filepath} : {exc}")
        return "Not Found"
    finally:
        if own_session:
            session.close()


def _extract_pdf_links(pdf_reader: PyPDF2.PdfReader) -> set[str]:
    links: set[str] = set()

    for page in pdf_reader.pages:
        page_object = page.get_object()
        annotations = page_object.get("/Annots")
        if not annotations:
            continue

        for annotation in annotations:
            annotation_obj = annotation.get_object()
            action = annotation_obj.get("/A")
            if action and action.get("/URI"):
                links.add(str(action["/URI"]))

    return links


def _extract_all_links_from_pdf(
    filename: str,
    path_to_load: str | Path,
) -> set[str]:
    filepath = Path(path_to_load) / filename
    with filepath.open("rb") as pdf_file:
        return _extract_pdf_links(PyPDF2.PdfReader(pdf_file))


def _extract_celex_from_url(url: str) -> Optional[str]:
    match = re.search(r"CELEX[:=%2F]*([0-9A-Z]+)", url, re.IGNORECASE)
    if not match:
        # Cas générique CELEX:32013R0575 encodé ou non.
        match = re.search(r"(3\d{4}[A-Z]\d+)", url, re.IGNORECASE)
    return match.group(1).upper() if match else None


def _transform_eurlex_txt_to_pdf_url(url: str) -> str:
    if not isinstance(url, str):
        return url

    if "eur-lex.europa.eu" not in url.lower():
        return url

    celex = _extract_celex_from_url(url)
    if not celex:
        return url

    return build_eurlex_pdf_url(celex)


def _is_probable_pdf_link(url: str) -> bool:
    if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
        return False

    lower = url.lower()
    return (
        ".pdf" in lower
        or "/txt/pdf" in lower
        or "format=pdf" in lower
        or ("eur-lex.europa.eu" in lower and _extract_celex_from_url(url) is not None)
    )


def _build_related_filename(
    parent_filename: str,
    url: str,
    depth: int,
    index: int,
) -> str:
    parent_stem = Path(parent_filename).stem
    celex = _extract_celex_from_url(url)
    if celex:
        return f"{celex}.pdf"

    short_hash = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    return f"{parent_stem}_rel_d{depth}_{index}_{short_hash}.pdf"


def _build_manifest_node(
    filename: str,
    source_url: Optional[str],
    depth: int,
) -> dict:
    return {
        "filename": filename,
        "source_url": source_url,
        "depth": depth,
        "children": [],
    }


def download_related_rts_recursive(
    seed_filename: str,
    path_to_save: str | Path,
    proxies: Optional[dict] = None,
    max_depth: int = 4,
    visited_urls: Optional[set[str]] = None,
    manifest_nodes: Optional[Dict[str, dict]] = None,
    session: Optional[requests.Session] = None,
) -> Dict[str, int]:
    """Télécharge récursivement les PDF liés jusqu'à max_depth."""
    if max_depth <= 1:
        return {"attempted": 0, "downloaded": 0, "visited_files": 1}

    visited_urls = visited_urls if visited_urls is not None else set()
    visited_files = {seed_filename}
    queue = deque([(seed_filename, 1)])
    stats = {"attempted": 0, "downloaded": 0, "visited_files": 1}

    own_session = session is None
    session = session or build_session(proxies)

    try:
        while queue:
            current_filename, current_depth = queue.popleft()

            if current_depth >= max_depth:
                continue

            try:
                raw_links = _extract_all_links_from_pdf(
                    current_filename,
                    path_to_save,
                )
            except Exception as exc:
                print(
                    "[rts_download] Échec lecture des liens dans "
                    f"{current_filename} : {exc}"
                )
                continue

            candidates = sorted(
                link for link in raw_links if _is_probable_pdf_link(link)
            )

            for idx, link in enumerate(candidates, start=1):
                download_link = _transform_eurlex_txt_to_pdf_url(link)

                if download_link in visited_urls:
                    continue

                visited_urls.add(download_link)
                stats["attempted"] += 1

                related_name = _build_related_filename(
                    current_filename,
                    download_link,
                    current_depth + 1,
                    idx,
                )

                result = download_rts_pdf(
                    download_link,
                    related_name,
                    path_to_save,
                    proxies=proxies,
                    session=session,
                )

                if result in {"Not Found", "NA"}:
                    continue

                stats["downloaded"] += 1

                if manifest_nodes is not None:
                    child_node = _build_manifest_node(
                        result,
                        download_link,
                        current_depth + 1,
                    )
                    parent_node = manifest_nodes.get(current_filename)

                    if parent_node is not None:
                        parent_node["children"].append(child_node)

                    manifest_nodes[result] = child_node

                if result not in visited_files:
                    visited_files.add(result)
                    queue.append((result, current_depth + 1))

        stats["visited_files"] = len(visited_files)
        return stats

    finally:
        if own_session:
            session.close()


def _parse_celex_links(links: set[str]) -> dict:
    parsed = {}

    for link in links:
        celex = _extract_celex_from_url(link)
        if not celex:
            continue

        try:
            _, year, code, number = parse_celex_id(celex)
        except ValueError:
            continue

        parsed[link] = [
            CELEX_CODE_TO_TYPE.get(code, code),
            year,
            number,
            celex,
        ]

    return parsed


def _create_empty_result(filename: str) -> pd.DataFrame:
    return pd.DataFrame(
        [[filename, pd.NA, pd.NA, pd.NA, pd.NA, pd.NA]],
        columns=[
            "filename",
            "Related_to_URL",
            "Related_to_Type",
            "Related_to_Year",
            "Related_to_Number",
            "Related_to_CELEX",
        ],
    )


def extract_links(filename: str, path_to_load: str | Path) -> pd.DataFrame:
    try:
        links = _extract_all_links_from_pdf(filename, path_to_load)
        parsed = _parse_celex_links(links)

        if not parsed:
            return _create_empty_result(filename)

        df = (
            pd.DataFrame.from_dict(
                parsed,
                orient="index",
                columns=[
                    "Related_to_Type",
                    "Related_to_Year",
                    "Related_to_Number",
                    "Related_to_CELEX",
                ],
            )
            .reset_index()
            .rename(columns={"index": "Related_to_URL"})
        )
        df.insert(0, "filename", filename)
        return df

    except Exception as exc:
        print(f"[rts_download] Échec extraction des liens pour {filename} : {exc}")
        return _create_empty_result(filename)


def process_rts_documents(
    df: pd.DataFrame,
    proxies: Optional[dict] = None,
    data_path: str | Path = config.DATA_PATH,
    source_excel_path: Optional[str | Path] = None,
    recursive_depth: Optional[int] = None,
) -> pd.DataFrame:
    data_path = Path(data_path)
    pdf_dir = data_path / config.RTS_PDF_FOLDER
    pdf_dir.mkdir(parents=True, exist_ok=True)

    depth = (
        config.RTS_DOWNLOAD_DEPTH
        if recursive_depth is None
        else int(recursive_depth)
    )

    extracted_links = []
    shared_related_urls: set[str] = set()

    manifest_root = {
        "source_excel": str(source_excel_path or config.REF_FILE_PATH),
        "data_path": str(data_path),
        "recursive_depth": depth,
        "documents": [],
    }
    manifest_nodes: Dict[str, dict] = {}

    session = build_session(proxies)
    try:
        for _, row in df.iterrows():
            filename = str(row["filename"])
            url = str(row["URL_RTS"])

            seed_node = _build_manifest_node(filename, url, 1)
            manifest_root["documents"].append(seed_node)
            manifest_nodes[filename] = seed_node

            result = download_rts_pdf(
                url,
                filename,
                pdf_dir,
                proxies=proxies,
                session=session,
            )

            if result in {"Not Found", "NA"}:
                seed_node["download_status"] = (
                    "missing_url" if result == "NA" else "failed"
                )
                continue

            seed_node["download_status"] = "downloaded"
            extracted_links.append(extract_links(result, pdf_dir))

            related_stats = download_related_rts_recursive(
                seed_filename=result,
                path_to_save=pdf_dir,
                proxies=proxies,
                max_depth=depth,
                visited_urls=shared_related_urls,
                manifest_nodes=manifest_nodes,
                session=session,
            )
            seed_node["recursive_stats"] = related_stats

    finally:
        session.close()

    if extracted_links:
        all_links = pd.concat(extracted_links, ignore_index=True)
        df_final = pd.merge(df, all_links, on="filename", how="left")
    else:
        df_final = df.copy()

    data_path.mkdir(parents=True, exist_ok=True)
    output_excel = data_path / Path(config.RTS_LINKS_FILE).name
    df_final.to_excel(output_excel, sheet_name="RTS_links", index=False)

    manifest_path = data_path / Path(config.DOWNLOAD_MANIFEST_FILE).name
    with manifest_path.open("w", encoding="utf-8") as fh:
        json.dump(manifest_root, fh, indent=2, ensure_ascii=False)

    print(f"[rts_download] Excel résultat : {output_excel}")
    print(f"[rts_download] Manifest : {manifest_path}")
    return df_final


def run(
    proxies: Optional[dict] = None,
    ref_file_path: str | Path = config.REF_FILE_PATH,
) -> pd.DataFrame:
    config.ensure_directories()
    df = load_reference_excel(ref_file_path)
    return process_rts_documents(
        df,
        proxies=proxies,
        data_path=config.DATA_PATH,
        source_excel_path=ref_file_path,
    )
