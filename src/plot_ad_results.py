"""
plot_ad_results.py
-------------------
Step 7 of the AD Reproducibility Audit pipeline.

Generates publication-ready figures from the curated workbook:
1. Code/data sharing rates over time (with historical comparison)
2. Hosting platform breakdown (pie/bar)
3. Geographic origin of first authors (bar)
4. Sex-specific keyword rate (bar + annotation)
5. Conditional sharing rate by country

Color palette matches the main website (purple/pink/dark blue theme).

Adapted from: KahinaBch/mrm-reproducible-research-2025
"""

import argparse
import json
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for server/pipeline use
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import openpyxl

from sharing_rules import is_code_candidate, is_data_candidate

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Color palette ─────────────────────────────────────────────────────────────
PURPLE = "#7C3AED"
PINK = "#BE185D"
BLUE_DARK = "#1E3A8A"
GRAY = "#6B7280"

# Dark and light versions, matching the website's two themes. The continent colours follow the
# website's world map and are chosen per background so that they stay distinguishable, including
# with colour-blindness.
THEMES = {
    "dark": {
        "suffix": "", "bg": "#0F0A1E", "panel": "#1A1030", "spine": "#3D2070", "grid": "#2D1B69",
        "text": "#F3F4F6", "accent": "#DDD6FE", "bar_edge": "#DDD6FE",
        "continents": {"North America": "#7C3AED", "Europe": "#EC4899", "Asia": "#0EA5E9", "South America": "#0D9488",
                       "Africa": "#65A30D", "Oceania": "#B45309", "Multi-region": "#94A3B8", "Other": "#6B7280"},
        "levels": {"focus": "#67E8F9", "used/discussed": "#0E9CB8", "brief mention": "#155E75", "none": "#4B4663"},
        "domains": {"Lifestyle": "#0EA5E9", "Social": "#EC4899", "Physical-Chemical": "#B45309", "Ecosystems": "#65A30D"},
        "types": {"Fluid biomarkers": "#EC4899", "MRI": "#7C3AED", "PET": "#B45309", "Genetics": "#0D9488"},
    },
    "light": {
        "suffix": "_light", "bg": "#FFFFFF", "panel": "#FFFFFF", "spine": "#D5CCE6", "grid": "#D5CCE6",
        "text": "#1F1535", "accent": "#1F1535", "bar_edge": "#FFFFFF",
        "continents": {"North America": "#5B21B6", "Europe": "#EC4899", "Asia": "#2563EB", "South America": "#0891B2",
                       "Africa": "#166534", "Oceania": "#D97706", "Multi-region": "#64748B", "Other": "#6B7280"},
        "levels": {"focus": "#155E75", "used/discussed": "#0891B2", "brief mention": "#58BDD3", "none": "#DAD6E3"},
        "domains": {"Lifestyle": "#0891B2", "Social": "#EC4899", "Physical-Chemical": "#D97706", "Ecosystems": "#166534"},
        "types": {"Fluid biomarkers": "#EC4899", "MRI": "#7C3AED", "PET": "#D97706", "Genetics": "#0891B2"},
    },
}


def use_theme(name: str) -> None:
    """Set the colours used by the figures drawn next ("dark" or "light")."""
    global THEME, ACCENT, BAR_EDGE
    THEME = THEMES[name]
    ACCENT, BAR_EDGE = THEME["accent"], THEME["bar_edge"]
    plt.rcParams.update({
        "figure.facecolor": THEME["bg"],
        "axes.facecolor": THEME["panel"],
        "axes.edgecolor": THEME["spine"],
        "axes.labelcolor": THEME["text"],
        "xtick.color": THEME["text"],
        "ytick.color": THEME["text"],
        "text.color": THEME["text"],
        "grid.color": THEME["grid"],
        "grid.alpha": 0.4,
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
    })


use_theme("dark")


def themed(file_name: str) -> str:
    """fig.png -> fig_light.png for the light theme."""
    return file_name.replace(".png", f"{THEME['suffix']}.png")


MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

# Historical sharing rates from MRM study for comparison context
HISTORICAL_SHARING = {
    "2019 (MRM)": 11,
    "2020 (MRM)": 14,
    "2021 (MRM)": 31,
}


def load_df(xlsx_path: Path) -> pd.DataFrame:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True)
    frames = []
    for month in MONTHS:
        if month not in wb.sheetnames:
            continue
        ws = wb[month]
        data = list(ws.values)
        if len(data) < 2:
            continue
        df = pd.DataFrame(data[1:], columns=data[0])
        df["_Month"] = month
        df["_MonthNum"] = MONTHS.index(month) + 1
        df["_RowInSheet"] = list(range(2, 2 + len(df)))
        frames.append(df)
    wb.close()
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def augment_from_keyword_scan_log(df: pd.DataFrame, keyword_log_csv: Path | None) -> pd.DataFrame:
    """Merge Step 3 keyword scan log (month + matched_row) to fill link/sharing fields."""
    if df.empty or not keyword_log_csv:
        return df
    keyword_log_csv = Path(keyword_log_csv)
    if not keyword_log_csv.exists():
        return df

    log_df = pd.read_csv(keyword_log_csv)
    cols = {c.lower(): c for c in log_df.columns}
    needed = {"month", "matched_row", "keywords_found", "repo_link"}
    if not needed.issubset(set(cols.keys())):
        return df

    log_df = log_df.rename(columns={
        cols["month"]: "month",
        cols["matched_row"]: "matched_row",
        cols["keywords_found"]: "keywords_found",
        cols["repo_link"]: "repo_link",
    })

    log_df["month"] = log_df["month"].astype(str)
    log_df["matched_row"] = pd.to_numeric(log_df["matched_row"], errors="coerce")
    log_df = log_df.dropna(subset=["matched_row"])
    log_df["matched_row"] = log_df["matched_row"].astype(int)

    # Ensure 1:1 join keys (some logs can contain duplicates).
    log_df["keywords_found"] = log_df.get("keywords_found", "").fillna("").astype(str)
    log_df["repo_link"] = log_df.get("repo_link", "").fillna("").astype(str)

    def _union_semicolon(values: pd.Series) -> str:
        tokens: set[str] = set()
        for v in values.fillna("").astype(str):
            for t in v.split(";"):
                t = t.strip()
                if t:
                    tokens.add(t)
        return ";".join(sorted(tokens))

    def _first_nonempty(values: pd.Series) -> str:
        for v in values.fillna("").astype(str):
            s = v.strip()
            if s and s.lower() not in {"none", "nan"}:
                return s
        return ""

    log_df = (
        log_df.groupby(["month", "matched_row"], as_index=False)
        .agg({"keywords_found": _union_semicolon, "repo_link": _first_nonempty})
    )

    df2 = df.merge(
        log_df[["month", "matched_row", "keywords_found", "repo_link"]],
        how="left",
        left_on=["_Month", "_RowInSheet"],
        right_on=["month", "matched_row"],
    )

    repo_link = df2.get("repo_link", pd.Series("", index=df2.index)).fillna("")
    if "Link" in df2.columns:
        existing = df2["Link"].fillna("").astype(str).str.strip()
        df2["Link"] = existing.where(existing.ne(""), repo_link)
    if "Code repository link" in df2.columns:
        existing = df2["Code repository link"].fillna("").astype(str).str.strip()
        df2["Code repository link"] = existing.where(existing.ne(""), repo_link)

    # Infer sharing only where the workbook is blank, from specific evidence (see sharing_rules.py)
    kw = df2.get("keywords_found", pd.Series("", index=df2.index)).fillna("").astype(str)
    inferred_code = pd.Series([is_code_candidate(k, l) for k, l in zip(kw, repo_link)], index=df2.index)
    inferred_data = pd.Series([is_data_candidate(k, l) for k, l in zip(kw, repo_link)], index=df2.index)

    if "Shared code?" in df2.columns:
        existing = df2["Shared code?"].fillna("").astype(str).str.strip()
        df2["Shared code?"] = existing.where(existing.ne(""), inferred_code.map(lambda b: "Yes" if b else ""))
    if "Shared data?" in df2.columns:
        existing = df2["Shared data?"].fillna("").astype(str).str.strip()
        df2["Shared data?"] = existing.where(existing.ne(""), inferred_data.map(lambda b: "Yes" if b else ""))

    return df2


