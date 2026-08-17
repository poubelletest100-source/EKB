"""Orchestrateur EKB RPC adapté au poste local."""
from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

import pandas as pd

import config
from modules import chunking, confluencer, eli_scraper, rts_download, xml_parser


def _elapsed(start: float) -> str:
    seconds = int(time.time() - start)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def _load_step1_result() -> pd.DataFrame:
    if config.RTS_LINKS_FILE.is_file():
        return pd.read_excel(config.RTS_LINKS_FILE, engine="openpyxl")
    return rts_download.load_reference_excel(config.REF_FILE_PATH)


def run_pipeline(
    from_step: int = 1,
    max_documents: int | None = None,
    with_confluence: bool = False,
) -> bool:
    problems = config.validate_config(require_excel=from_step <= 2)
    if problems:
        for problem in problems:
            print(f"[CONFIG] {problem}")
        return False

    config.ensure_directories()
    total_start = time.time()

    try:
        if from_step <= 1:
            print("\n=== ETAPE 1 : Excel -> PDF + liens ===")
            df_links = rts_download.run()
        else:
            df_links = _load_step1_result()

        if from_step <= 2:
            print("\n=== ETAPE 2 : ELI -> XML/PDF/HTML ===")
            eli_scraper.run(
                df_links,
                proxies=config.PROXIES,
                limit=max_documents,
            )

        if from_step <= 3:
            print("\n=== ETAPE 3 : XML -> JSON/TXT ===")
            xml_parser.run()

        if from_step <= 4:
            print("\n=== ETAPE 4 : chunking + références ===")
            chunking.run()

        if with_confluence:
            print("\n=== ETAPE 5 : Confluence ===")
            confluencer.run()

        if from_step <= 2:
            eli_scraper.finalize_campaign(
                df_links,
                limit=max_documents,
            )

    except Exception:
        traceback.print_exc()
        return False

    print(f"\nPipeline terminée en {_elapsed(total_start)}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-step", type=int, choices=range(1, 6), default=1)
    parser.add_argument(
        "--max-documents",
        type=int,
        default=None,
        help="Limite utile pendant les tests ELI.",
    )
    parser.add_argument("--with-confluence", action="store_true")
    args = parser.parse_args()

    return 0 if run_pipeline(
        from_step=args.from_step,
        max_documents=args.max_documents,
        with_confluence=args.with_confluence,
    ) else 1


if __name__ == "__main__":
    raise SystemExit(main())
