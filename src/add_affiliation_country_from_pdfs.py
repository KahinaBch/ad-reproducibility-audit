"""
add_affiliation_country_from_pdfs.py
--------------------------------------
Step 6 of the AD Reproducibility Audit pipeline.

Extracts the first author's affiliation country from the first page(s) of each
PDF and updates the workbook column "First author affiliation country".

How it works (Alzheimer's & Dementia layout):
1. Affiliations are numbered in order of first appearance, so the first author's
   affiliation is number 1. It is read as one block ("1Department of ..., City,
   Country"), up to affiliation 2 or the end of the paragraph. Papers with a
   single affiliation have no number: the paragraph before "Correspondence" is used.
   Papers with many authors list the affiliations on page 2 or under an
   "AFFILIATIONS" heading at the end of the article; these are read when page 1 has none.
2. The country is the last country named in that block, matched as a whole word.
   (An earlier version searched the whole page header for substrings, so "usa"
   matched "causal" and "roc", an alias of Taiwan, matched "neurocognitive".)
3. If that fails, a fallback is used and the row is marked for checking in the log.

Log (pdf_affiliation_country_log.csv), column "status":
- ok            country read from the first author's affiliation
- check         fallback used (US state without country, or correspondence address): verify by hand
- country_not_found / pdf_not_found
The affiliation text that was used is in column "affiliation".

Adapted from: KahinaBch/mrm-reproducible-research-2025
"""

import argparse
import csv
import logging
import re
import unicodedata
from collections import Counter
from pathlib import Path

import openpyxl
import pdfminer.high_level
import pycountry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Names used in affiliations -> name written in the workbook (pycountry names).
COUNTRY_ALIASES = {
    "USA": "United States", "U.S.A.": "United States", "US": "United States", "U.S.": "United States",
    "United States of America": "United States",
    "UK": "United Kingdom", "U.K.": "United Kingdom", "England": "United Kingdom", "Scotland": "United Kingdom",
    "Wales": "United Kingdom", "Northern Ireland": "United Kingdom", "Great Britain": "United Kingdom",
    "South Korea": "Korea, Republic of", "Republic of Korea": "Korea, Republic of", "Korea": "Korea, Republic of",
    "Taiwan": "Taiwan", "Hong Kong SAR": "Hong Kong", "Macau": "Macao",
    "The Netherlands": "Netherlands", "Brasil": "Brazil", "Deutschland": "Germany", "España": "Spain",
    "Italia": "Italy", "Czech Republic": "Czechia", "Russia": "Russian Federation", "Vietnam": "Viet Nam",
    "Iran": "Iran, Islamic Republic of", "Turkey": "Türkiye", "Tanzania": "Tanzania, United Republic of",
    "Venezuela": "Venezuela, Bolivarian Republic of", "Bolivia": "Bolivia, Plurinational State of",
}
# Country names that are also US places or ordinary words: accepted only at the very end of the affiliation.
AMBIGUOUS = {"Georgia", "Jersey", "Jordan", "Chad", "Guinea", "Mali", "Niger", "Dominica", "Lebanon", "Cuba", "Peru"}

# Places that contain a country name; removed before looking for the country.
NOT_COUNTRIES_RE = re.compile(r"New South Wales|New Mexico|New Jersey|New England|Atlanta, Georgia|Georgia State|Lebanon, New Hampshire")

US_STATES = (
    "Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Hawaii|Idaho|Illinois|"
    "Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|"
    "Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|North Dakota|Ohio|Oklahoma|"
    "Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington|"
    "West Virginia|Wisconsin|Wyoming|Atlanta, Georgia"
)
US_STATE_RE = re.compile(rf"(?<![A-Za-z])(?:{US_STATES})(?![A-Za-z])")


def _country_names() -> dict[str, str]:
    names = {}
    for c in pycountry.countries:
        names[c.name] = c.name
        if getattr(c, "common_name", None):
            names[c.common_name] = c.name
    names.update(COUNTRY_ALIASES)
    return names


COUNTRY_NAMES = _country_names()
# Longest names first, so that "Northern Ireland" wins over "Ireland". Case-sensitive, whole words only.
COUNTRY_RE = re.compile(
    r"(?<![A-Za-zÀ-ÿ])(" + "|".join(re.escape(n) for n in sorted(COUNTRY_NAMES, key=len, reverse=True)) + r")(?![A-Za-zÀ-ÿ])"
)


def extract_text(pdf_path: Path, pages: list[int] | None = None) -> str:
    try:
        return pdfminer.high_level.extract_text(str(pdf_path), page_numbers=pages) or ""
    except Exception as e:
        log.warning(f"  pdfminer failed on {pdf_path.name}: {e}")
        return ""


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def first_affiliation(text: str) -> str:
    """Text of the first author's affiliation (number 1, or the only one), or ""."""
    m = re.search(r"(?:^|\n)\s*1[ \t]?(?!of\b)(?=[^\W\d_])", text)  # not the page header "1 of 17"
    if m:
        block = _one_line(re.split(r"\n\s*\n|\n\s*2[ \t]?(?=[^\W\d_])", text[m.end():], maxsplit=1)[0])
        if "," in block:
            return block
    # Single affiliation: closest paragraph before "Correspondence" that names a country
    head = re.split(r"\n\s*Correspondence\b", text, maxsplit=1)
    if len(head) == 2:
        for para in reversed(re.split(r"\n\s*\n", head[0])):
            if re.match(r"\s*\d", para) or re.search(r"Grant|Award|Fellowship|Funding", para):
                continue  # another author's affiliation, or funding text
            if "," in para and country_in(para):
                return _one_line(para)
    return ""


