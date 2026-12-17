"""Count how many papers focus on MRI, PET, fluid biomarkers, genetics and the exposome.

    python count_study_types.py PAPERS [--out types]

PAPERS is a folder of pdf/txt/md/xml/html files, or a .csv with title, abstract and/or
full_text columns. Keep exposome_keywords.py in the same folder as this script.

Each paper gets one level per study type, so a paper can focus on several types:
  focus          enough mentions in the whole paper AND in the title/abstract (see FOCUS)
  used/discussed 10+ mentions, but not a focus
  brief mention  1-9 mentions
  none           no mention

"Strong" words point to the study type itself. "Weak" words (APOE, autosomal-dominant cohorts,
lifestyle) often only describe or adjust for participants, so they need many more
mentions in the title/abstract.

The exposome is ONE study type, as in the figure (Ecosystems, Physical-Chemical, Social,
Lifestyle). It is searched with two word lists, because lifestyle and some social words are
often only covariates and need a higher bar. A paper that passes either list counts once:
  Exposome: specific words          e.g. air pollution, pesticides, green space, "exposome"
  Exposome: lifestyle/social words  e.g. diet, sleep, smoking, income, social networks

To add a study type: add its words to WORDS and its thresholds to FOCUS.

The pipeline runs the same classification through scan_study_types_update_workbook.py (Step 4c).
"""
import argparse, re, sys
from collections import Counter
from itertools import combinations
from exposome_keywords import TERMS, MIN_WORDS, read_papers, clean, strip_references, front_first, write_csv

SPECIFIC, LIFESTYLE = "Exposome: specific words", "Exposome: lifestyle/social words"

