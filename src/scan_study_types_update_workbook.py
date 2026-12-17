"""
scan_study_types_update_workbook.py
-----------------------------------
Step 4c: which types of data do the papers investigate?

Classifies each paper for five types of data, MRI, PET, fluid biomarkers, genetics and the
exposome, with the word lists and thresholds of count_study_types.py and exposome_keywords.py (the exposome is
organised by the four domains of Vermeulen et al. 2020, Science, doi:10.1126/science.aay3164).

Level per study type:
- focus           enough mentions in the whole paper AND in the title/abstract
- used/discussed  10+ mentions, but not a focus
- brief mention   1-9 mentions
- none            no mention
The reference list is excluded. A paper can focus on several types.

Outputs:
- Workbook columns "Data types (focus)", one per type (e.g. "MRI") and "Data type topics"
- workbooks/{year}/study_type_scan_log.csv (levels, mentions and topics per PDF)

"Data type topics" lists, for the focus types, the subtypes that are a main topic of the paper
(3+ mentions, at least 2 of them in the title/abstract), e.g. "MRI: Diffusion MRI" or
"Lifestyle: Diet".
"""

import argparse
import csv
import logging
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import openpyxl

from count_study_types import LIFESTYLE, MAIN, SPECIFIC, classify, compile_words
from exposome_keywords import TERMS, _pdf

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
DOMAIN = {item: domain for domain, item, _, _ in TERMS}   # exposome item -> domain of the figure
COLUMNS = ["Data types (focus)", *MAIN, "Data type topics"]
LOG_FIELDS = ["month", "matched_row", "pdf", "focus_types", *MAIN, *(f"{k} mentions" for k in MAIN),
              SPECIFIC, LIFESTYLE, "topics", "words"]


def _key(name: str) -> str:
    return unicodedata.normalize("NFC", name or "").lower().strip()


def scan_pdf(path: Path) -> dict:
    """Levels, mentions and topics of one PDF (runs in a worker process)."""
    logging.getLogger("pdfminer").setLevel(logging.ERROR)
    try:
        text = _pdf(path)
    except Exception:
        text = ""
    row = classify(text, compile_words())
    topics = [f"{DOMAIN[i] if k in (SPECIFIC, LIFESTYLE) else k}: {i}" for k, i in row["main_topics"]]
    return {**row, "topics": "; ".join(topics)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Classify A&D papers by type of data investigated.")
    parser.add_argument("--year-folder", type=Path, required=True, help="Folder containing month subfolders with PDFs")
    parser.add_argument("--xlsx", type=Path, required=True, help="Path to the Excel workbook")
    parser.add_argument("--workers", type=int, default=None, help="Parallel processes (default: one per core)")
    args = parser.parse_args()

    log.info("=== Step 4c: Types of data investigated ===")
    wb = openpyxl.load_workbook(args.xlsx)
    log_rows: list[dict] = []
    with ProcessPoolExecutor(args.workers) as pool:
        for month in MONTHS:
            folder = args.year_folder / month
            if month not in wb.sheetnames or not folder.exists():
                log.info(f"  Skipping {month} (sheet or folder not found)")
                continue
            ws = wb[month]
            header = {c.value: c.column for c in ws[1]}
            for name in COLUMNS:
                if name not in header:
                    header[name] = ws.max_column + 1
                    ws.cell(row=1, column=header[name], value=name)
            rows = {_key(str(ws.cell(r, header["Filename"]).value or "")): r for r in range(2, ws.max_row + 1)}
            pdfs = sorted(folder.glob("*.pdf"))
            log.info(f"  Scanning {len(pdfs)} PDFs in {month}…")
            for pdf, res in zip(pdfs, pool.map(scan_pdf, pdfs)):
                r = rows.get(_key(pdf.name))
                log_rows.append({**{k: res.get(k, "") for k in LOG_FIELDS}, "month": month, "pdf": pdf.name,
                                 "matched_row": r or "unmatched"})
                if r is None:
                    log.warning(f"    Could not match PDF to workbook row: {pdf.name}")
                    continue
                for name, value in zip(COLUMNS, [res["focus_types"], *(res.get(k, "") for k in MAIN), res["topics"]]):
                    ws.cell(row=r, column=header[name], value=value)
    wb.save(args.xlsx)

    log_path = args.xlsx.parent / "study_type_scan_log.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(log_rows)

    for k in MAIN:
        log.info(f"  {k}: {dict(Counter(r[k] or 'unreadable' for r in log_rows))}")
    log.info(f"  Focus: {dict(Counter(r['focus_types'] for r in log_rows).most_common())}")
    log.info(f"  Papers: {len(log_rows)} | log saved: {log_path}")
    log.info("=== Step 4c complete ===")


if __name__ == "__main__":
    main()
