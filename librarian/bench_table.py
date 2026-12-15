#!/usr/bin/env python3
"""Markdown tables from bench_perf.py output (perf.jsonl).

  python3 bench_table.py perf.jsonl [--labels a,b,...] [--background-w 18.7 | --background-w 00:00=18.7,19:00=5.2]

Decode rates use only requests that generated >= 100 tokens (a 5-token NOT_IN_LIBRARY reply has
no meaningful decode rate). Medians over warm requests; p95 = nearest rank.
"""
import argparse
import json
import time
import statistics
from collections import defaultdict


def rss(xs):
    """Peak RSS of the server tree (recorded from 2026-12-14 17:50 on; '–' for older rows)."""
    v = [x.get("peak_rss_gb") for x in xs if x.get("peak_rss_gb")]
    return f"{max(v):.2f}" if v else "–"


def p95(xs):
    s = sorted(xs)
    return s[min(len(s) - 1, int(round(0.95 * (len(s) - 1))))] if s else None


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def f(x, nd=1):
    return "–" if x is None else (f"{x:.{nd}f}" if isinstance(x, (int, float)) else str(x))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("perf")
    ap.add_argument("--labels", help="only these labels, in this order")
    ap.add_argument("--background-w", help="system power with nothing loaded, for incremental Wh: one value, or "
                    "HH:MM=W,... so each run uses the latest baseline at or before its local start time")
    args = ap.parse_args()
    rows = [json.loads(ln) for ln in open(args.perf) if ln.strip()]
    order = []
    for r in rows:
        if r.get("label") and r["label"] not in order and r.get("phase") != "idle_power":
            order.append(r["label"])
    if args.labels:
        order = [x for x in args.labels.split(",") if x in order]
    by = defaultdict(list)
    for r in rows:
        by[(r.get("label"), r.get("phase"), r.get("ctx"), r.get("users"))].append(r)

    def prompt_tps(x):
        return x.get("server_prompt_tps") or x.get("client_prompt_tps")

    def gen_tps(x):
        if (x.get("gen_tokens") or 0) < 100:
            return None
        return x.get("server_gen_tps") or x.get("client_gen_tps")

    first_t = {}
    for r in rows:
        if r.get("t_start") and r.get("label"):
            first_t[r["label"]] = min(first_t.get(r["label"], r["t_start"]), r["t_start"])

    bases = []
    for part in (args.background_w or "").split(","):
        if part.strip():
            hm, _, w = part.rpartition("=")
            bases.append((hm.strip() or "00:00", float(w)))
    bases.sort()

    def background(label):
        """Idle baseline for this run (None if the run started before the first baseline)."""
        t = started(label)
        b = [w for hm, w in bases if t != "–" and hm <= t]
        return b[-1] if b else None

    def started(label):
        """Local start time of the run: background load on a shared machine drifts over the day."""
        t = first_t.get(label)
        return time.strftime("%H:%M", time.localtime(t)) if t else "–"

    print("### Single user, warm (median of warm requests)\n")
    print("| Model / runtime / quant | started | ctx | prompt tok | TTFT s | prompt tok/s | gen tok/s | total s (p95) "
          "| footprint GB | RSS GB | sys W | Wh/request | incr. Wh/request |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for label in order:
        for ctx in sorted({k[2] for k in by if k[0] == label and k[1] == "warm" and k[3] == 1}):
            xs = by[(label, "warm", ctx, 1)]
            if not xs:
                continue
            meta = xs[0]
            if med([x.get("prompt_tokens") for x in xs]) and med([x.get("prompt_tokens") for x in xs]) < 0.8 * ctx:
                print(f"| {label} | {started(label)} | {ctx} | {f(med([x.get('prompt_tokens') for x in xs]), 0)} | prompt "
                      "truncated by the server (num_ctx too small for this padded prompt): row not valid | | | | | | | | |")
                continue
            tot = [x["total_s"] for x in xs]
            w = med([x.get("sys_w_avg") for x in xs])
            wh = med([x.get("sys_wh") for x in xs])
            bg = background(label)
            inc = (w - bg) * med(tot) / 3600 if (w and bg is not None) else None
            print(f"| {label} ({meta.get('runtime', '').split(' ')[0]} {meta.get('quant', '')}) | {started(label)} | {ctx} | "
                  f"{f(med([x.get('prompt_tokens') for x in xs]), 0)} | {f(med([x['ttft_s'] for x in xs]))} | "
                  f"{f(med([prompt_tps(x) for x in xs]), 0)} | {f(med([gen_tps(x) for x in xs]))} | "
                  f"{f(med(tot))} ({f(p95(tot))}) | {f(max(x.get('peak_mem_gb') or 0 for x in xs), 2)} | {rss(xs)} | {f(w)} | "
                  f"{f(wh, 4)} | {f(inc, 4)} |")
    print("\n### Simultaneous users (4K-token prompts)\n")
    print("| Model / runtime | started | users | TTFT median (p95) s | total median (p95) s | per-user gen tok/s | "
          "prompt tok/s per user | footprint GB | RSS GB | sys W |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for label in order:
        for u in sorted({k[3] for k in by if k[0] == label and k[1] == "warm" and k[2] == 4096}):
            xs = by[(label, "warm", 4096, u)]
            if not xs:
                continue
            t = [x["ttft_s"] for x in xs]
            tot = [x["total_s"] for x in xs]
            print(f"| {label} | {started(label)} | {u} | {f(med(t))} ({f(p95(t))}) | {f(med(tot))} ({f(p95(tot))}) | "
                  f"{f(med([gen_tps(x) for x in xs]))} | {f(med([prompt_tps(x) for x in xs]), 0)} | "
                  f"{f(max(x.get('peak_mem_gb') or 0 for x in xs), 2)} | {rss(xs)} | {f(med([x.get('sys_w_avg') for x in xs]))} |")
    print("\n### Cold start (first request after the server/model was started)\n")
    print("| Model / runtime | server start → ready s | cold TTFT s | warm TTFT s (same ctx) | model load s (Ollama) |")
    print("|---|---|---|---|---|")
    for label in order:
        c = [r for r in rows if r.get("label") == label and r.get("phase") == "cold"]
        w = by[(label, "warm", 4096, 1)]
        anyrow = next((r for r in rows if r.get("label") == label), {})
        if c or anyrow.get("server_load_s"):
            print(f"| {label} | {f(anyrow.get('server_load_s'))} | {f(c[0]['ttft_s'] if c else None)} | "
                  f"{f(med([x['ttft_s'] for x in w]))} | {f(c[0].get('load_s') if c else None)} |")
    print("\n### Memory pressure and swap during each run\n")
    print("| Model / runtime | pageouts during run | swapouts during run | swap used before → after MB | "
          "lowest free memory % |")
    print("|---|---|---|---|---|")
    for label in order:
        s = [r for r in rows if r.get("label") == label and r.get("phase") == "summary"]
        free = [r.get("mem_free_pct") for r in rows if r.get("label") == label and r.get("mem_free_pct") is not None]
        for x in s[-1:]:
            print(f"| {label} | {x.get('pageouts_total_delta')} | {x.get('swapouts_total_delta')} | "
                  f"{f(x.get('swap_used_mb_before'), 0)} → {f(x.get('swap_used_mb_after'), 0)} | "
                  f"{min(free) if free else '–'} |")
    idle = [r for r in rows if r.get("phase") == "idle_power"]
    if idle:
        print("\n### Idle power (macmon system power, 60 s)\n")
        print("| State | avg W | min–max W | RAM used GB | swap used GB |")
        print("|---|---|---|---|---|")
        for r in idle:
            print(f"| {r['label']} | {r['sys_w_avg']} | {r['sys_w_min']}–{r['sys_w_max']} | {r['ram_used_gb']} | "
                  f"{r['swap_used_gb']} |")


if __name__ == "__main__":
    main()