def country_in(text: str) -> str:
    """Last country named in an affiliation (whole words), or ""."""
    text = NOT_COUNTRIES_RE.sub("-", _one_line(text))
    for m in reversed(list(COUNTRY_RE.finditer(text))):
        if m.group(1) in AMBIGUOUS and text[m.end():].strip(" .;,"):
            continue
        return COUNTRY_NAMES[m.group(1)]
    return ""


def find_country(text: str) -> tuple[str, str, str]:
    """(country, status, affiliation text used) from the text of the first page(s)."""
    aff = first_affiliation(text)
    if aff:
        country = country_in(aff)
        if country:
            return country, "ok", aff
        if US_STATE_RE.search(aff):
            return "United States", "check", aff
    m = re.search(r"\n\s*Correspondence\b(.*?)(?:E-?mail|\n\s*\n|$)", text, re.S)
    if m and country_in(m.group(1)):
        return country_in(m.group(1)), "check", "Correspondence: " + _one_line(m.group(1))
    return "", "country_not_found", aff


def find_country_at_end(text: str) -> tuple[str, str, str] | None:
    """Same, from the "AFFILIATIONS" list at the end of the article (None if there is none)."""
    for m in re.finditer(r"\bAFFILIATIONS\b", text):
        aff = first_affiliation(text[m.end():])
        if country_in(aff):
            return country_in(aff), "ok", aff
    return None


def country_from_pdf(pdf_path: Path) -> tuple[str, str, str]:
    """Page 1, then pages 1-2, then the end of the article; the fallback result only if all fail."""
    result = find_country(extract_text(pdf_path, [0]))
    if result[1] == "ok":
        return result
    second = find_country(extract_text(pdf_path, [0, 1]))
    if second[1] == "ok":
        return second
    return find_country_at_end(extract_text(pdf_path)) or (result if result[0] else second)


def _key(name: str) -> str:
    return unicodedata.normalize("NFC", name or "").lower().strip()


def update_workbook_countries(year_folder: Path, workbook_path: Path, log_rows: list[dict]):
    """Extract the affiliation country of each paper and update the workbook."""
    wb = openpyxl.load_workbook(workbook_path)
    wb.save(workbook_path.with_suffix(".backup.xlsx"))

    for month in MONTHS:
        if month not in wb.sheetnames:
            continue
        ws = wb[month]
        header = {cell.value: cell.column for cell in ws[1]}
        country_col, doi_col, fn_col = (header.get(h) for h in ("First author affiliation country", "DOI", "Filename"))
        if not country_col or not fn_col:
            log.warning(f"  Country or Filename column missing in sheet '{month}' — skipping.")
            continue
        pdfs = {_key(p.name): p for p in (year_folder / month).glob("*.pdf")}
        log.info(f"  {month}: {ws.max_row - 1} papers")

        for row_idx in range(2, ws.max_row + 1):
            doi = str(ws.cell(row=row_idx, column=doi_col).value or "").lower().strip() if doi_col else ""
            filename = str(ws.cell(row=row_idx, column=fn_col).value or "")
            entry = {"month": month, "row": row_idx, "doi": doi, "pdf": filename,
                     "country": "", "status": "pdf_not_found", "affiliation": ""}
            log_rows.append(entry)
            pdf_path = pdfs.get(_key(filename))
            if pdf_path:
                country, status, aff = country_from_pdf(pdf_path)
                entry.update(pdf=pdf_path.name, country=country, status=status, affiliation=aff[:300])
            ws.cell(row=row_idx, column=country_col, value=entry["country"])

    wb.save(workbook_path)
    log.info("Workbook updated with country data.")


def main():
    parser = argparse.ArgumentParser(description="Extract first-author affiliation country from PDFs.")
    parser.add_argument("--year-folder", type=Path, required=True, help="Folder containing month subfolders with PDFs")
    parser.add_argument("--xlsx", type=Path, required=True, help="Path to the Excel workbook")
    args = parser.parse_args()

    log.info("=== Step 6: Country extraction from PDFs ===")
    log_rows: list[dict] = []
    update_workbook_countries(args.year_folder, args.xlsx, log_rows)

    log_path = args.xlsx.parent / "pdf_affiliation_country_log.csv"
    with open(log_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["month", "row", "doi", "pdf", "country", "status", "affiliation"])
        writer.writeheader()
        writer.writerows(log_rows)

    log.info(f"  Rows processed: {len(log_rows)} | " + ", ".join(f"{k}: {v}" for k, v in Counter(r["status"] for r in log_rows).items()))
    log.info(f"  Log saved: {log_path}")
    log.info("=== Step 6 complete ===")


if __name__ == "__main__":
    main()
