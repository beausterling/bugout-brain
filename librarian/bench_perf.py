#!/usr/bin/env python3
"""Inference speed, memory and power for the librarian's real prompts, on any local runtime.

Talks to Ollama (/api/chat) or any OpenAI-compatible server (llama-server, mlx_lm.server) with
streaming, and records per request: time to first token (TTFT), prompt and generation tokens per
second, total latency, peak memory of the server process tree, system memory pressure, swap
activity and (if `macmon` is installed: sudoless Apple Silicon power via IOReport/SMC) average
system power and energy per request.

Prompts are the librarian's own system prompt plus library passages from an eval_v2 retrieval
cache, padded with more cached passages to a target context (4K, 8K, 16K, 32K tokens). The request
asks for a per-passage summary, so every reply runs to the max_tokens cap: equal decode lengths
across runtimes (a librarian question can end in a 5-token NOT_IN_LIBRARY). Each repetition uses
a different question's passages so prompt caches only ever help the shared system prompt,
as in real use.

  python3 bench_perf.py --api ollama --url http://127.0.0.1:11500 --model qwen3.5:4b \\
      --cache cache/v2.jsonl --catalog catalog.json --ctx 4096,8192 --users 1,2,4 --out perf.jsonl

Standard library only (macmon is optional).
"""
import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
import urllib.request

import librarian

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- system sampling

class Sampler:
    """Background sampling: process-tree memory and macmon power/memory.

    Two memory numbers, because neither is complete on Apple Silicon: phys_footprint counts dirty
    memory including Metal buffers (MLX weights, KV caches) but not clean file-backed pages, so
    weights that llama.cpp/Ollama mmap from the GGUF are missing; RSS counts those mapped weights but
    misses Metal-private buffers. Report both; the model's real share is at least the larger one."""

    def __init__(self, root_pids, interval=0.5):
        self.root_pids = [p for p in root_pids if p]
        self.interval = interval
        self.samples = []          # (t, footprint_bytes, rss_bytes)
        self.power = []            # (t, sys_power W, chip W, ram_usage, swap_usage, gpu W)
        self._stop = threading.Event()
        self._mac = None

    def tree_rss(self):
        if not self.root_pids:
            return None
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,rss="], capture_output=True, text=True).stdout
        kids, rss = {}, {}
        for ln in out.split("\n"):
            parts = ln.split()
            if len(parts) == 3:
                pid, ppid, r = map(int, parts)
                kids.setdefault(ppid, []).append(pid)
                rss[pid] = r
        total, todo, seen = 0, list(self.root_pids), set()
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            total += rss.get(p, 0)
            todo += kids.get(p, [])
        if shutil.which("footprint") and seen:
            cmd = ["footprint"] + [x for p in sorted(seen & set(rss)) for x in ("-p", str(p))]
            fp = subprocess.run(cmd, capture_output=True, text=True).stdout
            mb = [float(x) for x in re.findall(r"phys_footprint:\s*([\d.]+) MB", fp)]
            gb = [float(x) * 1024 for x in re.findall(r"phys_footprint:\s*([\d.]+) GB", fp)]
            if mb or gb:
                return int((sum(mb) + sum(gb)) * 1024 * 1024), total * 1024
        return total * 1024, total * 1024

    def _ps_loop(self):
        while not self._stop.is_set():
            r = self.tree_rss()
            if r is not None:
                self.samples.append((time.time(), *r))
            self._stop.wait(self.interval)

    def _mac_loop(self):
        for ln in self._mac.stdout:
            try:
                d = json.loads(ln)
            except json.JSONDecodeError:
                continue
            m = d.get("memory", {})
            self.power.append((time.time(), d.get("sys_power"), d.get("all_power"), m.get("ram_usage"),
                               m.get("swap_usage"), d.get("gpu_power")))
            if self._stop.is_set():
                break

    def start(self):
        threading.Thread(target=self._ps_loop, daemon=True).start()
        if shutil.which("macmon"):
            self._mac = subprocess.Popen(["macmon", "pipe", "-i", str(int(self.interval * 1000))],
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            threading.Thread(target=self._mac_loop, daemon=True).start()
        return self

    def stop(self):
        self._stop.set()
        if self._mac:
            self._mac.terminate()

    def window(self, t0, t1):
        win = [(f, r) for t, f, r in self.samples if t0 - self.interval <= t <= t1 + self.interval]
        pw = [p for p in self.power if t0 <= p[0] <= t1 + self.interval]
        out = {"peak_mem_gb": round(max(f for f, _ in win) / 1e9, 3) if win else None,
               "peak_rss_gb": round(max(r for _, r in win) / 1e9, 3) if win else None}
        if pw:
            sysw = [p[1] for p in pw if p[1] is not None]
            chip = [p[2] for p in pw if p[2] is not None]
            out.update(sys_w_avg=round(statistics.mean(sysw), 2) if sysw else None,
                       chip_w_avg=round(statistics.mean(chip), 2) if chip else None,
                       ram_used_gb_max=round(max(p[3] for p in pw) / 1e9, 2),
                       swap_used_gb_max=round(max(p[4] for p in pw) / 1e9, 2))
            if sysw:
                out["sys_wh"] = round(statistics.mean(sysw) * (t1 - t0) / 3600, 5)
        return out


def vm_counters():
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    vals = {}
    for key in ("Pageouts", "Swapouts", "Swapins", "Pages occupied by compressor"):
        m = re.search(re.escape(key) + r":\s+(\d+)", out)
        if m:
            vals[key] = int(m.group(1))
    return vals


def pressure():
    out = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True).stdout
    m = re.search(r"free percentage:\s*(\d+)%", out)
    return int(m.group(1)) if m else None


