# AD Reproducibility Audit

**Sub-repository 3 of 4** — GBM6330E Final Project | KahinaBch  
🌐 [Main Website](https://kahinabch.github.io/ad-diversity-website)

---

## Overview

A reproducible pipeline to audit open-science practices in *Alzheimer's & Dementia* (Wiley).

Adapted from: [KahinaBch/mrm-reproducible-research-2025](https://github.com/KahinaBch/mrm-reproducible-research-2025)  
Original methodology: Boudreau et al. "On the open-source landscape of Magnetic Resonance in Medicine"

Detailed workflow protocol: [`docs/REPRODUCIBILITY_PROTOCOL.md`](docs/REPRODUCIBILITY_PROTOCOL.md)

**Key differences from the MRM pipeline:**
- Journal: *Alzheimer's & Dementia* (ISSN: 1552-5260)
- ✅ Code-availability / reproducibility keyword scan (Step 3) + repository-link extraction
- ✅ **Sex-specific keyword detection added** (novel contribution — Step 4)
- ✅ Optional author metadata + name-based gender inference (Step 5b; exploratory)
- ✅ Geographic origin analysis retained

---

## Pipeline Steps

| Step | Script | Description |
|------|--------|-------------|
| 1 | `src/get_ad_dois_by_year.py` | Retrieve DOI list from Crossref |
| 2 | `src/sort_ad_pdfs_by_acceptance_and_build_workbook.py` | Sort PDFs by acceptance month, build Excel workbook |
| 2b | `src/remove_duplicate_papers.py` | Remove papers downloaded twice (same DOI) from the workbook and logs |
| 3 | `src/scan_keywords_update_workbook.py` | Scan PDFs for code-availability / reproducibility keywords, as whole words (+ repo link) |
| 4 | `src/scan_sex_keywords_update_workbook.py` | **NOVEL**: detect sex-specific analysis keywords |
| 4b | `src/scan_dataset_mentions_update_workbook.py` | Detect mentions of known AD datasets (catalogue names + `config/dataset_search_terms.json`, reference lists excluded) |
| 4c | `src/scan_study_types_update_workbook.py` | Classify papers by type of data investigated: fluid biomarkers, MRI, PET, genetics, exposome |
| 5 | Manual curation (`src/prepare_sharing_review.py`) | Confirm sharing candidates (Shared code?, Shared data?) in a review sheet |
| 5b | `src/add_author_gender_from_doi.py` | Add first/last author + inferred gender (optional) |
| 6 | `src/add_affiliation_country_from_pdfs.py` | Read the first author's country from their affiliation in the PDF |
| 7 | `src/run_ad_analysis.py` | Statistical analysis |
| 8 | `src/plot_ad_results.py` | Publication-ready figures |

### Notes on logs and augmentation

The scan scripts write CSV logs that can be merged back into the workbook-derived dataframe during Steps 7–8 to prevent undercounting when workbook cells are blank.

Where "Shared code?" / "Shared data?" are blank, Steps 7–8 mark a paper as sharing only on specific evidence (`src/sharing_rules.py`): a repository link, an explicit code statement or code-hosting name (GitHub, GitLab, Bitbucket), or a data-repository name (Zenodo, OSF, Figshare, Dryad, Dataverse). Generic method words (script, pipeline, workflow, repository, reproducible) count as keyword matches but not as sharing. A Yes/No entered by hand always takes precedence.

All figures produced by Step 8 are percent/proportion based (not raw counts), and each output file contains a single plot (no multi-panel figures).

- Step 3 writes `workbooks/{year}/keyword_scan_log.csv` (includes `repo_link` and `matched_row`)
- Step 4 writes `workbooks/{year}/sex_keyword_scan_log.csv`
- Step 4b writes `workbooks/{year}/dataset_scan_log.csv`
- Step 4c writes `workbooks/{year}/study_type_scan_log.csv`
- Step 5b writes `workbooks/{year}/author_gender_log.csv`

---

## Results (2025 run)

This repository includes a complete end-to-end run for 2025 under `data/raw/pdfs/2025/`, `workbooks/2025/`, and `plots/2025/`.

Headline results by step:

- **Step 1 (DOIs):** Crossref retrieval produced **6,931 DOIs** → `data/raw/ad_2025_dois.csv`.
- **Step 2 (PDF sort + workbook):** **910 papers** (913 PDFs, of which three were second copies, removed with `src/remove_duplicate_papers.py`) were organized into month folders under `data/raw/pdfs/2025/{Month}/` and compiled into `workbooks/2025/AD-ReproducibleResearch_2025.xlsx` (**910 workbook rows**).
- **Step 3 (Open-science keyword scan):** `workbooks/2025/keyword_scan_log.csv` created; Step 7 summary shows **441/910 papers (48.5%)** with an open-science keyword match (whole words) and **86/910 papers (9.5%)** with an extracted repository link (including **80 GitHub links**).
- **Step 4 (Sex-specific keywords):** `workbooks/2025/sex_keyword_scan_log.csv` created; Step 7 summary shows **233/910 papers (25.6%)** with sex-specific keywords.
  - Sex-aware level breakdown in the workbook: **37 “sex-aware main focus”**, **196 “sex-aware consideration”**, remainder “none/unknown”.
- **Step 4b (Dataset mentions):** `workbooks/2025/dataset_scan_log.csv` created against the 72-dataset catalogue; **401/910 PDFs (44.1%)** mention ≥1 known dataset outside their reference list.
  - Most frequently detected datasets (counts): **ADNI (153)**, **NACC (136)**, **UK Biobank (34)**, **ROSMAP (33)**, **WRAP (32)**, **Rush MAP (30)**, **A4 Study (26)**.
- **Step 4c (Types of data):** `workbooks/2025/study_type_scan_log.csv` created. Papers focusing on **fluid biomarkers: 198 (21.8%)**, **MRI: 160 (17.6%)**, **PET: 133 (14.6%)**, **genetics: 85 (9.3%)**, **exposome: 82 (9.0%)**; **480 (52.7%)** focus on at least one, 150 on two or more.
  - 420 papers (46.2%) focus on at least one biological type; only 22 of them also focus on the exposome.
  - Exposome papers by main topic: **lifestyle 57**, **social 21**, **physical-chemical 5**, **ecosystems 3** (6 distinct papers for the last two).
  - Genetics: 38 of the 85 papers have APOE or familial mutations as their only genetic topic.
- **Step 5 (Manual curation):** **133 sharing candidates** (127 code, 21 data) listed in the workbook's `Sharing review` sheet; their manual confirmation is **pending**, so the sharing figures below are candidate counts.
- **Step 5b (Author metadata + gender, optional):** `workbooks/2025/author_gender_log.csv` created for first/last authors; used by Step 8 to generate gender distribution figures.
- **Step 6 (Country extraction):** `workbooks/2025/pdf_affiliation_country_log.csv` created; **909/910 papers (99.9%)** have an identified first-author country (40 countries). Most frequent: **United States (495)**, **China (99)**, **United Kingdom (48)**, **Canada (35)**, **Australia (30)**.
- **Step 7 (Analysis):** `workbooks/2025/AD_2025_analysis.xlsx` generated. Key results:
  - **Code sharing (candidates):** 127/910 (14.0%)
  - **Data sharing (candidates):** 21/910 (2.3%)
  - **Code OR data sharing (candidates):** 133/910 (14.6%)
  - Hosting platforms detected in links (counts): **GitHub 80**, **OSF 4**, **Zenodo 2**
- **Step 8 (Figures):** Figures written to `plots/2025/fig*.png` (see Step 8 section below for per-figure descriptions).

Notes:
- Step 7/8 “sharing” metrics are augmented using scan logs to avoid undercounting when workbook fields are blank.
- Step 4b results are computed from the PDF scan log (one row per scanned PDF).
- **Method revision (December 2026).** An earlier version of these results reported 88.6% code sharing and MAPT in 72 papers. Both were artefacts: keywords were matched as substrings ("script" inside "manuscript" in 662 papers) and generic method words counted as sharing; the dataset search matched "MAPT" (the tau gene), SAS (the software), "Acad" (Proc Natl Acad Sci) and similar words, and counted reference-list citations. Steps 3, 4b, 7 and 8 were rerun with whole-word matching, evidence-based sharing rules, per-dataset search terms and reference lists excluded.
- **Country correction (December 2026).** Step 6 used to search the whole page header for substrings ("usa" in "causal", "roc" = Taiwan in "neurocognitive"), which gave the wrong country for 253 of 913 papers and overcounted the United States (642 instead of 497, counts before duplicates were removed). It now reads the first author's own affiliation and matches whole words. Steps 6–8 were rerun. The country × sharing test (Step 7) changed accordingly, but it still rests on sharing candidates that have not been curated.

---

## Prerequisites

You will need:
- Python 3.11+
- PDFs of *Alzheimer's & Dementia* articles for the target year (manual download — copyright restrictions prevent inclusion)

## Installation

```bash
conda env create -f environment.yml
conda activate ad-reproducibility
```

Or with pip:
```bash
pip install -r requirements.txt
```

---

## Running the Pipeline

If you already have a curated workbook and the scan logs (e.g., `workbooks/2025/`), you can run only Steps 7–8.

### Step 1 — Retrieve DOI list
```bash
python src/get_ad_dois_by_year.py --year 2023 --out data/raw/ad_2023_dois.csv
```

### Step 2 — Sort PDFs and build workbook
```bash
python src/sort_ad_pdfs_by_acceptance_and_build_workbook.py \
  --year 2023 \
  --pdf-folder /path/to/your/2023_pdfs
```
Output: `workbooks/2023/AD-ReproducibleResearch_2023.xlsx`

### Step 2b — Remove duplicate downloads
```bash
python src/remove_duplicate_papers.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```
Rows with the same DOI are the same paper. The extra row and its log entries are removed, and the extra PDF is moved to `duplicates_backup/` in the PDF folder.

### Step 3 — Scan code-availability / reproducibility keywords
```bash
python src/scan_keywords_update_workbook.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```

Outputs:
- Updates workbook columns including `Keywords Matched` and `Code repository link`
- Writes `workbooks/2023/keyword_scan_log.csv` with `repo_link` and `matched_row`

### Step 4 — Scan sex-specific keywords (NOVEL STEP)
```bash
python src/scan_sex_keywords_update_workbook.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```

Outputs:
- Updates workbook columns including `Sex-specific keywords?`, `Sex keywords matched`, `Sex-aware level`
- Writes `workbooks/2023/sex_keyword_scan_log.csv`

### Step 4b — Scan dataset mentions (keyword search)
This step uses the datasets of the catalogue JSON (`ad-dataset-catalogue/data/neuroimaging_genetics.json`) and scans PDF text for each dataset's `name` plus the extra terms in `config/dataset_search_terms.json` (full names; ambiguous names such as MAPT, SAS, IDEAL or CLAS are replaced by their full names). Acronyms are matched case-sensitively, and only the text before the last `REFERENCES` heading is searched (add `--include-references` to search the whole PDF). When a dataset is added to the catalogue, check whether its name is ambiguous and add its full name to the config file.

```bash
python src/scan_dataset_mentions_update_workbook.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```

Optional (explicit JSON path):
```bash
python src/scan_dataset_mentions_update_workbook.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --dataset-json ../ad-dataset-catalogue/data/neuroimaging_genetics.json
```

Outputs:
- Updates workbook columns: `Dataset(s) mentioned?`, `Dataset names matched`
- Writes `workbooks/2023/dataset_scan_log.csv`

### Step 4c — Classify types of data investigated
```bash
python src/scan_study_types_update_workbook.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```
Each paper gets a level per type (focus, used/discussed, brief mention, none). The word lists are in `src/exposome_keywords.py` (exposome, by the four domains of [Vermeulen et al. 2020](https://doi.org/10.1126/science.aay3164)) and `src/count_study_types.py` (fluid biomarkers, MRI, PET, genetics, thresholds); to add a type, add its words and thresholds to `count_study_types.py`.

Outputs:
- Updates workbook columns `Data types (focus)`, one column per type (level) and `Data type topics`
- Writes `workbooks/2023/study_type_scan_log.csv`

To explore the exposome words on their own (any folder of papers or a .csv of abstracts; not part of the pipeline):
```bash
python src/explore_strict.py PAPERS   # words that rarely appear outside exposure studies
python src/explore_broad.py PAPERS    # adds lifestyle and social words, with their role (main topic, covariate…)
python src/count_study_types.py PAPERS
```

### Step 5 — Manual curation
List the sharing candidates (repository link, explicit code statement, or data-repository name) in a `Sharing review` sheet, with the passage of the PDF that triggered each one:
```bash
python src/prepare_sharing_review.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --year-folder /path/to/your/2023_pdfs
```
In that sheet, set `Shared code?` and `Shared data?` to Yes or No for each paper (the DOI column links to the article), then copy the decisions into the month sheets:
```bash
python src/prepare_sharing_review.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx --apply
```
Rerunning the first command keeps decisions already entered. Also check, where relevant:
- `False Positive?` (Yes/blank; a Yes removes the paper from all denominators)
- `Language(s)`

### Step 5b — Add first/last author + inferred gender (intermediate)
```bash
python src/add_author_gender_from_doi.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```

### Step 6 — Extract countries
```bash
python src/add_affiliation_country_from_pdfs.py \
  --year-folder /path/to/your/2023_pdfs \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx
```

Outputs:
- Updates the workbook column `First author affiliation country`
- Writes `workbooks/2023/pdf_affiliation_country_log.csv`, with the affiliation text used for each paper. Review rows whose `status` is `check` or `country_not_found`.

### Step 7 — Statistical analysis
```bash
python src/run_ad_analysis.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --year 2023
```

Optional (recommended if `Link` / sharing fields are incomplete in the workbook):
```bash
python src/run_ad_analysis.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --year 2023 \
  --keyword-log-csv workbooks/2023/keyword_scan_log.csv
```

### Step 8 — Generate figures
```bash
python src/plot_ad_results.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --year 2023 \
  --out-dir plots/2023
```

Output location:
- If `--out-dir` is provided, all figures are written there.
- Otherwise, the default is `plots/{year}/`.

Optional inputs (defaults: looks for logs next to the workbook):
```bash
python src/plot_ad_results.py \
  --xlsx workbooks/2023/AD-ReproducibleResearch_2023.xlsx \
  --year 2023 \
  --keyword-log-csv workbooks/2023/keyword_scan_log.csv \
  --sex-keyword-log-csv workbooks/2023/sex_keyword_scan_log.csv \
  --author-gender-log-csv workbooks/2023/author_gender_log.csv \
  --dataset-log-csv workbooks/2023/dataset_scan_log.csv \
  --dataset-json ../ad-dataset-catalogue/data/neuroimaging_genetics.json
```

Figures produced (all are percentages/proportions; one plot per file):
- `fig1_sharing_by_month.png`: Monthly % of papers sharing code and/or data (year timeline).
- `fig2_sex_keyword_analysis.png`: % of papers flagged as containing sex-specific keywords (overall).
- `fig3_country_distribution.png`: Distribution of first-author countries (top 15, % of papers with an identified country, bars coloured by continent).
- `fig4_hosting_platforms.png`: Breakdown of where shared resources are hosted (e.g., GitHub/OSF/Zenodo).
- `fig6_sex_aware_level_distribution.png`: Distribution of “sex-aware level” categories (share of papers per level).
- `fig7_top_sex_keywords.png`: Top matched sex-related keywords (share of papers mentioning each keyword).
- `fig8_country_sharing_rate.png`: % sharing code/data by country (conditional sharing rate per country).
- `fig9_github_link_rate.png`: % of papers with a GitHub link (overall).
- `fig10_first_author_gender_distribution.png`: First-author gender distribution (from `author_gender_log.csv`).
- `fig11_last_author_gender_distribution.png`: Last-author gender distribution (from `author_gender_log.csv`).
- `fig12_dataset_proportions_all_papers.png`: Dataset mentions as % of all papers (denominator = all valid papers).
- `fig13_dataset_proportions_dataset_found_papers.png`: Dataset mentions as % of dataset-mention papers only (denominator = papers with ≥1 dataset).
- `fig14_data_types_investigated.png`: Level of engagement with each type of data (% of papers; Step 4c).
- `fig15_exposome_topics.png`: Main topics of the exposome papers, by exposome domain (number of papers).
- `fig16_biological_data_topics.png`: Main topics of the fluid biomarker, MRI, PET and genetics papers (number of papers).

The figures shown on the website (fig3, fig6, fig10, fig11, fig12, fig14, fig15, fig16) are written twice: `fig*.png` for its dark theme and `fig*_light.png` for its light theme.

Dataset figure coloring:
- Bars are color-coded by dataset origin inferred from the dataset catalogue JSON (`origin` country list), grouped into region buckets (e.g., Americas/Europe/Asia/Multi-region).

---

## Data Organization

Recommended structure:

```
data/
  raw/
    ad_{year}_dois.csv                    ← DOI list from Crossref
workbooks/
  {year}/
    AD-ReproducibleResearch_{year}.xlsx   ← Curated workbook
    AD_{year}_analysis.xlsx               ← Statistical summary workbook
    keyword_scan_log.csv                  ← Step 3 log
    sex_keyword_scan_log.csv              ← Step 4 log
    dataset_scan_log.csv                  ← Step 4b log
    study_type_scan_log.csv               ← Step 4c log
    author_gender_log.csv                 ← Step 5b log (optional)
    pdf_affiliation_country_log.csv       ← Step 6 log
plots/
  {year}/
    fig1_sharing_by_month.png
    fig2_sex_keyword_analysis.png
    fig3_country_distribution.png
    fig4_hosting_platforms.png
    fig6_sex_aware_level_distribution.png
    fig7_top_sex_keywords.png
    fig8_country_sharing_rate.png
    fig9_github_link_rate.png
    fig10_first_author_gender_distribution.png
    fig11_last_author_gender_distribution.png
    fig12_dataset_proportions_all_papers.png
    fig13_dataset_proportions_dataset_found_papers.png
    fig14_data_types_investigated.png
    fig15_exposome_topics.png
    fig16_biological_data_topics.png
    fig{3,6,10,11,12,14,15,16}_*_light.png ← light-theme versions for the website
docs/
  REPRODUCIBILITY_PROTOCOL.md             ← End-to-end process and QC guidance
```

---

## ⚠️ Disclaimer

See [DISCLAIMER.md](DISCLAIMER.md) for a full statement of scope limitations.

**Key points:**
- Results are specific to one journal and one time window
- Keyword detection is a heuristic — manual validation (Step 5) is essential
- PDFs not included due to copyright
- The pipeline is reproducible and extendable to other journals/years

---

## Sex-Specific Keyword List

The following keywords are used in Step 4 to detect sex-stratified analyses:

Classification output in workbook:
- `Sex-aware level = sex-aware main focus` when a keyword appears in title.
- `Sex-aware level = sex-aware consideration` when a keyword appears in main text (not title).

Title-only broad terms: `sex`, `gender`, `woman`, `female`

**Core:** `sex-stratified`, `sex differences`, `gender-specific`

**Extended:** `sex-disaggregated`, `sex-based analysis`, `female-specific`, `male-specific`,
`sex as a biological variable`, `sex as a covariate`, `sex-conditioned`,
`menopause`, `hormonal influence`, `APOE sex interaction`, `sex-specific`,
`estrogen`, `testosterone`, `stratified by sex`, `subgroup analysis by sex`

---

## License

No license file is included in this sub-repository.
