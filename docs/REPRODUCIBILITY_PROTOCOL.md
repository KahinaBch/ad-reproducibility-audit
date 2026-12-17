# Reproducibility Protocol (AD Reproducibility Audit)

This protocol defines the expected data organization, execution order, and quality-control checks for reproducing the *Alzheimer's & Dementia* audit.

## 1) Scope

- Target journal: *Alzheimer's & Dementia* (ISSN: 1552-5260)
- Analysis focus:
  - Open-science sharing indicators
  - Sex-specific analysis signals (AD-specific contribution)
  - Dataset mention detection (catalogue-based keyword search)
  - Types of data investigated: fluid biomarkers, MRI, PET, genetics, exposome (Step 4c)
  - First-author affiliation country
- Optional / exploratory:
  - Author metadata + name-based gender inference (Step 5b)

## 2) Required structure

```
.
├── data/
│   ├── raw/
│   │   └── ad_{year}_dois.csv
│   └── derived/
├── src/
├── workbooks/
│   └── {year}/
├── plots/
│   └── {year}/
└── docs/
```

## 3) Inputs and outputs by step

### Step 1 — DOI retrieval
Script: `src/get_ad_dois_by_year.py`

- Input: year argument
- Output: `data/raw/ad_{year}_dois.csv`

### Step 2 — PDF sorting + workbook creation
Script: `src/sort_ad_pdfs_by_acceptance_and_build_workbook.py`

- Input: year, PDF folder containing downloaded PDFs (flat folder)
- Output: `workbooks/{year}/AD-ReproducibleResearch_{year}.xlsx`

Notes:
- The script extracts date metadata from each PDF and sorts papers into month folders.
- Current implementation uses acceptance-date patterns detected in PDF text to infer month.
- Article titles are extracted from PDF metadata/text (filename used only as fallback).
- If a month cannot be inferred, papers are placed in `Unclassified` in the workbook.

### Step 2b — Duplicate removal
Script: `src/remove_duplicate_papers.py`

- Input: year PDF folder, workbook path
- Rows with the same DOI are the same paper: the copy named "-2" is removed from the workbook and the logs (row numbers are updated), and its PDF is moved to `duplicates_backup/`.

### Step 3 — Code-availability / reproducibility keyword scan
Script: `src/scan_keywords_update_workbook.py`

- Input: year PDF folder, workbook path
- Output:
  - Updated workbook
  - Updates workbook columns including `Keywords Matched` and `Code repository link`
  - `workbooks/{year}/keyword_scan_log.csv` (includes `repo_link` and `matched_row`)

Notes:
- Keywords are matched as whole words (case-insensitive). Substring matching counted "script" inside "manuscript"/"transcript" in 662 of 913 papers in the first 2025 run.

### Step 4 — Sex-specific keyword scan (AD-specific)
Script: `src/scan_sex_keywords_update_workbook.py`

- Input: year PDF folder, workbook path
- Output:
  - Updated workbook columns:
    - `Sex-specific keywords?`
    - `Sex keywords matched`
    - `Sex-aware level`
  - `workbooks/{year}/sex_keyword_scan_log.csv`

Step 4 classification rules:
- `sex-aware main focus`: sex/gender keyword match in the article title.
- `sex-aware consideration`: sex/gender keyword match in body text (but not title).
- Broad terms `sex`, `gender`, `woman`, `female` are checked in title only.

### Step 4b — Dataset mention scan (catalogue-based)
Script: `src/scan_dataset_mentions_update_workbook.py`

- Input:
  - year PDF folder
  - workbook path
  - dataset catalogue JSON path (default: sibling repo `ad-dataset-catalogue/data/neuroimaging_genetics.json`)
  - search terms per dataset id: `config/dataset_search_terms.json`
- Output:
  - Updated workbook columns:
    - `Dataset(s) mentioned?`
    - `Dataset names matched`
  - `workbooks/{year}/dataset_scan_log.csv` (includes `datasets_found`, `matched_row` and `references_excluded`)

Matching rules:
- Each dataset is searched by its catalogue `name` plus the terms in the config file; `"use_name": false` drops an ambiguous name (MAPT = tau gene, SAS = statistics software, IDEAL / CLAS = common words) in favour of full names.
- Acronyms (terms without lowercase letters) are case-sensitive; other terms ignore case and accents, after joining words split by end-of-line hyphenation.
- Only text before the last `REFERENCES` heading is searched, so a citation in the reference list is not a mention (`--include-references` restores whole-PDF search). Papers without a detectable heading are searched in full.

