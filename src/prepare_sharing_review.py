"""
prepare_sharing_review.py
-------------------------
Step 5 helper: manual check of code/data sharing candidates.

1. Prepare (default): list every paper that is a sharing candidate according
   to sharing_rules.py (repository link, explicit code statement, or a data
   repository name) in a "Sharing review" sheet of the workbook, with the
   paper's title, DOI link, the link/keywords found and, if --year-folder is
   given, the sentence from the PDF that triggered it. Decisions already typed
   in an existing "Sharing review" sheet are kept.

       python src/prepare_sharing_review.py --xlsx workbooks/2025/AD-ReproducibleResearch_2025.xlsx \
           --year-folder /path/to/pdfs/2025

2. Review: in the "Sharing review" sheet, set "Shared code?" and "Shared data?"
   to Yes or No for each paper (open the DOI link to check).

3. Apply: copy the Yes/No decisions into the month sheets, which Steps 7-8 read.

       python src/prepare_sharing_review.py --xlsx workbooks/2025/AD-ReproducibleResearch_2025.xlsx --apply
"""

import argparse
import logging
import re
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from sharing_rules import CODE_EVIDENCE_KEYWORDS, DATA_EVIDENCE_KEYWORDS, is_code_candidate, is_data_candidate

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger(__name__)

SHEET = "Sharing review"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
COLUMNS = ["Month", "Row", "Title", "DOI", "Repository link", "Keywords matched", "Evidence (from PDF)",
           "Code candidate", "Data candidate", "Shared code?", "Shared data?", "Notes"]
WIDTHS = [11, 6, 50, 28, 40, 30, 70, 9, 9, 12, 12, 30]
EVIDENCE_TERMS = sorted(CODE_EVIDENCE_KEYWORDS | DATA_EVIDENCE_KEYWORDS, key=len, reverse=True)


def pdf_text(pdf: Path) -> str:
    import PyPDF2
    try:
        with open(pdf, "rb") as f:
            return "\n".join((p.extract_text() or "") for p in PyPDF2.PdfReader(f).pages)
    except Exception as exc:  # unreadable PDF: no evidence sentence
        log.warning(f"  could not read {pdf.name}: {exc}")
        return ""


def evidence(text: str, repo_link: str) -> str:
    """Short passage around the repository link or the first evidence keyword."""
    flat = re.sub(r"\s+", " ", text)
    patterns = []
    if repo_link and repo_link.lower() not in {"none", "nan"}:
        patterns.append(re.compile(re.escape(repo_link), re.I))
    patterns += [re.compile(rf"(?<![A-Za-z0-9]){re.escape(t)}(?![A-Za-z0-9])", re.I) for t in EVIDENCE_TERMS]
    for pat in patterns:
        m = pat.search(flat)
        if m:
            return "…" + flat[max(0, m.start() - 200): m.end() + 200].strip() + "…"
    return ""


def month_rows(wb) -> dict:
    """(month, row) -> {title, doi} from the month sheets."""
    out = {}
    for month in MONTHS:
        if month not in wb.sheetnames:
            continue
        ws = wb[month]
        header = [c.value for c in ws[1]]
        for r, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            d = dict(zip(header, values))
            out[(month, r)] = {"title": d.get("Title") or "", "doi": d.get("DOI") or ""}
    return out


def existing_decisions(wb) -> dict:
    if SHEET not in wb.sheetnames:
        return {}
    ws = wb[SHEET]
    header = [c.value for c in ws[1]]
    out = {}
    for values in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(header, values))
        if d.get("Month") and d.get("Row"):
            out[(str(d["Month"]), int(d["Row"]))] = (d.get("Shared code?"), d.get("Shared data?"), d.get("Notes"))
    return out


