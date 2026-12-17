"""Script 2 - BROAD. The strict words plus words that are also used as covariates
(all Lifestyle items, and income, deprivation indices, social networks and stress).

    python explore_broad.py PAPERS [--out broad] [--min-hits 3]

PAPERS is a folder of pdf/txt/md/xml/html files, or a .csv with title, abstract and/or
full_text columns. Keep exposome_keywords.py in the same folder as this script.

Each covariate-type item gets a role, from where and how it is mentioned:
  likely main topic  3+ mentions, at least 2 of them in the title/abstract
  likely covariate   mentioned in a sentence about adjustment, covariates or confounders
  discussed          3+ mentions, neither of the above
  passing mention    1-2 mentions

Labels: the strict label when the strict words already decide it; otherwise
  lifestyle/social focus | covariate only | background only | none
"""
import argparse
from exposome_keywords import run, strict_label

def label(found):
    strict = strict_label(found)
    broad = [r for r in found if r["tier"] == "broad"]
    main = [r["item"] for r in broad if r["role"] == "likely main topic"]
    cov = [r["item"] for r in broad if r["role"] == "likely covariate"]
    if strict in ("exposome named", "several exposures", "one exposure"):
        lab = strict
    elif main:
        lab = "lifestyle/social focus"
    elif cov:
        lab = "covariate only"
    else:
        lab = "background only" if found else "none"
    return {"label": lab, "strict_label": strict,
            "main_topic_items": "; ".join(main), "covariate_items": "; ".join(cov)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("papers")
    ap.add_argument("--out", default="broad", help="prefix of the two output files")
    ap.add_argument("--min-hits", type=int, default=3,
                    help="mentions needed to count an item (3 for full texts; use 1 for abstracts)")
    a = ap.parse_args()
    run(a.papers, a.out, ("strict", "broad"), label,
        ("strict_label", "main_topic_items", "covariate_items"), min_hits=a.min_hits)