def augment_from_sex_keyword_scan_log(df: pd.DataFrame, sex_keyword_log_csv: Path | None) -> pd.DataFrame:
    """Merge Step 4 sex keyword scan log (month + pdf filename).

    Expected columns: pdf, month, sex_analysis, sex_aware_level
    """
    if df.empty or not sex_keyword_log_csv:
        return df
    sex_keyword_log_csv = Path(sex_keyword_log_csv)
    if not sex_keyword_log_csv.exists():
        return df

    log_df = pd.read_csv(sex_keyword_log_csv)
    cols = {c.lower(): c for c in log_df.columns}
    needed = {"pdf", "month", "sex_analysis", "sex_aware_level"}
    if not needed.issubset(set(cols.keys())):
        return df

    log_df = log_df.rename(columns={
        cols["pdf"]: "pdf",
        cols["month"]: "month",
        cols["sex_analysis"]: "sex_analysis",
        cols["sex_aware_level"]: "sex_aware_level",
    })

    log_df["month"] = log_df["month"].astype(str)
    log_df["pdf"] = log_df["pdf"].astype(str)

    # Normalize join keys
    df_key = df.copy()
    if "Filename" in df_key.columns:
        df_key["_FilenameNorm"] = df_key["Filename"].fillna("").astype(str).str.strip()
    else:
        df_key["_FilenameNorm"] = ""
    df_key["_MonthNorm"] = df_key.get("_Month", df_key.get("Month", "")).fillna("").astype(str).str.strip()

    log_df["_FilenameNorm"] = log_df["pdf"].fillna("").astype(str).str.strip()
    log_df["_MonthNorm"] = log_df["month"].fillna("").astype(str).str.strip()

    df2 = df_key.merge(
        log_df[["_FilenameNorm", "_MonthNorm", "sex_analysis", "sex_aware_level"]],
        how="left",
        on=["_FilenameNorm", "_MonthNorm"],
    )

    # Fill workbook columns if present and blank
    if "Sex-specific keywords?" in df2.columns:
        existing = df2["Sex-specific keywords?"].fillna("").astype(str).str.strip()
        incoming = df2["sex_analysis"].fillna("").astype(str).str.strip()
        df2["Sex-specific keywords?"] = existing.where(existing.ne(""), incoming)
    if "Sex-aware level" in df2.columns:
        existing = df2["Sex-aware level"].fillna("").astype(str).str.strip()
        incoming = df2["sex_aware_level"].fillna("").astype(str).str.strip()
        df2["Sex-aware level"] = existing.where(existing.ne(""), incoming)

    return df2.drop(columns=["_FilenameNorm", "_MonthNorm"], errors="ignore")


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def default_dataset_json_path() -> Path:
    # Repo layout: files/ad-reproducibility-audit (this repo) next to files/ad-dataset-catalogue
    return _repo_root().parent / "ad-dataset-catalogue" / "data" / "neuroimaging_genetics.json"


def _country_to_region(country: str) -> str:
    c = (country or "").strip()
    if not c:
        return "Unknown"

    # Country names as written in the catalogue's `origin` lists.
    europe = {
        "UK", "Ireland", "Finland", "France", "Greece", "Italy", "Poland", "Spain", "Portugal", "Germany",
        "Netherlands", "Belgium", "Switzerland", "Austria", "Sweden", "Norway", "Denmark", "Iceland", "Serbia",
    }
    americas = {
        "USA", "Canada", "Argentina", "Brazil", "Chile", "Colombia", "Mexico", "Peru", "Cuba",
        "Dominican Republic", "Puerto Rico", "Venezuela",
    }
    asia = {
        "Japan", "South Korea", "India", "China", "Taiwan", "Hong Kong", "Singapore", "Vietnam", "Philippines",
        "Turkey",
    }
    africa = {
        "Ghana", "Nigeria", "Uganda", "Tanzania", "Congo", "Republic of Congo", "Democratic Republic of Congo",
        "Central African Republic",
    }
    oceania = {"Australia", "New Zealand"}

    if c in europe:
        return "Europe"
    if c in americas:
        return "Americas"
    if c in asia:
        return "Asia"
    if c in africa:
        return "Africa"
    if c in oceania:
        return "Oceania"
    return "Other"