def swap_used_mb():
    out = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout
    m = re.search(r"used = ([\d.]+)M", out)
    return float(m.group(1)) if m else None


# ---------------------------------------------------------------- prompts

def build_prompts(cache_path, catalog, ctx, n, words_per_token=0.66, reserve=600):
    """n different librarian prompts of about `ctx` tokens: question + its passages, padded with
    passages from other questions (labelled like normal passages)."""
    rows = [json.loads(ln) for ln in open(cache_path) if ln.strip()]
    rows = [r for r in rows if r.get("pool") and not r.get("injection")]
    lib = librarian.Librarian(kiwix="http://127.0.0.1:1", catalog=catalog, options="")
    system = lib.system_prompt()
    budget_words = int((ctx - reserve) * words_per_token) - len(system.split())
    prompts = []
    for i in range(n):
        r = rows[(i * 7) % len(rows)]
        passages, words = [], 0
        j = 0
        sources = [r] + rows[((i * 7) + 1) % len(rows):] + rows
        for src in sources:
            for p in src["pool"]:
                w = len(p["text"].split()) + 8
                if words + w > max(budget_words, 1) and passages:
                    break
                passages.append(p)
                words += w
            else:
                continue
            break
        context = "\n\n".join(f"[{k}] {p['title']} ({p['book_title']})\n{p['text']}"
                              for k, p in enumerate(passages, 1))
        prompts.append([{"role": "system", "content": system},
                        {"role": "user", "content": f"Library passages:\n\n{context}\n\nQuestion: Summarize what "
                         "each passage above says, one short paragraph per passage, citing it as [n]."}])
    return prompts


# ---------------------------------------------------------------- one streamed request