def prepare(args) -> None:
    keyword_log = args.keyword_log_csv or args.xlsx.parent / "keyword_scan_log.csv"
    kl = pd.read_csv(keyword_log).fillna("")
    kl = kl[pd.to_numeric(kl["matched_row"], errors="coerce").notna()].copy()
    kl["matched_row"] = kl["matched_row"].astype(int)
    kl["code"] = [is_code_candidate(k, l) for k, l in zip(kl["keywords_found"], kl["repo_link"])]
    kl["data"] = [is_data_candidate(k, l) for k, l in zip(kl["keywords_found"], kl["repo_link"])]
    cand = kl[kl["code"] | kl["data"]].sort_values(["month", "matched_row"],
                                                    key=lambda s: s.map(MONTHS.index) if s.name == "month" else s)

    wb = openpyxl.load_workbook(args.xlsx)
    meta = month_rows(wb)
    kept = existing_decisions(wb)
    if SHEET in wb.sheetnames:
        del wb[SHEET]
    ws = wb.create_sheet(SHEET)
    ws.append(COLUMNS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="6B21A8")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, w in enumerate(WIDTHS, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

    log.info(f"Candidates: {len(cand)} (code {int(cand['code'].sum())}, data {int(cand['data'].sum())})")
    for n, row in enumerate(cand.itertuples(), start=1):
        key = (row.month, row.matched_row)
        info = meta.get(key, {"title": "", "doi": ""})
        ev = ""
        if args.year_folder:
            pdf = args.year_folder / row.month / row.pdf
            if pdf.exists():
                ev = evidence(pdf_text(pdf), str(row.repo_link))
        code_dec, data_dec, notes = kept.get(key, (None, None, None))
        link = "" if str(row.repo_link).lower() in {"none", "nan"} else row.repo_link
        ws.append([row.month, row.matched_row, info["title"], info["doi"], link, row.keywords_found, ev,
                   "Yes" if row.code else "", "Yes" if row.data else "", code_dec, data_dec, notes])
        r = ws.max_row
        if info["doi"]:
            ws.cell(r, 4).hyperlink = f"https://doi.org/{info['doi']}"
            ws.cell(r, 4).style = "Hyperlink"
        if link.startswith("http"):
            ws.cell(r, 5).hyperlink = link
        for c in ws[r]:
            c.alignment = Alignment(wrap_text=True, vertical="top")
        if n % 25 == 0:
            log.info(f"  {n} candidates done")

    dv = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
    dv.add(f"J2:K{max(2, ws.max_row)}")
    ws.add_data_validation(dv)
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:L{ws.max_row}"
    wb.save(args.xlsx)
    log.info(f"Wrote sheet '{SHEET}' with {len(cand)} papers to {args.xlsx}"
             f" ({sum(1 for v in kept.values() if v[0] or v[1])} earlier decisions kept)")


def apply(args) -> None:
    wb = openpyxl.load_workbook(args.xlsx)
    if SHEET not in wb.sheetnames:
        raise SystemExit(f"No '{SHEET}' sheet in {args.xlsx}: run without --apply first.")
    done = pending = 0
    for (month, row), (code_dec, data_dec, _) in existing_decisions(wb).items():
        ws = wb[month]
        header = {c.value: c.column for c in ws[1]}
        wrote = False
        for col, dec in (("Shared code?", code_dec), ("Shared data?", data_dec)):
            dec = (str(dec).strip().capitalize() if dec else "")
            if dec in {"Yes", "No"} and col in header:
                ws.cell(row, header[col], dec)
                wrote = True
        done += wrote
        pending += not wrote
    wb.save(args.xlsx)
    log.info(f"Applied decisions for {done} papers; {pending} candidates still without a decision.")


def main() -> None:
    p = argparse.ArgumentParser(description="Prepare or apply the manual sharing review (Step 5).")
    p.add_argument("--xlsx", type=Path, required=True, help="Curated workbook")
    p.add_argument("--keyword-log-csv", type=Path, default=None, help="Step 3 log (default: next to the workbook)")
    p.add_argument("--year-folder", type=Path, default=None, help="PDF folder with month subfolders, to show evidence sentences")
    p.add_argument("--apply", action="store_true", help="Copy Yes/No decisions from the review sheet into the month sheets")
    args = p.parse_args()
    apply(args) if args.apply else prepare(args)


if __name__ == "__main__":
    main()