def load_dataset_origin_regions(dataset_json: Path) -> dict[str, str]:
    """Return mapping: dataset name -> origin region bucket."""
    with open(dataset_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    mapping: dict[str, str] = {}
    if not isinstance(data, list):
        return mapping

    for item in data:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        origins = item.get("origin")
        if not isinstance(name, str) or not name.strip():
            continue
        if not isinstance(origins, list) or not origins:
            mapping[name.strip()] = "Unknown"
            continue
        regions = {_country_to_region(str(c)) for c in origins if str(c).strip()}
        regions.discard("Unknown")
        mapping[name.strip()] = list(regions)[0] if len(regions) == 1 else "Multi-region"
    return mapping


def augment_from_dataset_scan_log(df: pd.DataFrame, dataset_log_csv: Path | None) -> pd.DataFrame:
    """Merge Step 4b dataset scan log (month + matched_row) to fill dataset fields."""
    if df.empty or not dataset_log_csv:
        return df
    dataset_log_csv = Path(dataset_log_csv)
    if not dataset_log_csv.exists():
        return df

    log_df = pd.read_csv(dataset_log_csv)
    cols = {c.lower(): c for c in log_df.columns}
    needed = {"month", "matched_row", "datasets_found"}
    if not needed.issubset(set(cols.keys())):
        return df

    log_df = log_df.rename(columns={
        cols["month"]: "month",
        cols["matched_row"]: "matched_row",
        cols["datasets_found"]: "datasets_found",
    })

    log_df["month"] = log_df["month"].astype(str)
    log_df["matched_row"] = pd.to_numeric(log_df["matched_row"], errors="coerce")
    log_df = log_df.dropna(subset=["matched_row"])
    log_df["matched_row"] = log_df["matched_row"].astype(int)
    log_df["datasets_found"] = log_df["datasets_found"].fillna("").astype(str)

    def _union_semicolon(values: pd.Series) -> str:
        tokens: set[str] = set()
        for v in values.fillna("").astype(str):
            for t in v.split(";"):
                t = t.strip()
                if t:
                    tokens.add(t)
        return ";".join(sorted(tokens))

    log_df = (
        log_df.groupby(["month", "matched_row"], as_index=False)
        .agg({"datasets_found": _union_semicolon})
    )

    df2 = df.merge(
        log_df[["month", "matched_row", "datasets_found"]],
        how="left",
        left_on=["_Month", "_RowInSheet"],
        right_on=["month", "matched_row"],
    )

    has_any = (
        df2["datasets_found"].fillna("").astype(str).str.strip().ne("")
        & df2["datasets_found"].fillna("").astype(str).str.strip().str.lower().ne("none")
    )
    if "Dataset(s) mentioned?" in df2.columns:
        existing = df2["Dataset(s) mentioned?"].fillna("").astype(str).str.strip()
        incoming = has_any.map(lambda b: "Yes" if b else "No")
        df2["Dataset(s) mentioned?"] = existing.where(existing.ne(""), incoming)
    if "Dataset names matched" in df2.columns:
        existing = df2["Dataset names matched"].fillna("").astype(str).str.strip()
        incoming = df2["datasets_found"].where(has_any, "")
        df2["Dataset names matched"] = existing.where(existing.ne(""), incoming)

    return df2


def _split_semicolon_list(val: str) -> list[str]:
    if val is None:
        return []
    s = str(val).strip()
    if not s or s.lower() in {"none", "nan"}:
        return []
    parts = [p.strip() for p in s.split(";")]
    return [p for p in parts if p]


def fig_dataset_mentions(
    df: pd.DataFrame,
    year: int,
    out_dir: Path,
    dataset_json: Path | None,
    denom: str,
    out_name: str,
    title: str,
):
    """Plot dataset mention rates.

    denom:
      - "all": denominator = all valid papers
      - "matched": denominator = only valid papers with >=1 dataset mention
    """
    if "Dataset names matched" not in df.columns:
        log.warning("Dataset columns not found — skipping dataset mention plots.")
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    if len(valid) == 0:
        return

    series = valid["Dataset names matched"].fillna("").astype(str)
    has_dataset = series.str.strip().ne("") & series.str.strip().str.lower().ne("none")

    if denom == "matched":
        valid = valid[has_dataset].copy()

    denom_n = int(len(valid))
    if denom_n == 0:
        return

    counts: dict[str, int] = {}
    for v in valid["Dataset names matched"].dropna():
        for name in _split_semicolon_list(v):
            counts[name] = counts.get(name, 0) + 1

    if not counts:
        log.warning("No dataset mentions found — skipping dataset mention plots.")
        return

    origin_region: dict[str, str] = {}
    if dataset_json:
        dataset_json = Path(dataset_json)
        if dataset_json.exists():
            origin_region = load_dataset_origin_regions(dataset_json)
        else:
            log.warning(f"Dataset JSON not found: {dataset_json} — plotting without origin colors.")

    rows = []
    for name, n in counts.items():
        pct = float(n) / float(denom_n) * 100
        region = origin_region.get(name, "Unknown")
        rows.append((name, n, pct, region))

    rows.sort(key=lambda t: t[2], reverse=True)
    labels = [r[0] for r in rows]
    pcts = [round(r[2], 1) for r in rows]
    regions = [r[3] for r in rows]

    region_order = ["Americas", "Europe", "Asia", "Africa", "Oceania", "Multi-region", "Other", "Unknown"]
    region_palette = {**THEME["continents"], "Americas": THEME["continents"]["North America"]}
    colors = [region_palette.get(r, GRAY) for r in regions]

    fig_h = max(6.0, 0.35 * len(labels) + 1.8)
    fig, ax = plt.subplots(figsize=(11.5, fig_h))
    y = np.arange(len(labels))
    bars = ax.barh(y, pcts, color=colors, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.5)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("% of Papers")
    ax.set_title(f"{title} ({year})")
    ax.grid(axis="x", alpha=0.3)
    ax.set_xlim(0, max(pcts + [5]) * 1.15)

    for bar, v in zip(bars, pcts):
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)

    legend_items = []
    for r in region_order:
        if r in set(regions):
            legend_items.append(mpatches.Patch(color=region_palette.get(r, GRAY), label=r))
    if legend_items:
        ax.legend(handles=legend_items, fontsize=9, loc="lower right", framealpha=0.25)

    plt.tight_layout()
    path = out_dir / themed(out_name)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def _safe_yes_series(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(False, index=df.index)
    return df[col].fillna("").astype(str).str.lower().str.strip().eq("yes")


def fig_sex_analysis_by_month(df: pd.DataFrame, year: int, out_dir: Path):
    """Monthly % of papers with sex-analysis keywords (Step 4)."""
    if "Sex-specific keywords?" not in df.columns:
        log.warning("Sex-specific keywords column not found — skipping sex-analysis-by-month plot.")
        return

    monthly = []
    for i, month in enumerate(MONTHS, 1):
        m_df = df[df["_MonthNum"] == i]
        if len(m_df) == 0:
            continue
        valid = m_df[m_df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"]
        if len(valid) == 0:
            continue
        has_sex = _safe_yes_series(valid, "Sex-specific keywords?")
        pct = float(100 * has_sex.mean())
        monthly.append({"month": month[:3], "pct": round(pct, 1)})

    if not monthly:
        log.warning("No monthly data for sex-analysis-by-month plot.")
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    months = [r["month"] for r in monthly]
    pcts = [r["pct"] for r in monthly]

    bars = ax.bar(months, pcts, color=PINK, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.6, zorder=3)
    ax.plot(months, pcts, color=ACCENT, linewidth=2, marker="o", markersize=5, zorder=4)

    for bar, pct in zip(bars, pcts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{pct:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            color=ACCENT,
        )

    ax.set_xlabel("Acceptance Month")
    ax.set_ylabel("% Papers with Sex-Analysis Keywords")
    ax.set_title(f"Sex-Analysis Keyword Detection by Acceptance Month ({year})")
    ax.grid(axis="y", zorder=0)
    ax.set_ylim(0, max(pcts + [10]) * 1.2)

    plt.tight_layout()
    path = out_dir / "fig5_sex_analysis_by_month.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_sex_analysis_overall(df: pd.DataFrame, year: int, out_dir: Path):
    """Single-plot figure: overall % of valid papers flagged as sex-analysis."""
    if "Sex-specific keywords?" not in df.columns:
        log.warning("Sex-specific keywords column not found — skipping sex-analysis plot.")
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    if len(valid) == 0:
        return

    has_sex = _safe_yes_series(valid, "Sex-specific keywords?")
    pct_sex = float(100 * has_sex.mean())
    pct_no = 100.0 - pct_sex

    fig, ax = plt.subplots(figsize=(8.5, 5))
    labels = ["Sex analysis (Yes)", "Sex analysis (No)"]
    vals = [round(pct_sex, 1), round(pct_no, 1)]
    colors = [PINK, GRAY]
    bars = ax.bar(labels, vals, color=colors, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.6)
    ax.set_ylabel("% of Valid Papers")
    ax.set_title(f"Sex-Analysis Keyword Detection Rate — Alzheimer's & Dementia ({year})")
    ax.set_ylim(0, max(vals + [10]) * 1.25)
    ax.grid(axis="y", alpha=0.3)

    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
            color=ACCENT,
        )

    plt.tight_layout()
    # Keep filename stable even though this is now a single-plot figure.
    path = out_dir / "fig2_sex_keyword_analysis.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_top_sex_keywords(df: pd.DataFrame, year: int, out_dir: Path):
    """Single-plot figure: top sex keywords, shown as % of sex-analysis papers."""
    if "Sex keywords matched" not in df.columns or "Sex-specific keywords?" not in df.columns:
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    valid = valid[_safe_yes_series(valid, "Sex-specific keywords?")]
    if len(valid) == 0:
        return

    kw_counts: dict[str, int] = {}
    for val in valid["Sex keywords matched"].dropna():
        for kw in str(val).split(";"):
            kw = kw.strip()
            if kw:
                kw_counts[kw] = kw_counts.get(kw, 0) + 1

    if not kw_counts:
        return

    top_kw = sorted(kw_counts.items(), key=lambda x: x[1], reverse=True)[:12]
    labels = [k for k, _ in top_kw]
    counts = np.array([v for _, v in top_kw], dtype=float)
    denom = float(len(valid))
    pcts = (counts / denom * 100).round(1) if denom else counts * 0

    fig, ax = plt.subplots(figsize=(10.5, 6))
    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, pcts, color=PINK, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.5)
    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(labels, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("% of Sex-Analysis Papers")
    ax.set_title(f"Most Frequent Sex-Analysis Keywords ({year})")
    ax.grid(axis="x", alpha=0.3)

    for bar, v in zip(bars, pcts):
        ax.text(bar.get_width() + 0.4, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)

    plt.tight_layout()
    path = out_dir / "fig7_top_sex_keywords.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_sex_aware_level_distribution(df: pd.DataFrame, year: int, out_dir: Path):
    """Overall distribution of Sex-aware level, as % of valid papers."""
    if "Sex-aware level" not in df.columns and "sex_aware_level" not in df.columns:
        log.warning("Sex-aware level column not found — skipping sex-aware-level plot.")
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    if len(valid) == 0:
        return

    level_col = "Sex-aware level" if "Sex-aware level" in valid.columns else "sex_aware_level"
    levels = valid[level_col].fillna("").astype(str).str.strip().str.lower()
    levels = levels.replace({"": "none", "nan": "none"})

    # Normalize common variants
    levels = levels.replace({
        "sex-aware main focus": "main focus",
        "sex-aware consideration": "consideration",
        "none": "none",
    })
    levels = levels.where(levels.isin({"main focus", "consideration", "none"}), "other")

    order = ["main focus", "consideration", "none", "other"]
    counts = levels.value_counts()
    counts = counts.reindex(order).fillna(0).astype(int)
    total = int(counts.sum())
    pcts = (counts / total * 100).round(1) if total else counts * 0

    fig, ax = plt.subplots(figsize=(8.5, 5))
    labels = ["Main focus", "Consideration", "None", "Other"]
    vals = [float(pcts[k]) for k in order]
    colors = [PURPLE, PINK, BLUE_DARK, GRAY]
    bars = ax.bar(labels, vals, color=colors, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.6)
    ax.set_ylabel("% of Valid Papers")
    ax.set_title(f"Sex-Aware Level Distribution — Alzheimer's & Dementia ({year})")
    ax.set_ylim(0, max(vals + [10]) * 1.25)
    ax.grid(axis="y", alpha=0.3)

    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
            color=ACCENT,
        )

    plt.tight_layout()
    path = out_dir / themed("fig6_sex_aware_level_distribution.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_sharing_over_time(df: pd.DataFrame, year: int, out_dir: Path):
    """Monthly sharing rates across the year + historical comparison."""
    monthly = []
    for i, month in enumerate(MONTHS, 1):
        m_df = df[df["_MonthNum"] == i]
        if len(m_df) == 0:
            continue
        valid = m_df[m_df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"]
        if len(valid) == 0:
            continue
        pct = 100 * (
            (valid["Shared code?"].str.lower().str.strip().eq("yes") |
             valid["Shared data?"].str.lower().str.strip().eq("yes")).mean()
        )
        monthly.append({"month": month[:3], "pct": round(pct, 1), "n": len(valid)})

    if not monthly:
        log.warning("No monthly data for sharing-over-time plot.")
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    months = [r["month"] for r in monthly]
    pcts = [r["pct"] for r in monthly]
    ns = [r["n"] for r in monthly]

    bars = ax.bar(months, pcts, color=PURPLE, alpha=0.8, edgecolor=BAR_EDGE, linewidth=0.6, zorder=3)
    ax.plot(months, pcts, color=ACCENT, linewidth=2, marker="o", markersize=5, zorder=4)

    # Annotate percentage per month (avoid raw counts)
    for bar, pct in zip(bars, pcts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{pct:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            color=ACCENT,
        )

    # Historical reference line
    annual_pct = np.mean(pcts)
    ax.axhline(annual_pct, color=PINK, linestyle="--", linewidth=1.5, alpha=0.8,
               label=f"Annual mean: {annual_pct:.1f}%")

    ax.set_xlabel("Acceptance Month")
    ax.set_ylabel("% Papers Sharing Code or Data")
    ax.set_title(f"Code/Data Sharing Rate by Acceptance Month — Alzheimer's & Dementia ({year})")
    ax.legend(fontsize=9)
    ax.grid(axis="y", zorder=0)
    ax.set_ylim(0, max(pcts + [10]) * 1.2)

    plt.tight_layout()
    path = out_dir / "fig1_sharing_by_month.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_sex_keyword_summary(df: pd.DataFrame, year: int, out_dir: Path):
    """Deprecated: retained for backward compatibility.

    This function previously produced a multi-panel figure. Call:
    - fig_sex_analysis_overall
    - fig_top_sex_keywords
    instead.
    """
    fig_sex_analysis_overall(df, year, out_dir)


# Continents of first-author countries (names as written by Step 6, i.e. pycountry names).
CONTINENT_COUNTRIES = {
    "North America": {"United States", "Canada", "Mexico", "Cuba", "Puerto Rico", "Dominican Republic", "Costa Rica",
                      "Guatemala", "Panama", "Jamaica"},
    "Europe": {"United Kingdom", "Ireland", "France", "Germany", "Netherlands", "Belgium", "Luxembourg", "Switzerland",
               "Austria", "Spain", "Portugal", "Italy", "Greece", "Malta", "Sweden", "Norway", "Finland", "Denmark",
               "Iceland", "Estonia", "Latvia", "Lithuania", "Poland", "Czechia", "Slovakia", "Hungary", "Slovenia",
               "Croatia", "Serbia", "Romania", "Bulgaria", "Ukraine", "Russian Federation"},
    "Asia": {"China", "Taiwan", "Taiwan, Province of China", "Hong Kong", "Japan", "Korea, Republic of", "India",
             "Singapore", "Viet Nam", "Philippines", "Thailand", "Malaysia", "Indonesia", "Pakistan", "Bangladesh",
             "Sri Lanka", "Nepal", "Iran, Islamic Republic of", "Iraq", "Israel", "Lebanon", "Jordan", "Qatar",
             "Saudi Arabia", "United Arab Emirates", "Turkey", "Türkiye", "Cyprus"},
    "South America": {"Brazil", "Argentina", "Chile", "Colombia", "Peru", "Ecuador", "Uruguay", "Paraguay",
                      "Bolivia, Plurinational State of", "Venezuela, Bolivarian Republic of"},
    "Africa": {"Ghana", "Nigeria", "Uganda", "Kenya", "Tanzania, United Republic of", "Ethiopia", "Egypt", "Morocco",
               "Tunisia", "South Africa", "Senegal", "Cameroon", "Rwanda", "Congo",
               "Congo, The Democratic Republic of the", "Central African Republic"},
    "Oceania": {"Australia", "New Zealand", "American Samoa"},
}
# Shorter labels for the official pycountry names.
COUNTRY_LABELS = {
    "Korea, Republic of": "South Korea", "Bolivia, Plurinational State of": "Bolivia", "Viet Nam": "Vietnam",
    "Taiwan, Province of China": "Taiwan", "Iran, Islamic Republic of": "Iran", "Russian Federation": "Russia",
    "Venezuela, Bolivarian Republic of": "Venezuela", "Tanzania, United Republic of": "Tanzania",
    "Congo, The Democratic Republic of the": "DR Congo",
}

def _country_continent(country: str) -> str:
    return next((k for k, names in CONTINENT_COUNTRIES.items() if country in names), "Other")


def fig_country_distribution(df: pd.DataFrame, year: int, out_dir: Path):
    """% of papers by first-author country (top 15), coloured by continent."""
    if "First author affiliation country" not in df.columns:
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    valid = valid[valid["First author affiliation country"].notna()]
    valid = valid[valid["First author affiliation country"] != ""]

    country_counts = valid["First author affiliation country"].value_counts().head(15)
    if country_counts.empty:
        return

    pct_vals = (country_counts / len(valid) * 100).round(1).tolist()
    labels = [COUNTRY_LABELS.get(c, c) for c in country_counts.index]
    continents = [_country_continent(c) for c in country_counts.index]

    colors = THEME["continents"]
    fig, ax = plt.subplots(figsize=(10.5, 6))
    bars = ax.barh(labels, pct_vals, height=0.68, color=[colors[c] for c in continents], zorder=2)
    ax.invert_yaxis()
    ax.set_xlim(0, max(pct_vals) * 1.1)
    ax.set_xlabel(f"% of papers with an identified country (n = {len(valid)}; top {len(labels)} countries)")
    ax.set_title(f"First-Author Country Distribution ({year})")
    ax.grid(axis="x", alpha=0.6, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    for bar, v in zip(bars, pct_vals):
        ax.text(v + max(pct_vals) * 0.007, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)

    shown = [c for c in colors if c in continents]
    ax.legend(handles=[mpatches.Patch(color=colors[c], label=c) for c in shown], title="Continent",
              loc="lower right", facecolor=THEME["panel"], edgecolor="none", framealpha=1,
              title_fontproperties={"weight": "bold"})

    plt.tight_layout()
    path = out_dir / themed("fig3_country_distribution.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_country_sharing_rate(df: pd.DataFrame, year: int, out_dir: Path):
    """Single-plot figure: % sharing (code OR data) by country (top 15 countries)."""
    if "First author affiliation country" not in df.columns:
        return
    if "Shared code?" not in df.columns and "Shared data?" not in df.columns:
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    valid = valid[valid["First author affiliation country"].notna()]
    valid = valid[valid["First author affiliation country"] != ""]
    if len(valid) == 0:
        return

    country_counts = valid["First author affiliation country"].value_counts().head(15)
    if country_counts.empty:
        return
    countries = country_counts.index.tolist()

    valid["_shared"] = (
        valid.get("Shared code?", pd.Series("", index=valid.index)).fillna("").astype(str).str.lower().str.strip().eq("yes") |
        valid.get("Shared data?", pd.Series("", index=valid.index)).fillna("").astype(str).str.lower().str.strip().eq("yes")
    )
    sharing_by_country = (valid.groupby("First author affiliation country")["_shared"].mean() * 100).to_dict()
    sharing_vals = [round(float(sharing_by_country.get(c, 0)), 1) for c in countries]

    fig, ax = plt.subplots(figsize=(10.5, 6))
    colors_share = [PINK if v >= 30 else BLUE_DARK for v in sharing_vals]
    bars = ax.barh(countries, sharing_vals, color=colors_share, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.5)
    ax.invert_yaxis()
    ax.set_xlabel("% Papers Sharing Code or Data")
    ax.set_title(f"Code/Data Sharing Rate by Country ({year})")
    ax.grid(axis="x", alpha=0.3)
    ax.set_xlim(0, 100)

    for bar, v in zip(bars, sharing_vals):
        ax.text(v + 0.5, bar.get_y() + bar.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)

    plt.tight_layout()
    path = out_dir / "fig8_country_sharing_rate.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_hosting_platforms(df: pd.DataFrame, year: int, out_dir: Path):
    """Bar chart of hosting platform usage."""
    if "Link" not in df.columns:
        return

    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"]
    links = valid["Link"].dropna()
    links = links[links.astype(str).str.strip() != ""]

    platform_map = {
        "GitHub": "github",
        "OSF": "osf.io",
        "Zenodo": "zenodo",
        "Dryad": "datadryad",
        "Figshare": "figshare",
    }
    counts = {p: int(links.str.lower().str.contains(kw).sum()) for p, kw in platform_map.items()}
    counts["Other"] = int(len(links) - sum(counts.values()))
    counts = {k: v for k, v in counts.items() if v > 0}

    if not counts:
        return

    total_links = sum(counts.values())
    pct = {k: (v / total_links * 100) if total_links else 0 for k, v in counts.items()}

    fig, ax = plt.subplots(figsize=(8, 5))
    platforms = list(counts.keys())
    vals = [round(pct[p], 1) for p in platforms]
    palette = [PURPLE, PINK, BLUE_DARK, "#0E7490", "#065F46", GRAY]
    ax.bar(platforms, vals, color=palette[:len(platforms)], alpha=0.85,
           edgecolor=BAR_EDGE, linewidth=0.5)
    ax.set_ylabel("% of Links")
    ax.set_title(f"Code/Data Hosting Platforms — Alzheimer's & Dementia ({year})")
    ax.grid(axis="y", alpha=0.3)
    for i, v in enumerate(vals):
        ax.text(i, v + 0.4, f"{v:.1f}%", ha="center", fontsize=10)

    plt.tight_layout()
    path = out_dir / "fig4_hosting_platforms.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_github_link_rate(df: pd.DataFrame, year: int, out_dir: Path):
    """Single-plot figure: % of valid papers that provide a GitHub link."""
    # We prefer the merged fields from keyword_scan_log.csv, but fall back to workbook columns.
    valid = df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"].copy()
    if len(valid) == 0:
        return

    link_cols = []
    for c in ["repo_link", "Link", "Code repository link"]:
        if c in valid.columns:
            link_cols.append(c)

    if not link_cols:
        log.warning("No link columns available — skipping GitHub link rate plot.")
        return

    def has_github(row) -> bool:
        for c in link_cols:
            v = row.get(c)
            if v is None:
                continue
            s = str(v).strip().lower()
            if not s or s in {"none", "nan"}:
                continue
            if "github.com" in s or s.startswith("github"):
                return True
        return False

    has_gh = valid.apply(has_github, axis=1)
    pct_yes = float(100 * has_gh.mean())
    pct_no = 100.0 - pct_yes

    fig, ax = plt.subplots(figsize=(8.5, 5))
    labels = ["GitHub link (Yes)", "GitHub link (No)"]
    vals = [round(pct_yes, 1), round(pct_no, 1)]
    colors = [PURPLE, GRAY]
    bars = ax.bar(labels, vals, color=colors, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.6)
    ax.set_ylabel("% of Valid Papers")
    ax.set_title(f"Papers Providing a GitHub Link — Alzheimer's & Dementia ({year})")
    ax.set_ylim(0, max(vals + [10]) * 1.25)
    ax.grid(axis="y", alpha=0.3)

    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{v:.1f}%",
            ha="center",
            va="bottom",
            fontsize=10,
            color=ACCENT,
        )

    plt.tight_layout()
    path = out_dir / "fig9_github_link_rate.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


STUDY_TYPES = ["Fluid biomarkers", "MRI", "PET", "Genetics", "Exposome"]
# Figure labels for topics whose name in the word list is technical
TOPIC_LABELS = {
    "Lifestyle (generic, added)": "Lifestyle in general", "Inequality (area level)": "Neighbourhood disadvantage",
    "Inequality (deprivation indices, general)": "Inequality, deprivation indices", "Household income": "Income, socioeconomic status",
    "Psychological and mental stress": "Psychological stress", "Social networks": "Social networks, support",
    "Metals and generic pollutants (added)": "Metals, other pollutants", "Outdoor and indoor air pollution": "Air pollution",
    "Built environment and urban land uses": "Built environment", "Sleep behavior": "Sleep",
    "MRI (general)": "MRI in general", "White matter lesions, vascular MRI": "White matter lesions, vascular",
    "Assays and proteomic platforms": "Assays, proteomic platforms", "PET (general)": "PET in general",
    "Synaptic, inflammation and other PET": "Synaptic, inflammation, other PET", "p-tau (181, 217, 231...)": "p-tau (181, 217, 231…)",
    "Familial/autosomal-dominant AD": "Familial mutations", "Perfusion, iron and other MRI": "Perfusion, iron, other MRI",
}


def _valid_papers(df: pd.DataFrame) -> pd.DataFrame:
    return df[df.get("False Positive?", pd.Series(dtype=str)).str.lower() != "yes"]


def _ink_on(color: str) -> str:
    """Black or white text, whichever reads better on a fill."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return "#111827" if 0.2126 * r ** 2.2 + 0.7152 * g ** 2.2 + 0.0722 * b ** 2.2 > 0.30 else "#FFFFFF"


def _bare_axes(ax) -> None:
    ax.tick_params(length=0)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)


def fig_study_type_levels(df: pd.DataFrame, year: int, out_dir: Path):
    """How strongly papers engage with each type of data (% of papers per level)."""
    if any(k not in df.columns for k in STUDY_TYPES):
        log.warning("Data type columns not found (run Step 4c) — skipping data type figures.")
        return
    valid = _valid_papers(df)
    colors = THEME["levels"]
    types = sorted(STUDY_TYPES, key=lambda k: -valid[k].eq("focus").sum())
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    left = np.zeros(len(types))
    for level, color in colors.items():
        pct = np.array([valid[k].eq(level).sum() / len(valid) * 100 for k in types])
        ax.barh(types, pct, left=left, height=0.56, color=color, edgecolor=THEME["panel"], linewidth=2,
                label=level.capitalize())
        for y, (x, w) in enumerate(zip(left, pct)):
            if w >= 4:
                ax.text(x + w / 2, y, f"{w:.1f}%", ha="center", va="center", fontsize=10, color=_ink_on(color))
        left += pct
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel(f"% of papers (n = {len(valid)})")
    ax.set_title(f"Types of Data Investigated ({year})", pad=34)
    _bare_axes(ax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=10)
    plt.tight_layout()
    path = out_dir / themed("fig14_data_types_investigated.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def _topic_counts(valid: pd.DataFrame, groups) -> list[tuple[str, str, int]]:
    """(group, topic, papers) for the "Data type topics" of the given groups, largest first."""
    counts: dict[tuple[str, str], int] = {}
    for value in valid["Data type topics"].dropna():
        for topic in _split_semicolon_list(value):
            group, _, name = topic.partition(": ")
            if group in groups:
                counts[(group, name)] = counts.get((group, name), 0) + 1
    return sorted(((g, t, n) for (g, t), n in counts.items()), key=lambda r: (-r[2], list(groups).index(r[0]), r[1]))


def _fig_topics(rows, colors, n_focus: str, title: str, legend: str, out_name: str, out_dir: Path):
    fig, ax = plt.subplots(figsize=(10.5, 0.36 * len(rows) + 1.7))
    labels = [TOPIC_LABELS.get(t, t) for _, t, _ in rows]
    vals = [n for _, _, n in rows]
    bars = ax.barh(labels, vals, height=0.66, color=[colors[g] for g, _, _ in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * 1.1)
    ax.xaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.set_xlabel(f"Papers with this main topic ({n_focus}; a paper can have several)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.6, linewidth=0.8)
    ax.set_axisbelow(True)
    _bare_axes(ax)
    for bar, v in zip(bars, vals):
        ax.text(v + max(vals) * 0.01, bar.get_y() + bar.get_height() / 2, str(v), va="center", fontsize=10)
    shown = [g for g in colors if any(g == r[0] for r in rows)]
    ax.legend(handles=[mpatches.Patch(color=colors[g], label=g) for g in shown], title=legend, loc="lower right",
              facecolor=THEME["panel"], edgecolor="none", framealpha=1, title_fontproperties={"weight": "bold"})
    plt.tight_layout()
    path = out_dir / themed(out_name)
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    log.info(f"  Saved: {path}")


def fig_study_type_topics(df: pd.DataFrame, year: int, out_dir: Path):
    """Main topics of the papers focusing on the exposome (by domain), and on biological data (by type)."""
    if "Data type topics" not in df.columns:
        return
    valid = _valid_papers(df)
    n = {k: int(valid[k].eq("focus").sum()) for k in STUDY_TYPES}
    exposome = _topic_counts(valid, THEME["domains"])
    if exposome:
        _fig_topics(exposome, THEME["domains"], f"{n['Exposome']} exposome papers", f"Which Exposures Are Studied? ({year})",
                    "Exposome domain", "fig15_exposome_topics.png", out_dir)
    other = _topic_counts(valid, THEME["types"])
    if other:
        order = list(THEME["types"])
        other.sort(key=lambda r: (order.index(r[0]), -r[2]))   # grouped by type, largest first
        n_any = int(valid[order].eq("focus").any(axis=1).sum())
        _fig_topics(other, THEME["types"], f"{n_any} papers focusing on these types",
                    f"Which Biological Data Are Studied? ({year})", "Type of data", "fig16_biological_data_topics.png", out_dir)


def _normalize_gender(val: str) -> str:
    s = "" if val is None else str(val).strip()
    if not s or s.lower() in {"nan", "none", ""}:
        return "Unknown"
    s_low = s.lower()
    if s_low.startswith("f"):
        return "Female"
    if s_low.startswith("m"):
        return "Male"
    if "andro" in s_low:
        return "Androgynous"
    if "unknown" in s_low:
        return "Unknown"
    return "Other"


def fig_author_gender_distribution(author_gender_log_csv: Path | None, year: int, out_dir: Path):
    """Two single-plot figures: first- and last-author gender distributions (%)."""
    if not author_gender_log_csv:
        return
    author_gender_log_csv = Path(author_gender_log_csv)
    if not author_gender_log_csv.exists():
        log.warning("Author gender log not found — skipping gender distribution plots.")
        return

    df = pd.read_csv(author_gender_log_csv)
    if df.empty:
        return

    if "status" in df.columns:
        df = df[df["status"].fillna("").astype(str).str.lower().str.strip().eq("ok")]
    if df.empty:
        return

    order = ["Female", "Male", "Androgynous", "Unknown", "Other"]

    def _plot(col: str, out_name: str, title: str, color: str):
        if col not in df.columns:
            return
        g = df[col].apply(_normalize_gender)
        counts = g.value_counts().reindex(order).fillna(0).astype(int)
        total = int(counts.sum())
        if total == 0:
            return
        pcts = (counts / total * 100).round(1)

        fig, ax = plt.subplots(figsize=(9.5, 5.5))
        labels = order
        vals = [float(pcts[k]) for k in order]
        palette = [color, BLUE_DARK, "#A855F7", GRAY, "#0E7490"]
        bars = ax.bar(labels, vals, color=palette, alpha=0.85, edgecolor=BAR_EDGE, linewidth=0.6)
        ax.set_ylabel("% of Papers")
        ax.set_title(f"{title} — Alzheimer's & Dementia ({year})")
        ax.set_ylim(0, max(vals + [10]) * 1.25)
        ax.grid(axis="y", alpha=0.3)

        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                f"{v:.1f}%",
                ha="center",
                va="bottom",
                fontsize=10,
                color=ACCENT,
            )

        plt.tight_layout()
        path = out_dir / themed(out_name)
        plt.savefig(path, dpi=150, bbox_inches="tight")
        plt.close()
        log.info(f"  Saved: {path}")

    _plot(
        col="first_author_gender",
        out_name="fig10_first_author_gender_distribution.png",
        title="First-Author Gender Distribution",
        color=PURPLE,
    )
    _plot(
        col="last_author_gender",
        out_name="fig11_last_author_gender_distribution.png",
        title="Last-Author Gender Distribution",
        color=PINK,
    )


def main():
    parser = argparse.ArgumentParser(description="Generate publication-ready figures for A&D audit.")
    parser.add_argument("--xlsx", type=Path, required=True, help="Curated workbook path")
    parser.add_argument("--year", type=int, required=True, help="Year analysed")
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory for figures (default: plots/{year})")
    parser.add_argument(
        "--keyword-log-csv",
        type=Path,
        default=None,
        help="Optional Step 3 keyword scan log (default: alongside workbook if present)",
    )
    parser.add_argument(
        "--sex-keyword-log-csv",
        type=Path,
        default=None,
        help="Optional Step 4 sex keyword scan log (default: alongside workbook if present)",
    )
    parser.add_argument(
        "--author-gender-log-csv",
        type=Path,
        default=None,
        help="Optional author gender log CSV (default: alongside workbook if present)",
    )
    parser.add_argument(
        "--dataset-log-csv",
        type=Path,
        default=None,
        help="Optional Step 4b dataset scan log CSV (default: alongside workbook if present)",
    )
    parser.add_argument(
        "--dataset-json",
        type=Path,
        default=None,
        help="Optional dataset catalogue JSON for origin coloring (default: ../ad-dataset-catalogue/data/neuroimaging_genetics.json)",
    )
    args = parser.parse_args()

    out_dir = args.out_dir or (Path("plots") / str(args.year))
    out_dir.mkdir(parents=True, exist_ok=True)

    log.info("=== Step 8: Generating figures ===")
    df = load_df(args.xlsx)
    keyword_log = args.keyword_log_csv
    if keyword_log is None:
        candidate = args.xlsx.parent / "keyword_scan_log.csv"
        keyword_log = candidate if candidate.exists() else None
    df = augment_from_keyword_scan_log(df, keyword_log)

    sex_keyword_log = args.sex_keyword_log_csv
    if sex_keyword_log is None:
        candidate = args.xlsx.parent / "sex_keyword_scan_log.csv"
        sex_keyword_log = candidate if candidate.exists() else None
    df = augment_from_sex_keyword_scan_log(df, sex_keyword_log)

    dataset_log = args.dataset_log_csv
    if dataset_log is None:
        candidate = args.xlsx.parent / "dataset_scan_log.csv"
        dataset_log = candidate if candidate.exists() else None
    df = augment_from_dataset_scan_log(df, dataset_log)

    dataset_json = args.dataset_json
    if dataset_json is None:
        candidate = default_dataset_json_path()
        dataset_json = candidate if candidate.exists() else None

    author_gender_log = args.author_gender_log_csv
    if author_gender_log is None:
        candidate = args.xlsx.parent / "author_gender_log.csv"
        author_gender_log = candidate if candidate.exists() else None
    if df.empty:
        log.error("No data loaded — aborting.")
        return

    fig_sharing_over_time(df, args.year, out_dir)
    fig_sex_analysis_overall(df, args.year, out_dir)
    fig_top_sex_keywords(df, args.year, out_dir)
    fig_country_sharing_rate(df, args.year, out_dir)
    fig_hosting_platforms(df, args.year, out_dir)
    fig_github_link_rate(df, args.year, out_dir)
    fig_dataset_mentions(
        df,
        year=args.year,
        out_dir=out_dir,
        dataset_json=dataset_json,
        denom="matched",
        out_name="fig13_dataset_proportions_dataset_found_papers.png",
        title="Dataset Mentions (Denominator: Papers With ≥1 Dataset Mention)",
    )

    # Figures shown on the website, in both of its themes
    for theme in ("light", "dark"):
        use_theme(theme)
        fig_sex_aware_level_distribution(df, args.year, out_dir)
        fig_country_distribution(df, args.year, out_dir)
        fig_author_gender_distribution(author_gender_log, args.year, out_dir)
        fig_study_type_levels(df, args.year, out_dir)
        fig_study_type_topics(df, args.year, out_dir)
        fig_dataset_mentions(
            df,
            year=args.year,
            out_dir=out_dir,
            dataset_json=dataset_json,
            denom="all",
            out_name="fig12_dataset_proportions_all_papers.png",
            title="Dataset Mentions (Denominator: All Papers)",
        )

    log.info(f"\nAll figures saved to: {out_dir}")
    log.info("=== Step 8 complete ===")


if __name__ == "__main__":
    main()
