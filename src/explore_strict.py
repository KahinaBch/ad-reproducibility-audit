"""Script 1 - STRICT. Only words that rarely appear unless a paper is about exposures.

    python explore_strict.py PAPERS [--out strict] [--min-hits 3]

PAPERS is a folder of pdf/txt/md/xml/html files, or a .csv with title, abstract and/or
full_text columns. Keep exposome_keywords.py in the same folder as this script.

Labels: exposome named | several exposures | one exposure | passing mention only | none
"""
import argparse
from exposome_keywords import run, strict_label

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("papers")
    ap.add_argument("--out", default="strict", help="prefix of the two output files")
    ap.add_argument("--min-hits", type=int, default=3,
                    help="mentions needed to count an item (3 for full texts; use 1 for abstracts)")
    a = ap.parse_args()
    run(a.papers, a.out, ("strict",), lambda found: {"label": strict_label(found)},
        min_hits=a.min_hits)
