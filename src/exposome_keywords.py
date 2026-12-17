"""Exposome keyword list, organised by the four domains of the exposome figure
(Vermeulen et al. 2020, Science, doi:10.1126/science.aay3164).

Each entry: (domain, item as written in the figure, tier, search pattern)
  tier "strict" = rarely appears unless the paper is about exposures
  tier "broad"  = also commonly used as a covariate or background word
Items marked "(added)" are not in the figure. Patterns are case-insensitive regular
expressions matched on whole words. To move a term between the two scripts, change
its tier here; both scripts read this file.
"""

TERMS = [
 # ---------------- Framework: the exposome is named, or an exposomics design is used
 ("Framework", "Exposome named", "strict", r"exposom\w*|exposure[- ]wide|environment[- ]wide association|envirome\w*|totality of (?:\w+ ){0,3}exposures?"),
 ("Framework", "Exposomics methods", "strict", r"weighted quantile sum|quantile g[- ]?computation|bayesian kernel machine|multi-?pollutant|(?:exposure|chemical|pollutant) mixtures?|mixtures? of (?:\w+ ){0,3}(?:exposures|chemicals|pollutants)|land[- ]use regression|polyexposur\w*|exposure biomonitoring|human biomonitoring"),

 # ---------------- Ecosystems
 ("Ecosystems", "Food outlets, alcohol outlets", "strict", r"(?:food|alcohol|liquor|fast[- ]food) (?:outlets?|stores?)|food (?:environment|deserts?|swamps?)"),
 ("Ecosystems", "Built environment and urban land uses", "strict", r"built environment|urban environment|(?:urban )?land[- ]uses?|street connectivity|urbanicity|urbani[sz]ation|residential environment"),
 ("Ecosystems", "Population density", "strict", r"population density|residential density"),
 ("Ecosystems", "Walkability", "strict", r"walkab\w*"),
 ("Ecosystems", "Green/blue space", "strict", r"green[- ]?spaces?|greenness|greenery|blue[- ]?spaces?|NDVI|normali[sz]ed difference vegetation index|tree canopy|residential green"),

 # ---------------- Physical-Chemical
 ("Physical-Chemical", "Temperature/humidity", "strict", r"(?:ambient|outdoor|air|environmental|seasonal) temperatures?|relative humidity|heat ?waves?|extreme (?:heat|cold|temperatures?)|heat exposure|climate change"),
 ("Physical-Chemical", "Electromagnetic fields", "strict", r"electromagnetic fields?|extremely low[- ]frequency|ELF-EMF|RF-EMF|power lines?"),
 ("Physical-Chemical", "Ambient light", "strict", r"light at night|light pollution|ambient light|night-?time light"),
 ("Physical-Chemical", "Odor and noise", "strict", r"(?:traffic|road|railway|aircraft|transportation|environmental|ambient|residential|occupational|community)(?:[- ]related)? noise|noise (?:pollution|exposure|annoyance)|odou?r (?:pollution|annoyance|nuisance)"),
 ("Physical-Chemical", "Point, line sources (factories, ports)", "strict", r"point sources?|industrial (?:emissions?|pollution|sites?|facilit\w+)|power plants?|(?:distance|proximity) to (?:\w+ ){0,2}(?:roads?|roadways?|highways?|ports?|factor(?:y|ies))|traffic[- ]related"),
 ("Physical-Chemical", "Outdoor and indoor air pollution", "strict", r"air pollut\w*|air quality|particulate matter|PM ?2\.5|PM ?10|PM ?0\.1|ultrafine particles?|nitrogen (?:dioxide|oxides)|NO2|NOx|ozone|sul(?:f|ph)ur dioxide|black carbon|diesel exhaust|wildfire smoke|biomass (?:burning|fuels?)|cooking fuels?"),
 ("Physical-Chemical", "Agricultural activities, livestock", "strict", r"livestock|agricultural (?:activit\w+|exposures?|work(?:ers?)?|land)|farm(?:ers?|ing|work\w*)"),
 ("Physical-Chemical", "Pollen/mold/fungus", "strict", r"pollen|mou?ld exposure|indoor mou?ld|mycotoxins?|fungal (?:exposures?|spores?)|aeroallergens?"),
 ("Physical-Chemical", "Pesticides", "strict", r"pesticid\w*|herbicid\w*|insecticid\w*|fungicid\w*|organophosph(?:ate|orus) (?:pesticid\w*|exposure\w*|compounds?|poisoning)|organochlorines?|glyphosate|paraquat|chlorpyrifos|DDT|DDE"),
 ("Physical-Chemical", "Fragrance products", "strict", r"fragrances?|personal care products?|synthetic musks?"),
 ("Physical-Chemical", "Flame retardants (PBDEs)", "strict", r"flame retardants?|PBDEs?|polybrominated diphenyl ethers?"),
 ("Physical-Chemical", "Persistent organic pollutants", "strict", r"persistent organic pollutants?|polychlorinated biphenyls?|PCBs|dioxins?|PFAS|PFOA|PFOS|per- and polyfluoroalkyl|perfluoro(?:alkyl|octan)\w*|polycyclic aromatic hydrocarbons?"),
 ("Physical-Chemical", "Plastic and plasticizers", "strict", r"plastici[sz]ers?|phthalates?|bisphenols?|bisphenol[- ]A|BPA|microplastics?|nanoplastics?"),
 ("Physical-Chemical", "Food contaminants", "strict", r"food contamina\w*|dietary contaminants?|contaminated food|acrylamide|food additives?"),
 ("Physical-Chemical", "Soil contaminants", "strict", r"soil (?:contamina\w*|pollut\w*)|contaminated soils?"),
 ("Physical-Chemical", "Drinking/ground/surface water contamination", "strict", r"water (?:contamina\w*|pollut\w*|quality)|contaminated (?:drinking |ground|surface )?water|ground-?water|surface water"),
 ("Physical-Chemical", "Occupational exposures", "strict", r"occupational (?:\w+ )?(?:exposures?|hazards?)|workplace exposures?|occupationally exposed|organic solvents?|welding fumes?"),
 ("Physical-Chemical", "Metals and generic pollutants (added)", "strict", r"heavy metals?|toxic metals?|metalloids?|cadmium|arsenic|methylmercury|(?:lead|mercury|manganese|alumini?um) (?:exposure|poisoning|toxicity)|blood lead|pollutants?|(?:neuro)?toxicants?|endocrine[- ]disrupt\w*|environmental (?:contaminants?|toxins?|chemicals?)"),
 ("Physical-Chemical", "Generic environmental wording (added)", "broad", r"environmental (?:exposures?|factors?|risk factors?|influences?)|xenobiotics?"),

 # ---------------- Social
 ("Social", "Inequality (area level)", "strict", r"(?:income|social|wealth|structural) inequalit\w*|neighbou?rhood(?:[- ]level)? (?:disadvantage|deprivation|socio\w*|SES|poverty|environment|characteristics|vulnerabilit\w*)|environmental (?:in)?justice|structural racism"),
 ("Social", "Social capital", "strict", r"social capital|social cohesion|neighbou?rhood cohesion"),
 ("Social", "Cultural norms", "strict", r"cultural norms?|social norms?"),
 ("Social", "Cultural capital", "strict", r"cultural capital"),
 ("Social", "Household income", "broad", r"(?:household|family|personal|annual) income|income (?:level|group|categor\w+)|low[- ]income|socio-?economic (?:status|position|factors?)|SES|poverty|financial (?:strain|hardship)|food insecurity"),
 ("Social", "Inequality (deprivation indices, general)", "broad", r"area deprivation|(?:townsend )?deprivation (?:ind(?:ex|ices)|scores?)|inequalit\w*|inequit\w*|(?:health|racial|ethnic) disparit\w*|social determinants? of health"),
 ("Social", "Social networks", "broad", r"social (?:networks?|isolation|support|engagement|participation|contacts?|interactions?|activit\w+)|loneliness|living alone"),
 ("Social", "Psychological and mental stress", "broad", r"(?:psychological|psychosocial|mental|perceived|chronic|life|early[- ]life) stress(?:ors?)?|stressful life events?|childhood (?:adversit\w+|trauma)|adverse childhood experiences?"),

 # ---------------- Lifestyle
 ("Lifestyle", "Physical activity", "broad", r"physical(?:ly)? (?:in)?activ\w+|exercise|sedentary"),
 ("Lifestyle", "Sleep behavior", "broad", r"sleep (?:behaviou?rs?(?! disorders?)|quality|duration|habits?|patterns?|disturbances?|disorders?|apn(?:o)?ea|fragmentation)|insomnia"),
 ("Lifestyle", "Diet", "broad", r"diets?|dietary|nutrition\w*|food intake"),
 ("Lifestyle", "Drug use", "broad", r"(?:illicit |recreational )?drug (?:use|abuse|misuse)|substance (?:use|abuse|misuse)|cannabis|opioid use"),
 ("Lifestyle", "Smoking", "broad", r"smok(?:ing|ers?|ed)|tobacco|cigarettes?|pack[- ]years"),
 ("Lifestyle", "Alcohol use", "broad", r"alcohol(?! (?:outlets?|dehydrogenase))|drinking (?:status|habits?)|drinkers?"),
 ("Lifestyle", "Lifestyle (generic, added)", "broad", r"lifestyles?|health behaviou?rs?|modifiable (?:\w+ )?risk factors?"),
]