Notes:
- This is a keyword-search heuristic; manual validation is recommended.
- When datasets are added to the catalogue, check new names for ambiguity and add full names to the config file before rerunning.

### Step 4c — Types of data investigated
Script: `src/scan_study_types_update_workbook.py` (word lists and thresholds: `src/count_study_types.py`, `src/exposome_keywords.py`)

- Input: year PDF folder, workbook path
- Output:
  - Updated workbook columns `Data types (focus)`, one column per type (level), `Data type topics`
  - `workbooks/{year}/study_type_scan_log.csv`

Classification rules:
- `focus`: enough mentions in the whole paper and in the title/abstract. Thresholds (whole paper, title/abstract): MRI, PET and fluid biomarkers 20 and 2; genetics 20 and 2, or 20 and 8 for APOE/familial words; exposome 5 and 2 for specific words, or 20 and 4 for lifestyle/social words. Texts under 1,000 words need 3 mentions (5 for APOE, lifestyle and social words).
- `used/discussed`: 10 or more mentions; `brief mention`: 1 to 9; `none`.
- Fluid biomarkers need wording tied to blood or CSF (e.g. "plasma p-tau217", "CSF tau"), a p-tau site, NfL, the Aβ42/40 ratio or an assay name; GFAP or phosphorylated tau alone are not counted, because they are often tissue staining.
- Main topics of a focus paper: 3 or more mentions, at least 2 of them in the title/abstract.
- "Title/abstract" means title, abstract, keywords and highlights, located by their headings. Affiliations, correspondence and funding, which come before the abstract in this journal, are not counted there.
- The reference list is excluded; text is extracted with pdfminer, which keeps words and headings apart better than PyPDF2.

When the word lists or thresholds change, also update the website, which shows them below the Pillar IV figures (`ad-diversity-website/lib/studyTypeKeywords.json` and `components/StudyTypeMethods.tsx`).

Checks on the 2025 run: titles and trigger words were read for all exposome and genetics papers, 45 of the 160 MRI, 40 of the 133 PET and 40 of the fluid biomarker papers, and papers with a type's word in the title but below the thresholds were listed (MRI 0, PET 0, genetics 11, exposome 10). Most genetics cases are studies of autosomal-dominant cohorts, which the thresholds leave out on purpose; about 8 exposome papers are borderline misses. About 2 of the 198 fluid biomarker papers measure p-tau in tissue.

### Step 5 — Manual curation

Script: `src/prepare_sharing_review.py`

1. Prepare: lists sharing candidates (rules in `src/sharing_rules.py`: repository link, explicit code statement or code-hosting name, data-repository name) in a `Sharing review` sheet, with title, DOI link and the triggering PDF passage. Existing decisions are kept when it is rerun.
2. Review: set `Shared code?` / `Shared data?` to Yes or No for each candidate.
3. Apply (`--apply`): copies the decisions into the month sheets read by Steps 7–8.

Other manual checks in the month sheets:
- `False Positive?` (a Yes removes the paper from all denominators)
- `Language(s)`

### Step 5b — Author and name-based gender enrichment (intermediate)
Script: `src/add_author_gender_from_doi.py`

- Input: curated workbook with DOI column
- Output:
  - Updated workbook columns:
    - `First author`
    - `First author gender`
    - `Last author`
    - `Last author gender`
  - `workbooks/{year}/author_gender_log.csv`

Notes:
- Author names are retrieved from Crossref metadata using DOI.
- Gender is inferred from first names when identifiable (`Male`, `Female`, `Androgynous`, `Unknown`).

### Step 6 — Country extraction
Script: `src/add_affiliation_country_from_pdfs.py`

- Input: year PDF folder, workbook path
- Output:
  - Updated workbook country fields
  - `workbooks/{year}/pdf_affiliation_country_log.csv` (includes `status` and the `affiliation` text used)

Extraction rules:
- The first author's affiliation is number 1. It is read from page 1, then page 2, then the `AFFILIATIONS` list at the end of the article; papers with a single unnumbered affiliation use the paragraph before `Correspondence`.
- The country is the last country named in that affiliation, matched as a whole word.
- If no affiliation is found, the correspondence address is used and the row gets status `check`, to be verified by hand.

### Step 7 — Statistical analysis
Script: `src/run_ad_analysis.py`

