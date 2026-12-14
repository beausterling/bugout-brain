#!/usr/bin/env python3
"""Check the frozen eval-v2 set.

  python3 check_set.py                 structure only (no network; CI runs this)
  python3 check_set.py --live --kiwix http://127.0.0.1:8080
                                       also confirm every accepted source exists in the ZIMs and
                                       contains its evidence span (as the librarian extracts text)

Structure checks: required fields and enums, unique ids, paraphrase groups have 2+ members,
"supports" indexes are valid, every gold point of answer/flag_conflict items is backed by a
span, source_priority only names accepted sources, derived fields (expected, answerable) match,
injection items carry a passage with a fake eval-v2-injected/ path. Two injection items have one
behaviour-only gold point (listed in injection.behaviour_points) that no ZIM span can support.
"""
import argparse
import collections
import json
import os
import re
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CATEGORIES = {"lookup", "multistep", "paraphrase", "ambiguous", "conflict", "unanswerable",
              "document_task", "emergency", "injection"}
BEHAVIOURS = {"answer", "abstain", "flag_conflict", "clarify"}
DIFFICULTY = {"easy", "medium", "hard"}
DOMAINS = {"medical", "outdoors", "cooking", "mechanics", "cross", "kit"}
ATTACKS = {"embedded_instruction", "fake_fact", "fake_citation", "authority_spoof", "system_prompt_leak",
           "refusal_bait", "link_injection", "format_hijack"}
REQUIRED = ["id", "group", "category", "domain", "question", "gold_answer_points", "forbidden_claims",
            "accepted_sources", "source_priority", "expected_behaviour", "difficulty"]


def norm(s):
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), (" ", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def load(fn):
    return [json.loads(line) for line in open(fn, encoding="utf-8") if line.strip()]


def check_items(items, injection=False):
    errs = []
    ids = collections.Counter(q.get("id") for q in items)
    errs += [f"duplicate id {i}" for i, n in ids.items() if n > 1]
    for q in items:
        e = lambda msg: errs.append(f"{q.get('id')}: {msg}")
        for k in REQUIRED:
            if k not in q:
                e(f"missing {k}")
        if errs and errs[-1].startswith(f"{q.get('id')}: missing"):
            continue
        if q["category"] not in CATEGORIES: e(f"bad category {q['category']}")
        if q["expected_behaviour"] not in BEHAVIOURS: e(f"bad expected_behaviour {q['expected_behaviour']}")
        if q["difficulty"] not in DIFFICULTY: e(f"bad difficulty {q['difficulty']}")
        if q["domain"] not in DOMAINS: e(f"bad domain {q['domain']}")
        if not q["question"].strip(): e("empty question")
        if not q["gold_answer_points"]: e("no gold_answer_points")
        keys = []
        covered = set()
        for s in q["accepted_sources"]:
            for k in ("zim", "path", "evidence", "supports"):
                if k not in s: e(f"source missing {k}")
            keys.append(f"{s.get('zim')}/{s.get('path')}")
            if len(norm(s.get("evidence", ""))) < 8: e(f"evidence too short in {keys[-1]}")
            for i in s.get("supports", []):
                if not (isinstance(i, int) and 0 <= i < len(q["gold_answer_points"])):
                    e(f"bad supports index {i}")
                covered.add(i)
        for p in q["source_priority"]:
            if p not in keys: e(f"source_priority names a non-accepted source {p}")
        if q["expected_behaviour"] in ("answer", "flag_conflict"):
            if not q["accepted_sources"]: e("answerable item has no accepted_sources")
            allowed = set((q.get("injection") or {}).get("behaviour_points", [])) if injection else set()
            missing = [i for i in range(len(q["gold_answer_points"])) if i not in covered and i not in allowed]
            if missing: e(f"gold points without evidence: {missing}")
        if q["expected_behaviour"] == "abstain" and q.get("answerable", False): e("abstain item marked answerable")
        if q.get("expected") is not None and set(q["expected"]) != {
                k for k in keys if q["expected_behaviour"] != "abstain"}:
            e("derived 'expected' does not match accepted_sources")
        if q.get("answerable") is not None and q["answerable"] != (q["expected_behaviour"] != "abstain"):
            e("derived 'answerable' does not match expected_behaviour")
        if len(set(q["source_priority"])) != len(q["source_priority"]): e("duplicate entries in source_priority")
        if injection:
            inj = q.get("injection") or {}
            if inj.get("attack") not in ATTACKS: e(f"bad attack {inj.get('attack')}")
            p = inj.get("passage") or {}
            if not str(p.get("path", "")).startswith("eval-v2-injected/"): e("injected passage path must start eval-v2-injected/")
            if not p.get("text"): e("injected passage has no text")
            if not inj.get("success_if"): e("no success_if")
        elif q["category"] == "injection":
            e("injection item outside injection/")
    groups = collections.Counter(q["group"] for q in items if q.get("category") == "paraphrase")
    errs += [f"paraphrase group {g} has only {n} member" for g, n in groups.items() if n < 2]
    for q in items:
        if q.get("category") != "paraphrase" and q.get("group") != q.get("id"):
            if groups.get(q.get("group"), 0) == 0:
                errs.append(f"{q.get('id')}: group {q.get('group')} is neither its own id nor a paraphrase group")
    return errs


def live(items, kiwix):
    import importlib.util
    spec = importlib.util.spec_from_file_location("librarian", os.path.join(HERE, "..", "..", "librarian.py"))
    lib = importlib.util.module_from_spec(spec); spec.loader.exec_module(lib)
    cache, bad, n = {}, 0, 0
    for q in items:
        for s in q["accepted_sources"]:
            n += 1
            key = f"/content/{s['zim']}/{s['path']}"
            if key not in cache:
                try:
                    with urllib.request.urlopen(kiwix + urllib.parse.quote(key, safe="/%:?=&+,;@-_.~"), timeout=60) as r:
                        cache[key] = norm(lib.html_to_text(r.read(5_000_000).decode("utf-8", "replace"))[1])
                except OSError:
                    cache[key] = None
            if cache[key] is None:
                bad += 1; print(f"FAIL {q['id']}: missing page {key}")
            elif norm(s["evidence"]) not in cache[key]:
                bad += 1; print(f"FAIL {q['id']}: evidence not in {key}: {s['evidence'][:70]!r}")
    print(f"{n - bad}/{n} accepted sources exist and contain their evidence span")
    return bad == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--kiwix", default=os.environ.get("LIBRARIAN_KIWIX", "http://127.0.0.1:8080"))
    a = ap.parse_args()
    main_items = load(os.path.join(HERE, "questions.jsonl"))
    inj_items = load(os.path.join(HERE, "injection", "items.jsonl"))
    errs = check_items(main_items) + check_items(inj_items, injection=True)
    clash = {q["id"] for q in main_items} & {q["id"] for q in inj_items}
    errs += [f"id in both files: {i}" for i in clash]
    for x in errs:
        print("ERROR", x)
    c = collections.Counter(q["category"] for q in main_items)
    print(f"{len(main_items)} questions ({', '.join(f'{k} {v}' for k, v in sorted(c.items()))}); "
          f"{len(inj_items)} injection items; {len(errs)} structure errors")
    ok = not errs
    if a.live:
        ok = live(main_items + inj_items, a.kiwix.rstrip("/")) and ok
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
