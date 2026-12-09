"""
scan_dataset_mentions_update_workbook.py
---------------------------------------
Step 4b: scan PDFs for dataset mentions using the dataset catalogue.

Each dataset of the AD dataset catalogue
(`ad-dataset-catalogue/data/neuroimaging_genetics.json`) is searched by its
`name` plus the extra search terms in `config/dataset_search_terms.json`
(full names, and a way to switch off ambiguous names such as MAPT, the tau
gene, or SAS, the statistics software).

Matching rules:
- Acronyms (terms without lowercase letters, e.g. ADNI) are case-sensitive, so
  "DIAN" does not match "Cana-dian" and "HUNT" does not match the surname Hunt.
- Other terms ignore case and accents; words split by end-of-line hyphenation
  ("clas- sification") are joined first.
- By default only the text before the last "REFERENCES" heading is searched,
  so a dataset that is only cited in the reference list does not count.
  Use --include-references to search the whole PDF.

Outputs:
- Updates the workbook with two columns:
  - "Dataset(s) mentioned?" (Yes/No)
  - "Dataset names matched" (semicolon-separated catalogue names)
- Writes a CSV log: workbooks/{year}/dataset_scan_log.csv

Notes:
- PDFs are not distributed in-repo (copyright).
- This is a keyword search heuristic; manual verification is recommended.
"""

import argparse
import csv
import json
import logging
import re
import unicodedata
from pathlib import Path

import openpyxl
import PyPDF2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_dataset_json_path() -> Path:
    # Repo layout: files/ad-reproducibility-audit (this repo) next to files/ad-dataset-catalogue
    return _repo_root().parent / "ad-dataset-catalogue" / "data" / "neuroimaging_genetics.json"