- Input: curated workbook
- Output: `workbooks/{year}/AD_{year}_analysis.xlsx`

Notes:
- If the workbook has blank link/sharing fields, Step 7 can optionally merge `keyword_scan_log.csv` by (month, sheet row) to fill missing `Link` / `Code repository link` and infer missing sharing flags.
- Inferred sharing uses only specific evidence (`src/sharing_rules.py`); generic method words (script, pipeline, workflow, repository, reproducible) are not evidence of sharing. The summary reports how many papers have `Shared code?` set by hand, so candidate counts and confirmed counts can be told apart.

### Step 8 — Plot generation
Script: `src/plot_ad_results.py`

- Input: curated workbook
- Output: `plots/{year}/fig*.png`

Notes:
- Step 8 can optionally merge `keyword_scan_log.csv`, `sex_keyword_scan_log.csv`, and `dataset_scan_log.csv` to fill missing fields.
- Step 8 can optionally read `author_gender_log.csv` to generate first/last author gender distribution figures.
- Step 8 can optionally read the dataset catalogue JSON (default: `../ad-dataset-catalogue/data/neuroimaging_genetics.json`) to color dataset-mention plots by dataset origin.

## 4) Quality control checklist

Before statistics (Step 7):
- Workbook has all month sheets expected for the analysis period.
- `False Positive?`, `Shared code?`, and `Shared data?` columns have been reviewed.
- Sex-keyword scan completed and logs generated.
- Country extraction completed and log reviewed for unresolved rows.

Before plots (Step 8):
- Step 7 output workbook exists.
- Missing values are handled or documented.

## 5) Reproducibility notes

- PDFs are not distributed in-repo due to copyright constraints.
- Keep script execution logs/version notes in this `docs/` folder when keyword lists or extraction rules are updated.
- Any methodological change should be recorded in README and protocol together.

## 6) Current run status (2025)

- Manual retrieval completed for *Alzheimer's & Dementia* Volume 21 PDFs.
- Source folder used: `data/raw/pdfs/2025`
- Sorting executed with:
  - `src/sort_ad_pdfs_by_acceptance_and_build_workbook.py --year 2025 --pdf-folder data/raw/pdfs/2025 --out workbooks/2025/AD-ReproducibleResearch_2025.xlsx`
- Result:
  - Month subfolders created under `data/raw/pdfs/2025/` (January to December)
  - Workbook created at `workbooks/2025/AD-ReproducibleResearch_2025.xlsx`
  - Top-level original flat PDFs moved to `data/raw/pdfs/2025/original_flat_backup/` for cleanup and traceability.
  - Title column corrected from PDF-derived title extraction.
  - Step 4 re-run after title correction with sex-aware levels:
    - `sex-aware main focus`: 37
    - `sex-aware consideration`: 196
    - `none`: 680
- Method revision rerun (December 2026), Python 3.11 env `ad-reproducibility` from `environment.yml`:
  - Steps 3, 4b, 7 and 8 rerun on the same 913 PDFs with whole-word keywords, evidence-based sharing rules, per-dataset search terms and reference lists excluded; dataset catalogue at 72 datasets.
  - Keyword match 810 → 441 papers; sharing candidates: code 127, data 21 (previously 809 and 27 inferred).
  - Papers with ≥1 dataset mention 482 → 402 (references excluded in 879 PDFs); MAPT 72 → 5.
  - Step 5: 134 candidates written to the `Sharing review` sheet; manual confirmation pending.
- Country correction (December 2026): Step 6 rewritten to read the first author's affiliation instead of searching the page header for substrings; Steps 6, 7 and 8 rerun.
  - 912/913 papers attributed (previously 905); the country changed for 253 papers; United States 642 → 497.
  - Checked against the correspondence address on page 1 (813 papers): 30 differed, all because the corresponding author works in another country.
  - Not attributed: the World Dementia Council statement (February, row 2), which lists no author affiliation.
- Duplicates removed (December 2026): three papers had been downloaded twice (DOIs 10.1002/alz.70192, alz.70144, alz.70834); same text in both files. The set is now 910 papers, and Steps 7 and 8 and the `Sharing review` sheet (133 candidates) were rerun. Counts above this line refer to the 913 files.
- Step 4c added and run (December 2026) on the 910 papers: fluid biomarkers 198, MRI 160, PET 133, genetics 85, exposome 82 focus papers.