# study type -> list of (subtype, strength, search pattern)
WORDS = {
 "MRI": [
  ("Structural MRI", "strong", r"structural (?:MRI|magnetic resonance)|sMRI|T1[- ]?w(?:eighted)?|MPRAGE|cortical (?:thickness|thinning)|(?:gr[ae]y matter|hippocampal|brain|cortical|ventricular|regional) (?:volumes?|volumetr\w+|atrophy)|voxel[- ]based morphometry|FreeSurfer"),
  ("White matter lesions, vascular MRI", "strong", r"white matter (?:hyperintensit\w+|lesions?)|WMHs?|FLAIR|(?:cerebral )?microbleeds?|lacunes?|(?:enlarged|MRI-visible) perivascular spaces?"),
  ("Diffusion MRI", "strong", r"diffusion[- ](?:weighted|tensor)(?: imaging)?|diffusion (?:MRI|imaging)|dMRI|DTI|DWI|NODDI|fractional anisotropy|mean diffusivity|tractography|free[- ]water imaging"),
  ("Functional MRI", "strong", r"functional (?:MRI|magnetic resonance)|(?:rs-?)?fMRI|resting[- ]state (?:functional|networks?|connectivity)|BOLD signal"),
  ("Perfusion, iron and other MRI", "strong", r"arterial spin labell?ing|quantitative susceptibility mapping|QSM|susceptibility[- ]weighted|magnetic resonance spectroscopy|neuromelanin(?:-sensitive)?|quantitative MRI"),
  ("MRI (general)", "strong", r"MRIs?|magnetic resonance imag\w+|MR imag\w+|MR scans?"),
 ],
 # (?-i:...) keeps short names case-sensitive, e.g. PET but not "pet"
 "PET": [
  ("Amyloid PET", "strong", r"(?:amyloid(?:[- ](?:beta|\u03b2))?|A ?[\u03b2b])[- ]?(?-i:PET)|(?-i:PiB)|pittsburgh compound[- ]?B|florbetapir|florbetaben|flutemetamol|NAV-?4694|AV-?45|centiloids?"),
  ("Tau PET", "strong", r"tau[- ]?(?-i:PET)|flortaucipir|florzolotau|MK-?6240|PI-?2620|RO-?948|AV-?1451|(?-i:GTP1)"),
  ("FDG-PET", "strong", r"(?:18F-?)?(?-i:FDG)(?:[- ]PET)?|fluorodeoxyglucose"),
  ("Synaptic, inflammation and other PET", "strong", r"UCB-?J|(?:SV2A|TSPO|synaptic|microglial?|dopamin\w+)[- ](?-i:PET)|PK-?11195|SynVesT-?1|DPA-?714"),
  ("PET (general)", "strong", r"(?-i:PET)|positron emission tomograph\w*"),
 ],
 # Only wording tied to blood or CSF: GFAP or phosphorylated tau alone are often tissue staining
 "Fluid biomarkers": [
  ("Blood biomarkers", "strong", r"(?:plasma|serum|blood)(?:[- ]based)? (?:AD |Alzheimer\w*(?:['\u2019]s)? (?:disease )?)?(?:(?:bio)?markers?|p-?tau\w*|phosphorylated tau\w*|phospho-?tau\w*|t-?tau|total tau|tau|A ?[\u03b2b]\w*|amyloid\w*|NfL|neurofilament\w*|GFAP|glial fibrillary\w*|proteom\w*|proteins?|metabolom\w*|lipidom\w*|samples?|levels?|concentrations?)|circulating (?:proteins?|proteom\w*|(?:bio)?markers?)|fluid (?:AD )?(?:bio)?markers?|(?-i:BBMs?)"),
  ("CSF biomarkers", "strong", r"(?:CSF|cerebrospinal fluid) (?:AD |Alzheimer\w*(?:['\u2019]s)? (?:disease )?)?(?:(?:bio)?markers?|p-?tau\w*|phosphorylated tau\w*|phospho-?tau\w*|t-?tau|total tau|tau|A ?[\u03b2b]\w*|amyloid\w*|NfL|neurofilament\w*|GFAP|glial fibrillary\w*|neurogranin|proteom\w*|proteins?|samples?|levels?|concentrations?)|lumbar punctures?"),
  ("p-tau (181, 217, 231...)", "strong", r"p-?tau[- ]?(?:181|199|202|205|212|217|231|235)|(?:phosphorylated|phospho)-?[- ]?tau[- ]?(?:at (?:threonine|position) ?)?(?:181|205|217|231)"),
  ("A\u03b242/40 ratio", "strong", r"A ?[\u03b2b](?:1-)?42 ?/ ?(?:A ?[\u03b2b])?(?:1-)?40|A ?[\u03b2b]40/(?:A ?[\u03b2b])?42"),
  ("Neurofilament light", "strong", r"(?-i:NfL)|neurofilament light(?:[- ]chain)?"),
  ("Assays and proteomic platforms", "strong", r"Simoa|Lumipulse|Elecsys|NULISA\w*|SomaScan|SOMAmers?|Olink|single[- ]molecule array"),
 ],
 "Genetics": [
  ("Genome-wide association", "strong", r"genome[- ]wide|GWASs?|transcriptome[- ]wide association|TWASs?"),
  ("Polygenic scores", "strong", r"poly-?genic\w*|genetic risk scores?|PRSs?"),
  ("Variants and loci", "strong", r"single[- ]nucleotide (?:polymorphisms?|variants?)|SNPs?|SNVs?|(?:genetic|gene|rare|coding|missense|risk|pathogenic|loss-of-function) variants?|(?:risk|genetic|novel|susceptibility) loc(?:i|us)|linkage disequilibrium|polymorphisms?"),
  ("Genome/exome sequencing", "strong", r"whole[- ](?:genome|exome) sequencing|WGS|WES|exome[- ](?:wide|sequenc\w+)"),
  ("Heritability, genetic architecture", "strong", r"heritability|genetic (?:correlations?|covariance|architecture|associations?|liability|predisposition|susceptibility|ancestry)|fine[- ]mapp\w+|eQTLs?"),
  ("Mendelian randomization", "strong", r"mendelian randomi[sz]ation|genetic instruments?"),
  ("Familial/autosomal-dominant AD", "weak", r"autosomal[- ]dominant|mutation carriers?|familial Alzheimer\w*|(?:PSEN1|PSEN2|APP|MAPT|GRN|C9orf72) (?:mutations?|variants?|carriers?)|pathogenic mutations?"),
  ("APOE", "weak", r"APOE ?(?:\d|[\u03b5e]\d)?|apolipoprotein E|[\u03b5e]4 (?:alleles?|carriers?|status)"),
 ],
 # The two lists below come straight from exposome_keywords.py
 SPECIFIC: [(i, "strong", p) for d, i, t, p in TERMS if t == "strict"],
 LIFESTYLE: [(i, "weak", p) for d, i, t, p in TERMS if t == "broad" and d in ("Lifestyle", "Social")],
}

# study type -> thresholds for "focus" in a full text: (strong words, weak words),
# each as (mentions in the whole paper, mentions in the title/abstract)
FOCUS = {
 "MRI":              ((20, 2), None),
 "PET":              ((20, 2), None),
 "Fluid biomarkers": ((20, 2), None),
 "Genetics":         ((20, 2), (20, 8)),
 SPECIFIC:           ((5, 2), None),       # these words are rare elsewhere, so fewer are needed
 LIFESTYLE:          (None, (20, 4)),
}
MAIN = [k for k in WORDS if k not in (SPECIFIC, LIFESTYLE)] + ["Exposome"]   # the types that are counted
SHORT = 1000                   # texts with fewer words are treated as abstracts:
SHORT_STRONG, SHORT_WEAK = 3, 5   # mentions needed for "focus" there

def count(text, patterns):
    """Positions of all matches; words matched by two subtypes are counted once."""
    return {m.start() for rx in patterns for m in rx.finditer(text)}

