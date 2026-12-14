#!/usr/bin/env python3
"""Build the librarian's catalog: what is on the box and where.

Reads a running kiwix-serve's OPDS catalog (and optionally a folder of
documents) and writes:
  catalog.json  machine-readable, used by librarian.py to pick books
  CATALOG.md    short human/AI-readable list, injected into the system prompt

Usage:
  python3 build_catalog.py --kiwix http://127.0.0.1:8080 [--zim-dir DIR] [--docs DIR] [--out DIR]

Standard library only.
"""
import argparse
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

ATOM = "{http://www.w3.org/2005/Atom}"
HERE = os.path.dirname(os.path.abspath(__file__))
DOC_TYPES = (".txt", ".md", ".html", ".htm", ".pdf")

# What each kind of library is good for, matched on the start of the book name
# (or its category). Keywords help the librarian pick books for a question.
# Edit book_notes.json to add or override entries without touching code.
DEFAULT_NOTES = {
    "medlineplus": {
        "good_for": "symptoms, diseases, injuries and first aid, medicines, medical tests (US National Library of Medicine)",
        "keywords": "first aid injury wound burn bleeding fracture sprain bite sting poison symptom disease illness infection fever pain medicine drug dose treatment emergency child baby pregnancy heart breathing allergy rash",
    },
    "wikipedia_en_medicine": {
        "good_for": "in-depth medical encyclopedia articles: diseases, anatomy, drugs, treatments",
        "keywords": "disease illness infection symptom syndrome injury wound burn fracture poisoning bite sting drug medicine treatment anatomy virus bacteria parasite vitamin deficiency fever hypothermia dehydration shock",
    },
    "outdoors.stackexchange": {
        "good_for": "practical outdoor and wilderness skills Q&A: camping, hiking, water, fire, shelter, navigation, knots, wildlife, cold and heat",
        "keywords": "camping hiking backpacking tent shelter fire stove water purify filter navigation compass map knot rope wildlife bear snake insect cold hypothermia heat winter snow sleeping bag boots gear survival forage",
    },
    "cooking.stackexchange": {
        "good_for": "cooking and food Q&A: food safety, storage, preserving, substitutions, techniques",
        "keywords": "food cook cooking bake bread meat egg rice bean flour sugar salt oil storage store preserve canning can freeze freezer refrigerator spoil spoiled shelf life ferment dry smoke jerky safe safety bacteria botulism recipe substitute",
    },
    "zimgit-post-disaster": {
        "good_for": "post-disaster and appropriate-technology manuals: water, sanitation, shelter, health, farming, energy",
        "keywords": "disaster emergency water sanitation latrine shelter construction building farming agriculture garden energy solar stove health hygiene community repair tools",
    },
    "zimgit-water": {"good_for": "water treatment manuals", "keywords": "water purify filter treatment well pump sanitation"},
    "zimgit-medicine": {"good_for": "medical field manuals", "keywords": "medicine first aid injury wound field doctor"},
    "zimgit-food": {"good_for": "food preparation and preserving manuals", "keywords": "food preserve canning drying storage cooking"},
    "zimgit-knots": {"good_for": "knots and ropework", "keywords": "knot rope tie hitch bend loop lashing"},
    "ifixit": {"good_for": "repair guides for devices, cars and appliances", "keywords": "repair fix replace battery screen phone laptop car appliance broken"},
    "diy.stackexchange": {"good_for": "home repair and DIY Q&A", "keywords": "repair house home plumbing electrical wiring roof wall pipe leak generator"},
    "mechanics.stackexchange": {
        "good_for": "vehicle repair and maintenance Q&A: cars, trucks, motorcycles, engines, batteries, tires, brakes",
        "keywords": "car truck vehicle engine motor battery jump start tire flat brake oil coolant overheat starter alternator fuel gas diesel spark plug transmission repair fix leak motorcycle",
    },
    "gardening.stackexchange": {"good_for": "gardening Q&A", "keywords": "garden plant grow soil seed compost vegetable tree pest"},
    "wikipedia": {"good_for": "general encyclopedia", "keywords": ""},
    "wikihow": {"good_for": "step-by-step how-to guides", "keywords": "how to make fix build"},
}


def fetch(url, timeout=30):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


def text(entry, tag):
    el = entry.find(ATOM + tag)
    return (el.text or "").strip() if el is not None else ""


def load_notes():
    notes = dict(DEFAULT_NOTES)
    path = os.path.join(HERE, "book_notes.json")
    if os.path.exists(path):
        with open(path) as f:
            notes.update(json.load(f))
    return notes


