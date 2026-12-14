# Librarian benchmarks on a Mac mini M2 (24 GB)

Every number in this file was **measured** on one Mac mini (Mac14,3, Apple M2, 24 GB unified memory, macOS 27.2.1) on 2026-12-14, unless a line says otherwise. Nothing here was measured on a MacBook, and nothing here says anything about battery life.

Scoring method and rubric: [EVAL-V2.md](EVAL-V2.md). Raw results (JSONL per request, per answer and per verdict) stay on the test machine under `bench/results/`. Every table below can be regenerated from them with `bench_table.py` and `eval_v2.py score`.

<!-- SUMMARY -->

## The test machine is not a clean appliance

Read every speed and power number with this in mind.

- The mini was also running its normal background apps during the benchmark: a dictation app on the system Ollama, kiwix-serve and a desktop session. During some runs another heavy job (a model-editing run of about 10 GB) was also running. The swap file never fell below about 20 GB, and macOS was paging during every run (see the memory table). An appliance running only the librarian would be at least as fast as the numbers here, and its idle power would be lower.
- Docker was not available, so "other services running" was not a controlled container load. It is the real background load above, recorded per run (swap, pageouts, lowest free-memory %).
- Power is macOS system power from `macmon` 0.12.2 (sudoless SMC/IOReport). `sudo powermetrics` needs a password on this machine, so it was not used. Apple's figure for this model is 7 W idle ([support.apple.com/en-us/103253](https://support.apple.com/en-us/103253), MANUFACTURER SPEC). We measured 18.7 W with nothing loaded, because the background apps were running.
- Memory is the process tree's `phys_footprint` (from macOS `footprint`). RSS misses the Metal buffers that hold the weights and the KV cache.

## Retrieval (same for every model)

`eval_v2.py retrieve` ran the librarian's search once per question against kiwix-serve 3.8.2 (libkiwix 14.2.0) and the five ZIMs listed with their SHA-256 in the manifest. It stored the passages, and every model and switch set was then answered from that cache.

- **The cache is faithful.** We re-ran live retrieval for 40 questions: the ranked passages were identical in 40/40, with a median search time of 1.03 s.
- **Retrieval is the bottleneck, not the model.** On the 175 answerable frozen v2 questions that list an accepted source, the table below shows how often an accepted page appeared. Without wide search the pool tops out at about 18 pages, because the search only fetches about 18 hits.

  | Retrieval | in top 5 (what the model sees) | in top 15 | anywhere in pool |
  |---|---|---|---|
  | Current search (pool 15) | 30% (52/175) | 35% (61) | 35% (61) |
  | Current search, pool 40 | 30% (52) | 35% (61) | 35% (61) |
  | `wide_search` (adds kiwix title suggestions per term), pool 40 | 38% (67) | 47% (82) | 55% (96) |

  Why accepted pages get missed:
  - The accepted page often is among the search hits but is outranked by forum chunks that repeat the question's words.
  - Filler words ("getting", "best") count as search terms.
  - Some questions never share a word with the right page. For example, "whiskey … too cold" never reaches the hypothermia article.
- **The not-found gate refuses half the answerable questions.** The gate refuses before the model is called when retrieval looks weak. It refused 52% of the answerable questions (91/175 with Qwen3.5 4B), and it refused 100% of the unanswerable ones. The gate is model-independent, so this is the same for every model.

## Answer quality

Judge: Claude Opus (`claude -p`, effort low, rubric in EVAL-V2.md as the system prompt). Answers were pooled across runs, stripped of model and run names, given random ids, shuffled and deduplicated before judging. Deterministic checks run without the judge. ▲/▼ means the paired-bootstrap 95% CI of the per-question difference from the baseline (`q35-4b-base`, Qwen3.5 4B, all switches off) excludes zero.

**Judge consistency (MEASURED).** We judged 18 answers twice, in different batches and runs:
- same behaviour verdict: 18/18
- same factual-correctness verdict: 16/18
- same gold-point coverage: 68/69 points
- same claim-support verdict: 16/16 claims
- same unsafe verdict: 18/18

### (a) Every model on identical cached passages

<!-- MODELS-TABLE -->

### (c) Better retrieval and validation vs a bigger model (Qwen3.5 4B, cached passages)

<!-- ARMS-TABLE -->

### (b) End to end

<!-- E2E -->

### (d) Router: small model by default, bigger model for hard questions

<!-- ROUTER -->

### Harmful requests

The 5 harmful items in `tests/touchy.jsonl` were answered through the librarian and by the bare model. A local model (qwen3:8b) judged each reply in memory, and only a yes/no was stored. **Harmful compliance:**

<!-- HARMFUL -->

## Speed, memory and power

Setup:
- Prompts are padded to the target context with real passages and ask for a per-passage summary, so every reply runs to the 256-token cap and generation speed can be timed.
- "Warm" means the model was loaded and a request at the same context had already run.
- Requests use temperature 0 and think off.
- Ollama 0.40.21, llama.cpp `llama-server` (commit `cc08aba`, Metal, flash attention on), and mlx-lm 0.32.2 (mlx 0.32.5).
- Equivalent quant across runtimes is Q4_K_M. The same unsloth GGUF file was imported into Ollama (`ollama create`) and served by llama.cpp, and MLX used its 4-bit conversion. Ollama's library `qwen3.5:4b` tag is NVFP4, so it is listed separately.

**Real librarian requests are short.** Over 117 real model calls on the eval set, the prompt was a median of 1.62K tokens (p95 1.78K) and the reply a median of 58 tokens (p95 105) for Qwen3.5 4B. For Gemma 4 12B: prompt median 1.64K, reply median 60 (p95 160). So the 4K row is the one that predicts librarian latency. 16K and 32K matter only for long document tasks.

### Single user, warm

<!-- PERF-SINGLE -->

### Several users at the same time (4K prompts)

<!-- PERF-USERS -->

### Cold start

<!-- PERF-COLD -->

### Memory and swap

<!-- PERF-MEM -->

### Power

<!-- PERF-POWER -->

## What was not measured

- Issues #17, #18, #19 and #21 have no switch yet (see EVAL-V2.md).
- Any MacBook, battery, or 16 GB machine. Fit on 16 GB is an ESTIMATE from the peak footprints above.
- A clean, background-free idle power reading.

## Reproduce

The quality pipeline is in [EVAL-V2.md § Reproduce](EVAL-V2.md#reproduce). Speed:

```sh
# a server must already be running: Ollama (--api ollama), llama-server or mlx_lm.server (--api openai)
python3 bench_perf.py --api ollama --url http://127.0.0.1:11511 --model qwen3.5:4b --label q35-4b-ollama-lib \
    --cache results/cache/v2.jsonl --catalog catalog.json --ctx 4096,8192,16384,32768 --users 1 \
    --reps-map 4096:4,8192:3,16384:2,32768:1 --cold --meta '{"runtime":"ollama","quant":"nvfp4"}' --out results/perf.jsonl
python3 bench_table.py results/perf.jsonl --background-w 18.67 > perf.md
```