def level(text, words, kind, rx, front_chars):
    short, focus, total = words < SHORT, False, set()
    for strength, need, short_need in (("strong", FOCUS[kind][0], SHORT_STRONG), ("weak", FOCUS[kind][1], SHORT_WEAK)):
        pos = count(text, [r for _, s, r in rx if s == strength])
        total |= pos
        if need and pos:
            front = sum(p < front_chars for p in pos)
            focus |= len(pos) >= short_need if short else (len(pos) >= need[0] and front >= need[1])
    n = len(total)
    return ("focus" if focus else "used/discussed" if n >= 10 else "brief mention" if n else "none"), n

def compile_words():
    return {k: [(i, s, re.compile(r"(?<![A-Za-z0-9])(?:" + p + r")(?![A-Za-z0-9])", re.I)) for i, s, p in v]
            for k, v in WORDS.items()}

def classify(raw, rx):
    """Levels and mentions per study type for one paper, plus the subtypes of its focus types
    ("subtypes": 3+ mentions; "main_topics": also 2+ of them in the title/abstract)."""
    text, _ = strip_references(clean(raw))
    text, front_chars = front_first(text)
    words = len(text.split())
    row = {"words": words, "subtypes": [], "main_topics": []}
    if words < MIN_WORDS:
        return {**row, "focus_types": "unreadable"}
    for k in WORDS:
        row[k], row[k + " mentions"] = level(text, words, k, rx[k], front_chars)
        if row[k] == "focus":
            row["subtypes"] += [(k, i) for i, _, r in rx[k] if len(r.findall(text)) >= 3]
    # one exposome level: focus if either list says so, otherwise from all mentions together
    n = row["Exposome mentions"] = row[SPECIFIC + " mentions"] + row[LIFESTYLE + " mentions"]
    row["Exposome"] = "focus" if "focus" in (row[SPECIFIC], row[LIFESTYLE]) else \
        "used/discussed" if n >= 10 else "brief mention" if n else "none"
    row["focus_types"] = " + ".join(k for k in MAIN if row[k] == "focus") or "none of these"
    for k in WORDS:
        if row["Exposome" if k in (SPECIFIC, LIFESTYLE) else k] == "focus":
            for i, _, r in rx[k]:
                pos = [m.start() for m in r.finditer(text)]
                if len(pos) >= 3 and sum(p < front_chars for p in pos) >= 2:
                    row["main_topics"].append((k, i))
    return row

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("papers")
    ap.add_argument("--out", default="types", help="prefix of the output files")
    a = ap.parse_args()
    rx = compile_words()
    papers, unreadable, sub = [], 0, Counter()
    for pid, raw in read_papers(a.papers):
        row = {"paper": pid, **classify(raw, rx)}
        sub.update(row.pop("subtypes"))
        row.pop("main_topics")
        unreadable += row["focus_types"] == "unreadable"
        papers.append(row)
    if not papers:
        sys.exit("No papers found (expected pdf, txt, md, xml, html files or a .csv).")

    read = [p for p in papers if p["focus_types"] != "unreadable"]
    SHOWN = MAIN + [SPECIFIC, LIFESTYLE]
    levels = ["focus", "used/discussed", "brief mention", "none"]
    summary = [{"study type": k, **{l: sum(p[k] == l for p in read) for l in levels}} for k in SHOWN]
    combos = Counter(p["focus_types"] for p in papers)
    write_csv(f"{a.out}_papers.csv", papers,
              ["paper", "focus_types", *SHOWN, *(k + " mentions" for k in SHOWN), "words"])
    write_csv(f"{a.out}_summary.csv", summary, ["study type", *levels])
    write_csv(f"{a.out}_combinations.csv", [{"focus": c, "papers": n} for c, n in combos.most_common()], ["focus", "papers"])
    write_csv(f"{a.out}_subtypes.csv", [{"study type": k, "subtype": i, "focus papers using it": sub[k, i]}
              for k in WORDS for i, _, _ in WORDS[k] if sub[k, i]], ["study type", "subtype", "focus papers using it"])

    print(f"\n{len(papers)} papers" + (f" ({unreadable} unreadable)" if unreadable else ""))
    print(f"\n{'Study type':34}{'focus':>7}{'used/discussed':>16}{'brief mention':>15}{'none':>7}")
    for s in summary:
        print(f"{('  ' if ': ' in s['study type'] else '') + s['study type']:34}{s['focus']:>7}{s['used/discussed']:>16}{s['brief mention']:>15}{s['none']:>7}")
    print("  (a paper can pass both exposome lists, so those two rows can add up to more than Exposome)")
    print("\nPapers focusing on two types")
    for x, y in combinations(MAIN, 2):
        n = sum(p[x] == p[y] == "focus" for p in read)
        if n:
            print(f"  {n:5}  {x} + {y}")
    print(f"\nWrote {a.out}_papers.csv, _summary.csv, _combinations.csv and _subtypes.csv")

if __name__ == "__main__":
    main()
