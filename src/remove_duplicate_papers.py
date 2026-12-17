"""
remove_duplicate_papers.py
--------------------------
Step 2b: remove papers that were downloaded twice ("title.pdf" and "title-2.pdf").

Rows of a month sheet with the same DOI are the same paper. The file without a "-2" suffix is
kept. For each extra copy:
- cells that are empty in the kept row are filled from the removed row, which is then deleted;
- its entry is removed from the scan logs next to the workbook, and the row numbers in the logs
  (columns "row" / "matched_row") are updated;
- its PDF is moved, not deleted, to <year folder>/duplicates_backup/.

Run it right after Step 2, or at any time before the manual review (Step 5). If the workbook
already has a "Sharing review" sheet, rerun prepare_sharing_review.py afterwards: that sheet
refers to row numbers. The script stops if decisions were already typed there.

    python src/remove_duplicate_papers.py --year-folder PDFS/2025 --xlsx workbooks/2025/AD-ReproducibleResearch_2025.xlsx
"""

import argparse
import logging
import re
import shutil
from pathlib import Path

import openpyxl
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
REVIEW_SHEET = "Sharing review"


def find_duplicates(ws) -> list[tuple[int, int]]:
    """(kept row, removed row) for every extra copy, from bottom to top."""
    header = {c.value: c.column for c in ws[1]}
    by_doi: dict[str, list[int]] = {}
    for r in range(2, ws.max_row + 1):
        doi = str(ws.cell(r, header["DOI"]).value or "").strip().lower()
        if doi:
            by_doi.setdefault(doi, []).append(r)

    def is_copy(r: int) -> bool:
        return bool(re.search(r"-\d+\.pdf$", str(ws.cell(r, header["Filename"]).value or ""), re.I))

    pairs = []
    for rows in by_doi.values():
        kept = min(rows, key=lambda r: (is_copy(r), r))
        pairs += [(kept, r) for r in rows if r != kept]
    return sorted(pairs, key=lambda p: -p[1])


def main() -> None:
    parser = argparse.ArgumentParser(description="Remove papers that appear twice (same DOI) from the workbook and logs.")
    parser.add_argument("--year-folder", type=Path, required=True, help="Folder containing month subfolders with PDFs")
    parser.add_argument("--xlsx", type=Path, required=True, help="Path to the Excel workbook")
    args = parser.parse_args()

    wb = openpyxl.load_workbook(args.xlsx)
    if REVIEW_SHEET in wb.sheetnames:
        rev = wb[REVIEW_SHEET]
        col = {c.value: c.column for c in rev[1]}
        if any(rev.cell(r, col[c]).value for r in range(2, rev.max_row + 1) for c in ("Shared code?", "Shared data?")):
            raise SystemExit(f"'{REVIEW_SHEET}' already contains decisions; run prepare_sharing_review.py --apply first.")
    logs = {p: pd.read_csv(p) for p in sorted(args.xlsx.parent.glob("*_log.csv"))}
    removed = 0

    for month in (m for m in MONTHS if m in wb.sheetnames):
        ws = wb[month]
        header = {c.value: c.column for c in ws[1]}
        for kept, extra in find_duplicates(ws):
            name = str(ws.cell(extra, header["Filename"]).value)
            log.info(f"  {month}: keeping row {kept}, removing row {extra} ({ws.cell(extra, header['DOI']).value}, {name})")
            for c in range(1, ws.max_column + 1):
                if ws.cell(kept, c).value in (None, ""):
                    ws.cell(kept, c).value = ws.cell(extra, c).value
            ws.delete_rows(extra)

            for path, df in logs.items():
                row_col = "matched_row" if "matched_row" in df.columns else "row" if "row" in df.columns else None
                in_month = df["month"].eq(month)
                drop = in_month & (df["pdf"].eq(name) if "pdf" in df.columns else df[row_col].eq(extra))
                df = df[~drop].copy()
                if row_col:
                    n = pd.to_numeric(df[row_col], errors="coerce")
                    new = n.where(n != extra, kept)               # scans could match both copies to one row
                    new = new.where(~(new > extra), new - 1)      # rows below the removed one move up
                    change = df["month"].eq(month) & n.notna()
                    df[row_col] = df[row_col].astype(object)
                    df.loc[change, row_col] = new[change].astype(int)
                logs[path] = df

            pdf = args.year_folder / month / name
            if pdf.exists():
                target = args.year_folder / "duplicates_backup" / month
                target.mkdir(parents=True, exist_ok=True)
                shutil.move(str(pdf), str(target / name))
            removed += 1

    if removed:
        wb.save(args.xlsx)
        for path, df in logs.items():
            df.to_csv(path, index=False)
    log.info(f"Removed {removed} duplicate paper(s); {sum(wb[m].max_row - 1 for m in MONTHS if m in wb.sheetnames)} papers left.")


if __name__ == "__main__":
    main()