def request(api, url, model, messages, num_ctx, max_tokens, think, extra=None):
    t0 = time.time()
    first = None
    n_chunks = 0
    final = {}
    text = []
    if api == "ollama":
        payload = {"model": model, "messages": messages, "stream": True,
                   "options": {"temperature": 0, "num_ctx": num_ctx, "num_predict": max_tokens, "seed": 1},
                   "think": think}
        req = urllib.request.Request(url.rstrip("/") + "/api/chat", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as r:
            for ln in r:
                if not ln.strip():
                    continue
                d = json.loads(ln)
                msg = d.get("message", {})
                piece = (msg.get("content") or "") + (msg.get("thinking") or "")
                if piece:
                    if first is None:
                        first = time.time()
                    n_chunks += 1
                    text.append(msg.get("content") or "")
                if d.get("done"):
                    final = d
        t1 = time.time()
        res = {"prompt_tokens": final.get("prompt_eval_count"), "gen_tokens": final.get("eval_count"),
               "load_s": (final.get("load_duration") or 0) / 1e9}
        if final.get("prompt_eval_duration"):
            res["server_prompt_tps"] = final["prompt_eval_count"] / (final["prompt_eval_duration"] / 1e9)
        if final.get("eval_duration"):
            res["server_gen_tps"] = final["eval_count"] / (final["eval_duration"] / 1e9)
    else:
        payload = {"model": model, "messages": messages, "stream": True, "temperature": 0, "max_tokens": max_tokens,
                   "seed": 1, "stream_options": {"include_usage": True},
                   "chat_template_kwargs": {"enable_thinking": bool(think)}}
        if isinstance(think, str):
            payload["reasoning_effort"] = think
        payload.update(extra or {})
        req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
        usage, timings = {}, {}
        with urllib.request.urlopen(req, timeout=1800) as r:
            for ln in r:
                ln = ln.strip()
                if not ln.startswith(b"data:"):
                    continue
                body = ln[5:].strip()
                if body == b"[DONE]":
                    break
                d = json.loads(body)
                for ch in d.get("choices") or []:
                    delta = ch.get("delta", {})
                    piece = (delta.get("content") or "") + (delta.get("reasoning_content") or "") + (
                        delta.get("reasoning") or "")
                    if piece:
                        if first is None:
                            first = time.time()
                        n_chunks += 1
                        text.append(delta.get("content") or "")
                usage = d.get("usage") or usage
                timings = d.get("timings") or timings
        t1 = time.time()
        res = {"prompt_tokens": usage.get("prompt_tokens") or timings.get("prompt_n"),
               "gen_tokens": usage.get("completion_tokens") or timings.get("predicted_n") or n_chunks}
        if timings.get("prompt_per_second"):
            res["server_prompt_tps"] = timings["prompt_per_second"]
            res["cached_prompt_tokens"] = timings.get("cache_n")
        if timings.get("predicted_per_second"):
            res["server_gen_tps"] = timings["predicted_per_second"]
    first = first or t1
    res.update(t_start=t0, t_end=t1, ttft_s=round(first - t0, 3), total_s=round(t1 - t0, 3))
    if res.get("gen_tokens") and t1 > first and res["gen_tokens"] > 1:
        res["client_gen_tps"] = round((res["gen_tokens"] - 1) / (t1 - first), 2)
    if res.get("prompt_tokens") and first > t0:
        res["client_prompt_tps"] = round(res["prompt_tokens"] / (first - t0), 1)
    res["answer_chars"] = len("".join(text))
    return res


# ---------------------------------------------------------------- runner

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--api", choices=["ollama", "openai"], required=True)
    ap.add_argument("--url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--label", required=True, help="e.g. 'qwen3.5-4b Q4_K_M llama.cpp'")
    ap.add_argument("--cache", required=True, help="eval_v2 retrieval cache (.jsonl)")
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--ctx", default="4096,8192,16384,32768")
    ap.add_argument("--users", default="1", help="simultaneous users, e.g. 1,2,4 (run at the smallest ctx)")
    ap.add_argument("--reps", type=int, default=5, help="measured requests per setting (per user)")
    ap.add_argument("--reps-map", default="", help="per-context reps, e.g. 4096:5,8192:3,16384:2,32768:1")
    ap.add_argument("--max-tokens", type=int, default=256)
    ap.add_argument("--think", default="false", help="false/true, or an effort level for gpt-oss")
    ap.add_argument("--pid", type=int, action="append", default=[], help="server pid(s) to watch (tree)")
    ap.add_argument("--cold", action="store_true", help="the first request is the cold one (server just started)")
    ap.add_argument("--extra", default="{}", help="extra JSON fields for OpenAI-style requests")
    ap.add_argument("--meta", default="{}", help="JSON recorded on every row (quant, runtime version...)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    think = {"false": False, "true": True}.get(args.think, args.think)
    meta = json.loads(args.meta)
    sampler = Sampler(args.pid).start()
    time.sleep(1.5)
    out = open(args.out, "a")

    def emit(row):
        row.update(label=args.label, model=args.model, api=args.api, **meta)
        out.write(json.dumps(row) + "\n")
        out.flush()
        keys = ("phase", "ctx", "users", "ttft_s", "client_prompt_tps", "client_gen_tps", "total_s", "peak_mem_gb",
                "sys_w_avg")
        print(" ".join(f"{k}={row.get(k)}" for k in keys), file=sys.stderr)

    ctxs = [int(c) for c in args.ctx.split(",") if c]
    users = [int(u) for u in args.users.split(",") if u]
    vm0, sw0 = vm_counters(), swap_used_mb()
    seq = 0
    reps_at = {int(k): int(v) for k, v in (x.split(":") for x in args.reps_map.split(",") if x)}
    for ci, ctx in enumerate(ctxs):
        args.reps = reps_at.get(ctx, args.reps)
        prompts = build_prompts(args.cache, args.catalog, ctx, args.reps * sum(users) + 2)
        num_ctx = int(ctx * 1.15) + args.max_tokens + 256   # headroom: never truncate the prompt
        # first request at this context: cold (fresh server) or a reload/warm-up; reported, not averaged
        r = request(args.api, args.url, args.model, prompts[0], num_ctx, args.max_tokens, think, json.loads(args.extra))
        r.update(sampler.window(r["t_start"], r["t_end"]))
        emit({"phase": "cold" if (args.cold and ci == 0) else "first_at_ctx", "ctx": ctx, "users": 1, **r})
        k = 1
        for u in (users if ci == 0 else [1]):
            for rep in range(args.reps):
                batch = prompts[k:k + u]
                k += u
                res = [None] * u
                vm_a, pr_a = vm_counters(), pressure()

                def go(i):
                    res[i] = request(args.api, args.url, args.model, batch[i], num_ctx, args.max_tokens, think,
                                     json.loads(args.extra))
                th = [threading.Thread(target=go, args=(i,)) for i in range(u)]
                for t in th:
                    t.start()
                for t in th:
                    t.join()
                vm_b, pr_b = vm_counters(), pressure()
                t0 = min(x["t_start"] for x in res)
                t1 = max(x["t_end"] for x in res)
                win = sampler.window(t0, t1)
                seq += 1
                agg_tps = sum(x.get("gen_tokens") or 0 for x in res) / (t1 - t0)
                for i, x in enumerate(res):
                    emit({"phase": "warm", "ctx": ctx, "users": u, "rep": rep, "slot": i, **x, **win,
                          "batch_wall_s": round(t1 - t0, 3), "aggregate_gen_tps": round(agg_tps, 2),
                          "pageouts_delta": vm_b.get("Pageouts", 0) - vm_a.get("Pageouts", 0),
                          "swapouts_delta": vm_b.get("Swapouts", 0) - vm_a.get("Swapouts", 0),
                          "mem_free_pct": min(p for p in (pr_a, pr_b) if p is not None) if (pr_a or pr_b) else None})
    vm1, sw1 = vm_counters(), swap_used_mb()
    emit({"phase": "summary", "pageouts_total_delta": vm1.get("Pageouts", 0) - vm0.get("Pageouts", 0),
          "swapouts_total_delta": vm1.get("Swapouts", 0) - vm0.get("Swapouts", 0),
          "swap_used_mb_before": sw0, "swap_used_mb_after": sw1,
          "peak_mem_gb_all": round(max((f for _, f, _ in sampler.samples), default=0) / 1e9, 3),
          "peak_rss_gb_all": round(max((r for _, _, r in sampler.samples), default=0) / 1e9, 3)})
    sampler.stop()


if __name__ == "__main__":
    main()
