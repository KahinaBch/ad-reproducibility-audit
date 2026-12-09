"""
sharing_rules.py
----------------
Shared rules for flagging papers as code/data sharing *candidates* from the
Step 3 keyword scan. Used by Steps 7 (run_ad_analysis.py), 8 (plot_ad_results.py)
and the manual review sheet (prepare_sharing_review.py).

A paper is a candidate only on specific evidence:
- code: a repository link, or an explicit code statement / code-hosting name
- data: a data-repository name (Zenodo, OSF, Figshare, Dryad, Dataverse) or link

Generic method words (script, pipeline, workflow, repository, reproducible…)
are NOT evidence of sharing: they describe methods and are still reported as
"keyword matches", but they no longer mark a paper as sharing code.

Candidates are confirmed or rejected by hand in the workbook (Step 5); a
Yes/No typed in "Shared code?" / "Shared data?" always wins over these rules.
"""

CODE_EVIDENCE_KEYWORDS = {
    "code available", "code availability", "source code", "open code", "code sharing",
    "supplementary code", "github", "gitlab", "bitbucket",
}
DATA_EVIDENCE_KEYWORDS = {"zenodo", "osf", "figshare", "dryad", "dataverse"}
DATA_HOSTS = ("zenodo", "osf.io", "figshare", "datadryad", "dataverse")


def split_keywords(value) -> set[str]:
    """'github; pipeline' -> {'github', 'pipeline'} (lowercase, 'none' dropped)."""
    s = "" if value is None else str(value)
    return {t.strip().lower() for t in s.split(";") if t.strip() and t.strip().lower() not in {"none", "nan"}}


def looks_like_repo_link(value) -> bool:
    s = "" if value is None else str(value).strip().lower()
    if not s or s in {"none", "nan"}:
        return False
    return s.startswith("http") or any(h in s for h in ("github.com", "gitlab.com", "bitbucket.org", "osf.io", "zenodo"))


def is_code_candidate(keywords, repo_link) -> bool:
    return bool(split_keywords(keywords) & CODE_EVIDENCE_KEYWORDS) or looks_like_repo_link(repo_link)


def is_data_candidate(keywords, repo_link) -> bool:
    link = "" if repo_link is None else str(repo_link).lower()
    return bool(split_keywords(keywords) & DATA_EVIDENCE_KEYWORDS) or any(h in link for h in DATA_HOSTS)