# =============================================================================
# Shared code used by explore_strict.py, explore_broad.py and count_study_types.py
# =============================================================================
import csv, html, re, sys, unicodedata
from pathlib import Path

MIN_HITS = 3        # mentions needed to count an item (change with --min-hits)
MIN_WORDS = 80      # shorter texts are reported as "unreadable", not as "none"
FRONT_CHARS = 3500  # start of the paper, taken as title + abstract when no "Abstract" heading is found

COVARIATE_CUE = re.compile(
    r"\badjust(?:ed|ing|ment|ments)?\b|\bcovariates?\b|\bconfound\w*|\bcontroll(?:ed|ing) for\b"
    r"|\bmatched (?:for|on|by)\b|\bbaseline characteristics\b|\bregress(?:ed|ing) out\b", re.I)

def compile_terms(tiers):
    return [(d, i, t, re.compile(r"(?<![A-Za-z0-9])(?:" + p + r")(?![A-Za-z0-9])", re.I))
            for d, i, t, p in TERMS if t in tiers]

def clean(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub("[\u2010\u2011\u2012\u2013\u2212]", "-", text).replace("\u00ad", "")
    return re.sub(r"(?<=[a-z])-[ \t]*\n\s*(?=[a-z])", "", text)   # re-join words split across lines

def strip_references(text):
    """Cut everything after the last 'References' heading. Returns (text, found?)."""
    hits = [m.start() for m in re.finditer(
        r"\n[ \t#*\d.]*(?:references|bibliography|literature cited|works cited)[ \t:*]*\n", text, re.I)]
    hits = [h for h in hits if h > 0.4 * len(text)]
    return (text[:hits[-1]], True) if hits else (text, False)

# Alzheimer's & Dementia layout: a letter-spaced article type ("R E S E A R C H A R T I C L E"), the
# title, then authors, affiliations, correspondence and funding, and only then the abstract.
TITLE = re.compile(r"(?:^|\n)(?:[A-Z] ){3,}[A-Z&][^\n]*\n\s*\n(.+?)\n\s*\n", re.S)
ABSTRACT = re.compile(r"\n[ \t]*abstract[ \t]*\n", re.I)
FIRST_SECTION = re.compile(r"\n\s*1[\s.|]+(?=[A-Z]{5,})")          # "1 INTRODUCTION", "1 BACKGROUND"
MAX_FRONT = 7000

def front_first(text):
    """Return (text, front): the text with title, abstract, keywords and highlights moved to the
    start, and their length in characters. Affiliations and funding, which come before the
    abstract, are left out of the front part so that "Center for Genomics" is not a topic.
    Without an "Abstract" heading (letters, .csv input), the front is the first FRONT_CHARS."""
    title = TITLE.search(text[:6000])
    abstract = ABSTRACT.search(text[:len(text) // 2])
    if not abstract:
        return flatten(text), FRONT_CHARS
    end = FIRST_SECTION.search(text, abstract.end())
    stop = min(end.start() if end else len(text), abstract.end() + MAX_FRONT)
    front = flatten((title.group(1) if title else "") + " . " + text[abstract.end():stop])
    rest = text[:title.start(1)] + text[title.end(1):abstract.start()] if title else text[:abstract.start()]
    return front + " . " + flatten(rest + text[stop:]), len(front)

def flatten(text):
    """Turn line breaks into spaces, so phrases split across two lines are still found."""
    return re.sub(r"\s+", " ", text)

def _pdf(path):
    try:   # keeps headings on their own line and words apart; installed with this repository
        from pdfminer.high_level import extract_text
        return extract_text(str(path)) or ""
    except ImportError:
        pass
    try:
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    except ImportError:
        pass
    try:
        import fitz
        with fitz.open(str(path)) as doc:
            return "\n".join(p.get_text() for p in doc)
    except ImportError:
        sys.exit("To read PDFs, first run:  pip install pdfminer.six")

def _markup(path):
    t = path.read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"(?is)<(script|style|ref-list)\b.*?</\1>", " ", t)
    t = re.sub(r"(?i)</(p|title|h\d|div|sec|abstract)>", "\n", t)
    return html.unescape(re.sub(r"(?s)<[^>]+>", " ", t))

def read_papers(source):
    """Yield (id, text). source = a folder (pdf, txt, md, xml, html), one such file, or a .csv."""
    src = Path(source).expanduser()
    if not src.exists():
        sys.exit(f"Not found: {src}")
    if src.suffix.lower() == ".csv":
        csv.field_size_limit(10**9)
        with open(src, encoding="utf-8-sig", newline="") as fh:
            for n, row in enumerate(csv.DictReader(fh), 1):
                low = {(k or "").strip().lower(): (v or "") for k, v in row.items() if not isinstance(v, list)}
                pid = next((low[k] for k in ("id", "pmid", "pmcid", "doi", "title") if low.get(k)), f"row {n}")
                parts = [low.get(k, "") for k in ("title", "abstract", "full_text", "fulltext", "text", "body")]
                yield pid, "\n".join(x for x in parts if x)
        return
    files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
    for f in files:
        ext = f.suffix.lower()
        if any("backup" in part for part in f.relative_to(src).parts[:-1]):   # second copy of the PDFs
            continue
        if ext not in (".pdf", ".txt", ".md", ".xml", ".nxml", ".html", ".htm"):
            continue
        name = f.name if src.is_file() else str(f.relative_to(src))
        try:
            text = _pdf(f) if ext == ".pdf" else _markup(f) if ext in (".xml", ".nxml", ".html", ".htm") \
                else f.read_text(encoding="utf-8", errors="replace")
        except Exception as err:
            print(f"  could not read {name}: {err}", file=sys.stderr)
            text = ""
        yield name, text

def scan(text, terms, front_chars=FRONT_CHARS):
    """Return one dict per matched item: counts, role and an example sentence."""
    out = []
    for dom, item, tier, rx in terms:
        ms = list(rx.finditer(text))
        if not ms:
            continue
        cov, example = 0, ""
        for m in ms:
            lo, hi = max(0, m.start() - 300), min(len(text), m.end() + 300)   # sentence, at most 300 characters each way
            left = text.rfind(". ", lo, m.start())
            right = text.find(". ", m.end(), hi)
            sent = text[left + 2 if left >= 0 else lo:right + 1 if right >= 0 else hi].strip()
            cov += bool(COVARIATE_CUE.search(sent))
            example = example or sent[:300]
        front = sum(m.start() < front_chars for m in ms)
        if len(ms) >= MIN_HITS and front >= 2:
            role = "likely main topic"
        elif cov:
            role = "likely covariate"
        elif len(ms) >= MIN_HITS:
            role = "discussed"
        else:
            role = "passing mention"
        words = sorted({" ".join(m.group(0).lower().split()) for m in ms})
        out.append(dict(domain=dom, item=item, tier=tier, mentions=len(ms), in_title_abstract=front,
                        in_covariate_sentence=cov, role=role, words="; ".join(words), example=example))
    return out

def strict_label(found):
    """Label from strict terms only."""
    s = [r for r in found if r["tier"] == "strict"]
    solid = [r for r in s if r["mentions"] >= MIN_HITS]
    if any(r["item"] == "Exposome named" for r in solid):
        return "exposome named"
    items = [r for r in solid if r["domain"] != "Framework"]
    if len(items) >= 2:
        return "several exposures"
    if len(items) == 1:
        return "one exposure"
    return "passing mention only" if s else "none"

def write_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fields)
        w.writeheader()
        w.writerows(rows)

DOMAINS = ["Framework", "Ecosystems", "Physical-Chemical", "Social", "Lifestyle"]
HIT_FIELDS = ["paper", "domain", "item", "tier", "mentions", "in_title_abstract",
              "in_covariate_sentence", "role", "words", "example"]

def run(source, out, tiers, label, extra_fields=(), min_hits=MIN_HITS):
    """Scan every paper, write <out>_papers.csv and <out>_hits.csv, print a summary."""
    global MIN_HITS
    MIN_HITS = min_hits
    terms, papers, hits = compile_terms(tiers), [], []
    for pid, raw in read_papers(source):
        text, refs = strip_references(clean(raw))
        text, front_chars = front_first(text)
        words = len(text.split())
        found = scan(text, terms, front_chars) if words >= MIN_WORDS else []
        row = {"paper": pid, "words": words, "references_removed": "yes" if refs else "not found"}
        row.update(label(found) if words >= MIN_WORDS else {"label": "unreadable"})
        row.update({d: sum(r["mentions"] for r in found if r["domain"] == d) for d in DOMAINS})
        papers.append(row)
        hits += [dict(paper=pid, **r) for r in found]
    if not papers:
        sys.exit("No papers found (expected pdf, txt, md, xml, html files or a .csv).")
    write_csv(f"{out}_papers.csv", papers, ["paper", "label", *extra_fields, *DOMAINS, "words", "references_removed"])
    write_csv(f"{out}_hits.csv", hits, HIT_FIELDS)
    print(f"\n{len(papers)} papers")
    for lab in sorted({p["label"] for p in papers}):
        print(f"  {sum(p['label'] == lab for p in papers):5}  {lab}")
    print("\nPapers per item (at least one mention)")
    for d, i, t, _ in terms:
        n = len({h["paper"] for h in hits if h["item"] == i and h["domain"] == d})
        if n:
            print(f"  {n:5}  {d}: {i}")
    print(f"\nWrote {out}_papers.csv and {out}_hits.csv")