def note_for(name, category, notes):
    # Longest matching prefix wins, so "wikipedia_en_medicine" beats "wikipedia".
    best = None
    for key in notes:
        if name.startswith(key) and (best is None or len(key) > len(best)):
            best = key
    if best is None and category in notes:
        best = category
    return notes.get(best, {"good_for": "", "keywords": ""})


def human_size(n):
    if not n:
        return "unknown"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1000


def read_opds(kiwix):
    xml = fetch(kiwix.rstrip("/") + "/catalog/v2/entries?count=-1")
    root = ET.fromstring(xml)
    books = []
    for e in root.findall(ATOM + "entry"):
        content = ""
        for link in e.findall(ATOM + "link"):
            href = link.get("href", "")
            if link.get("type") == "text/html" and href.startswith("/content/"):
                content = href
        tags = [t for t in text(e, "tags").split(";") if t]
        books.append({
            "id": text(e, "id").replace("urn:uuid:", ""),
            "name": content.rsplit("/", 1)[-1] or text(e, "name"),  # full name, used in /search and /content
            "short_name": text(e, "name"),
            "title": text(e, "title"),
            "description": text(e, "summary"),
            "language": text(e, "language"),
            "category": text(e, "category"),
            "tags": [t for t in tags if not t.startswith("_")],
            "fulltext_index": "_ftindex:yes" in tags,
            "article_count": int(text(e, "articleCount") or 0),
            "media_count": int(text(e, "mediaCount") or 0),
            "url": content,
            "size_bytes": None,
        })
    return books


def read_docs(folder):
    docs = []
    for dirpath, _, files in os.walk(folder):
        for fn in sorted(files):
            if not fn.lower().endswith(DOC_TYPES):
                continue
            path = os.path.join(dirpath, fn)
            docs.append({
                "title": os.path.splitext(fn)[0].replace("_", " ").replace("-", " "),
                "path": os.path.relpath(path, folder),
                "type": os.path.splitext(fn)[1].lstrip(".").lower(),
                "size_bytes": os.path.getsize(path),
            })
    return docs


def write_markdown(cat, path):
    lines = ["# What is on this box", ""]
    lines.append("Offline libraries (search them before answering; links open in the Kiwix reader):")
    lines.append("")
    for b in cat["books"]:
        extra = f" Good for: {b['good_for']}." if b["good_for"] else ""
        lines.append(
            f"- **{b['title']}** ({b['language']}, {b['article_count']:,} articles, {human_size(b['size_bytes'])}): "
            f"{b['description']}.{extra} Link: {b['url']}"
        )
    if cat["documents"]:
        lines += ["", f"Documents folder ({cat['documents_folder']}):", ""]
        for d in cat["documents"]:
            lines.append(f"- {d['title']} ({d['type']}, {human_size(d['size_bytes'])}): {d['path']}")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kiwix", default="http://127.0.0.1:8080", help="kiwix-serve base URL")
    ap.add_argument("--zim-dir", help="folder with the .zim files, to report file sizes")
    ap.add_argument("--docs", help="optional folder of documents (txt, md, html, pdf) to list")
    ap.add_argument("--out", default=HERE, help="where to write catalog.json and CATALOG.md")
    args = ap.parse_args()

    try:
        books = read_opds(args.kiwix)
    except OSError as e:
        sys.exit(f"Could not read the catalog from {args.kiwix}: {e}")
    notes = load_notes()
    for b in books:
        n = note_for(b["short_name"], b["category"], notes)
        b["good_for"] = n.get("good_for", "")
        b["keywords"] = n.get("keywords", "")
        if args.zim_dir:
            p = os.path.join(args.zim_dir, b["name"] + ".zim")
            if os.path.exists(p):
                b["size_bytes"] = os.path.getsize(p)
        if not b["fulltext_index"]:
            print(f"warning: {b['name']} has no full-text index; the librarian cannot search it", file=sys.stderr)

    cat = {
        "kiwix": args.kiwix.rstrip("/"),
        "books": sorted(books, key=lambda b: b["title"].lower()),
        "documents_folder": os.path.abspath(args.docs) if args.docs else None,
        "documents": read_docs(args.docs) if args.docs else [],
    }
    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "catalog.json"), "w") as f:
        json.dump(cat, f, indent=2)
    write_markdown(cat, os.path.join(args.out, "CATALOG.md"))
    print(f"catalog: {len(cat['books'])} books, {len(cat['documents'])} documents -> {args.out}")


if __name__ == "__main__":
    main()
