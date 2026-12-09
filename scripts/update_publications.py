"""Add new papers by Tushar Jogi from OpenAlex to publications.json.

Runs weekly from .github/workflows/update-publications.yml. It only adds
works that are not on the site yet (matched by DOI, arXiv id or title) and
never changes or removes existing entries, so hand edits are kept.

Usage: python scripts/update_publications.py [--from-file sample.json]
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

AUTHOR = "A5039324835"  # OpenAlex id, linked to ORCID 0000-0003-2631-4908
ME = "Jogi"
DATA = Path(__file__).resolve().parent.parent / "publications.json"
URL = (
    "https://api.openalex.org/works?filter=author.id:" + AUTHOR +
    "&per-page=200&sort=publication_year:desc"
    "&select=title,publication_year,doi,type,primary_location,authorships,ids"
    "&mailto=tushar-jogi@users.noreply.github.com"
)
SKIP_TYPES = {"paratext", "dataset", "erratum", "retraction", "peer-review", "editorial", "letter"}

# Theme guessed from the title; first match wins.
THEMES = [
    ("h", r"hydrogen|embrittlement"),
    ("data", r"ontolog|workflow|knowledge|data management|\bllm\b|machine-readable|fair data"),
    ("fe", r"ferroelectric|ferroelastic|domain switching|bifeo|batio|piezo"),
    ("dd", r"dislocation|creep|plasticit|slip"),
    ("pf", r"phase-field|phase field|microstructur|precipitat|dendrit|microelastic|transformation|bainit"),
]


def norm(title):
    t = (title or "").lower().replace("modelling", "modeling")
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"[^a-z0-9]", "", t)


def doi_of(w):
    d = (w.get("doi") or "").lower()
    return d.replace("https://doi.org/", "") or None


def arxiv_of(doi):
    m = re.match(r"10\.48550/arxiv\.(.+)", doi or "")
    return m.group(1) if m else None


def initials(name):
    parts = name.replace(".", " ").split()
    if len(parts) < 2:
        return name
    first = " ".join(p[0] + "." for p in parts[:-1])
    return f"{first} {parts[-1]}"


def authors(w):
    names = [initials(a["author"]["display_name"]) for a in w.get("authorships", [])]
    if len(names) > 8:
        mine = next((n for n in names if ME in n), None)
        head = names[:3]
        tail = [mine] if mine and mine not in head else []
        return ", ".join(head + ["…"] + tail + ["…", names[-1]])
    return ", ".join(names)


def venue(w, doi):
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name")
    ax = arxiv_of(doi)
    if ax:
        return f"arXiv preprint {ax}"
    return src or "Preprint"


def theme(title):
    t = title.lower()
    for key, pat in THEMES:
        if re.search(pat, t):
            return key
    return "pf"


def main():
    if "--from-file" in sys.argv:
        works = json.loads(Path(sys.argv[sys.argv.index("--from-file") + 1]).read_text())["results"]
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            works = json.load(r)["results"]

    data = json.loads(DATA.read_text(encoding="utf-8"))
    items = data["items"]
    ignore = {i.lower() for i in data.get("ignore", [])}

    seen_doi, seen_title = set(), set()
    for it in items:
        if it.get("d"):
            seen_doi.add(it["d"].lower())
        if it.get("arxiv"):
            seen_doi.add(f"10.48550/arxiv.{it['arxiv']}".lower())
        seen_title.add(norm(it["t"]))

    added = []
    for w in works:
        title = (w.get("title") or "").strip()
        doi = doi_of(w)
        if not title or w.get("type") in SKIP_TYPES:
            continue
        if (doi and doi in ignore) or title.lower() in ignore:
            continue
        if (doi and doi in seen_doi) or norm(title) in seen_title:
            continue
        ax = arxiv_of(doi)
        is_pre = w.get("type") == "preprint" or bool(ax) or (doi or "").startswith("10.2139/ssrn")
        entry = {
            "y": w.get("publication_year"),
            "t": re.sub(r"<[^>]+>", "", title),
            "a": authors(w),
            "v": venue(w, doi),
            "k": theme(title),
            "auto": 1,
        }
        if ax:
            entry["arxiv"] = ax
            entry["u"] = f"https://arxiv.org/abs/{ax}"
        elif doi:
            entry["d"] = doi
        if is_pre:
            entry["pre"] = 1
        items.append(entry)
        added.append(entry["t"])
        if doi:
            seen_doi.add(doi)
        seen_title.add(norm(title))

    if added:
        items.sort(key=lambda x: -(x.get("y") or 0))
        DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Added {len(added)} new work(s)")
    for t in added:
        print(" -", t)


if __name__ == "__main__":
    main()