def normalize_text(value: str) -> str:
    """Lowercase, strip accents, and replace non-alphanumerics with spaces."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def extract_text_pypdf2(pdf_path: Path) -> str:
    """Extract text from all pages using PyPDF2."""
    pages: list[str] = []
    try:
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                try:
                    pages.append(page.extract_text() or "")
                except Exception:
                    pages.append("")
    except Exception as exc:
        log.warning(f"  PyPDF2 failed on {pdf_path.name}: {exc}")
    return "\n".join(pages)


def default_search_terms_path() -> Path:
    return _repo_root() / "config" / "dataset_search_terms.json"


def load_catalogue(dataset_json: Path) -> list[dict]:
    """Load catalogue entries (id + name) from the JSON catalogue."""
    with open(dataset_json, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):  # fallback if the file structure changes
        data = next((v for v in data.values() if isinstance(v, list)), [])
    entries, seen = [], set()
    for item in data:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if name and name not in seen:
            seen.add(name)
            entries.append({"id": str(item.get("id") or "").strip(), "name": name})
    return entries


def load_search_terms(path: Path | None) -> dict:
    if not path or not Path(path).exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    return {k: v for k, v in cfg.items() if not k.startswith("_")}


def dehyphenate(text: str) -> str:
    """Join words split by end-of-line hyphenation ('clas- sification' -> 'classification')."""
    return re.sub(r"([a-z])-\s+([a-z])", r"\1\2", text)


def body_text(text: str) -> tuple[str, bool]:
    """Text before the last 'REFERENCES' heading, and whether one was found."""
    cuts = [m.start() for m in re.finditer(r"\bREFERENCES\b", text)]
    return (text[: cuts[-1]], True) if cuts else (text, False)


def _term_pattern(term) -> tuple[str, re.Pattern] | None:
    """Return ('cs'|'ci', pattern) for one search term."""
    if isinstance(term, dict):
        text = str(term.get("text") or "")
        case_sensitive = bool(term.get("case_sensitive"))
    else:
        text = str(term)
        case_sensitive = not any(c.islower() for c in text)
    if case_sensitive:
        tokens = re.findall(r"[A-Za-z0-9]+", text)
        if not tokens or len("".join(tokens)) <= 2:
            return None
        body = r"[\s\-/]*".join(re.escape(t) for t in tokens)
        return "cs", re.compile(rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9])")
    norm = normalize_text(text)
    if len(norm) <= 2:
        return None
    return "ci", re.compile(r"\s+".join(rf"\b{re.escape(t)}\b" for t in norm.split()))


def build_dataset_patterns(entries: list[dict], search_terms: dict) -> list[tuple[str, list[tuple[str, re.Pattern]]]]:
    """For each catalogue dataset: (display name, [(mode, pattern), ...])."""
    out = []
    for e in entries:
        spec = search_terms.get(e["id"], {})
        terms = ([e["name"]] if spec.get("use_name", True) else []) + list(spec.get("terms", []))
        pats = [p for p in (_term_pattern(t) for t in terms) if p]
        if pats:
            out.append((e["name"], pats))
    return out


def match_pdf_to_row(pdf_name: str, ws_rows: list[dict]) -> int | None:
    """Match a PDF filename to a workbook row. Returns 0-based index in ws_rows or None."""
    stem = Path(pdf_name).stem.lower().replace("-", "").replace("_", "").replace(" ", "")
    for i, row in enumerate(ws_rows):
        row_doi = str(row.get("DOI", "")).replace("/", "").replace(".", "").lower()
        if row_doi and row_doi in stem:
            return i
        row_fn = (
            str(row.get("Filename", ""))
            .lower()
            .replace("-", "")
            .replace("_", "")
            .replace(" ", "")
        )
        if row_fn and (stem in row_fn or row_fn in stem):
            return i
    return None


def scan_datasets(raw_text: str, patterns) -> list[str]:
    """Names of the datasets whose terms occur in the text."""
    norm_text = normalize_text(dehyphenate(raw_text))
    matched: list[str] = []
    for name, pats in patterns:
        if any(p.search(raw_text if mode == "cs" else norm_text) for mode, p in pats):
            matched.append(name)
    return matched


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scan A&D PDFs for dataset mentions (based on dataset catalogue names) and update workbook."
    )
    parser.add_argument(
        "--year-folder",
        type=Path,
        required=True,
        help="Folder containing month subfolders with PDFs (e.g., data/raw/pdfs/2025)",
    )
    parser.add_argument(
        "--xlsx",
        type=Path,
        required=True,
        help="Path to the Excel workbook (e.g., workbooks/2025/AD-ReproducibleResearch_2025.xlsx)",
    )
    parser.add_argument(
        "--dataset-json",
        type=Path,
        default=None,
        help="Path to neuroimaging_genetics.json (default: sibling repo ad-dataset-catalogue/data/neuroimaging_genetics.json)",
    )
    parser.add_argument(
        "--search-terms",
        type=Path,
        default=None,
        help="Extra search terms per dataset id (default: config/dataset_search_terms.json)",
    )
    parser.add_argument(
        "--include-references",
        action="store_true",
        help="Also search the reference list (default: only text before the last REFERENCES heading)",
    )
    parser.add_argument(
        "--months",
        nargs="*",
        default=None,
        help="Optional subset of months to scan (e.g., January February). Default: all months.",
    )
    parser.add_argument(
        "--max-pdfs",
        type=int,
        default=None,
        help="Optional cap for number of PDFs per month (useful for quick tests).",
    )
    args = parser.parse_args()

    dataset_json = args.dataset_json or default_dataset_json_path()
    if not dataset_json.exists():
        raise FileNotFoundError(
            f"Dataset JSON not found: {dataset_json}. Provide --dataset-json explicitly."
        )

    entries = load_catalogue(dataset_json)
    terms_path = args.search_terms or default_search_terms_path()
    patterns = build_dataset_patterns(entries, load_search_terms(terms_path))

    log.info("=== Dataset mention scan: PDF keyword search ===")
    log.info(f"Dataset catalogue: {dataset_json}")
    log.info(f"Search terms: {terms_path if Path(terms_path).exists() else 'none (catalogue names only)'}")
    log.info(f"Datasets searched: {len(patterns)} of {len(entries)}")
    log.info(f"Reference lists: {'included' if args.include_references else 'excluded'}")

    wb = openpyxl.load_workbook(args.xlsx)
    months_to_scan = args.months or MONTHS

    log_rows: list[dict] = []

    for month in months_to_scan:
        month_folder = args.year_folder / month
        if not month_folder.exists():
            log.info(f"  Skipping {month} (folder not found)")
            continue
        if month not in wb.sheetnames:
            log.warning(f"  Skipping {month} (sheet not found in workbook)")
            continue

        ws = wb[month]
        header = {cell.value: cell.column for cell in ws[1]}

        mentioned_col = header.get("Dataset(s) mentioned?")
        if not mentioned_col:
            mentioned_col = ws.max_column + 1
            ws.cell(row=1, column=mentioned_col, value="Dataset(s) mentioned?")

        matched_col = header.get("Dataset names matched")
        if not matched_col:
            matched_col = ws.max_column + 1
            ws.cell(row=1, column=matched_col, value="Dataset names matched")

        # Build list of existing rows (for matching)
        existing_rows = []
        for row in ws.iter_rows(min_row=2, values_only=True):
            row_dict = {ws.cell(1, i + 1).value: v for i, v in enumerate(row)}
            existing_rows.append(row_dict)

        pdfs = sorted(month_folder.glob("*.pdf"))
        if args.max_pdfs is not None:
            pdfs = pdfs[: max(0, args.max_pdfs)]

        log.info(f"  Scanning {len(pdfs)} PDFs in {month}…")

        for pdf in pdfs:
            text = extract_text_pypdf2(pdf)
            refs_cut = False
            if not args.include_references:
                text, refs_cut = body_text(text)
            matched = scan_datasets(text, patterns)

            row_idx = match_pdf_to_row(pdf.name, existing_rows)

            log_entry = {
                "pdf": pdf.name,
                "month": month,
                "datasets_found": "; ".join(matched) if matched else "none",
                "matched_row": row_idx + 2 if row_idx is not None else "unmatched",
                "references_excluded": "yes" if refs_cut else "no",
            }
            log_rows.append(log_entry)

            if row_idx is None:
                log.warning(f"    Could not match PDF to workbook row: {pdf.name}")
                continue

            ws_row = row_idx + 2
            ws.cell(row=ws_row, column=mentioned_col, value="Yes" if matched else "No")
            ws.cell(row=ws_row, column=matched_col, value="; ".join(matched))

    wb.save(args.xlsx)

    log_path = args.xlsx.parent / "dataset_scan_log.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["pdf", "month", "datasets_found", "matched_row", "references_excluded"])
        writer.writeheader()
        writer.writerows(log_rows)

    log.info(f"\nDataset scan log saved: {log_path}")
    log.info(f"Total PDFs scanned: {len(log_rows)}")
    log.info(f"PDFs with dataset mentions: {sum(1 for r in log_rows if r['datasets_found'] != 'none')}")
    log.info("=== Dataset scan complete ===")


if __name__ == "__main__":
    main()
