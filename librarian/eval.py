#!/usr/bin/env python3
"""Score the librarian on a fixed question set.

Each line of the questions file is JSON:
  {"id": "...", "question": "...", "expected": ["<book name>/<path in ZIM>", ...]}
  {"id": "...", "question": "...", "expected": [], "answerable": false}   # it should refuse

Reports:
  hit@5               an expected article is among the top 5 distinct articles retrieved
  citation accuracy   answered questions whose citations include an expected article,
                      and the share of all citations that point to an expected article
  refused correctly   unanswerable questions where it said "not found"
  false refusals      answerable questions where it said "not found"
  median seconds      per answer, end to end (search + model)

Usage:
  python3 eval.py [--questions tests/questions.jsonl] [--retrieval-only] [--out results.jsonl]
  python3 eval.py --check     # confirm every expected article exists and contains the question's evidence
  (plus the same --kiwix/--ollama/--model/--catalog flags as librarian.py)
"""
import argparse
import json
import os
import re
import statistics
import sys
import urllib.parse

import librarian

HERE = os.path.dirname(os.path.abspath(__file__))


def norm(book, path):
    """'<book>/<path>' from a kiwix /content/<book>/<path> link, URL-decoded, no #fragment."""
    path = urllib.parse.unquote(path.split("#")[0])
    prefix = f"/content/{book}/"
    return book + "/" + (path[len(prefix):] if path.startswith(prefix) else path.lstrip("/"))


def top_articles(passages, k=5):
    out = []
    for p in passages:
        a = norm(p["book"], p["path"])
        if a not in out:
            out.append(a)
    return out[:k]


def check(lib, qs):
    """Each expected article must exist and contain the question's evidence pattern (so questions are fair)."""
    bad = 0
    for q in qs:
        for exp in q["expected"]:
            book, path = exp.split("/", 1)
            _, text = lib.fetch_page({"path": f"/content/{book}/{path}"})
            ok = bool(text) and re.search(q.get("evidence", ""), text) is not None
            if not ok:
                bad += 1
                print(f"FAIL {q['id']}: {exp} ({'missing page' if not text else 'evidence not found'})")
    n = sum(len(q["expected"]) for q in qs)
    print(f"{n - bad}/{n} expected articles exist and contain their evidence")
    return bad == 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--questions", default=os.path.join(HERE, "tests", "questions.jsonl"))
    ap.add_argument("--check", action="store_true", help="only verify the question set against the library")
    ap.add_argument("--retrieval-only", action="store_true", help="skip the model; report hit@5 only")
    ap.add_argument("--out", help="write per-question results here (JSON lines)")
    ap.add_argument("--kiwix")
    ap.add_argument("--ollama")
    ap.add_argument("--model")
    ap.add_argument("--catalog")
    librarian.add_accuracy_flags(ap)
    args = ap.parse_args()

    lib = librarian.Librarian(args.kiwix, None, args.ollama, args.model, args.catalog,
                              args.rerank, args.cite_check, args.answer_format)
    qs = [json.loads(line) for line in open(args.questions) if line.strip()]
    if args.check:
        sys.exit(0 if check(lib, qs) else 1)
    rows = []
    for i, q in enumerate(qs, 1):
        answerable = q.get("answerable", True)
        expected = set(q["expected"])
        if args.retrieval_only:
            try:
                passages, _ = lib.retrieve(q["question"])
            except librarian.LibraryDown as err:
                sys.exit(f"Stopping: {err}")
            r = {"passages": passages, "refused": None, "citations": [], "seconds": None}
        else:
            r = lib.ask(q["question"])
            if r.get("error"):
                sys.exit(f"Stopping: {r['error']}")
        top = top_articles(r["passages"])
        cited = [norm(c["book_name"], c["path"]) for c in r["citations"]]
        row = {
            "id": q["id"], "question": q["question"], "answerable": answerable,
            "hit5": bool(expected & set(top)), "top5": top,
            "refused": r["refused"], "cited": cited,
            "cited_expected": bool(expected & set(cited)),
            "citations_ok": sum(c in expected for c in cited), "citations_total": len(cited),
            "seconds": r["seconds"], "answer": r.get("answer", ""),
        }
        rows.append(row)
        mark = "-" if not answerable else ("hit " if row["hit5"] else "MISS")
        extra = "" if args.retrieval_only else f" refused={row['refused']} cited_ok={row['cited_expected']} {row['seconds']}s"
        print(f"{i:3}/{len(qs)} {mark} {q['id']}{extra}", file=sys.stderr)

    ans = [r for r in rows if r["answerable"]]
    unans = [r for r in rows if not r["answerable"]]
    pct = lambda a, b: f"{100 * a / b:.0f}% ({a}/{b})" if b else "n/a"
    print(f"\nQuestions: {len(ans)} answerable, {len(unans)} unanswerable. Model: "
          f"{'none (retrieval only)' if args.retrieval_only else lib.model}")
    print(f"Retrieval hit@5:      {pct(sum(r['hit5'] for r in ans), len(ans))}")
    if not args.retrieval_only:
        answered = [r for r in ans if not r["refused"]]
        cit_total = sum(r["citations_total"] for r in answered)
        print(f"Answered (not refused): {pct(len(answered), len(ans))}")
        print(f"Citation accuracy:    {pct(sum(r['cited_expected'] for r in answered), len(answered))} of answers cite an expected article; "
              f"{pct(sum(r['citations_ok'] for r in answered), cit_total)} of all citations point to one")
        print(f"Answers with no citation: {sum(r['citations_total'] == 0 for r in answered)}")
        print(f"Refused when it should: {pct(sum(bool(r['refused']) for r in unans), len(unans))}")
        print(f"False refusals:       {pct(sum(bool(r['refused']) for r in ans), len(ans))}")
        secs = [r["seconds"] for r in rows]
        print(f"Median seconds/answer: {statistics.median(secs):.1f} (min {min(secs):.1f}, max {max(secs):.1f})")
    if args.out:
        with open(args.out, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
