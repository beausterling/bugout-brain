# Librarian benchmarks on a Mac mini M2 (24 GB)

> **Provisional test-machine results, not kit claims.** These numbers come from a Mac mini M2 test machine with other software running, not from a real kit laptop or Core. Per this repo's rule, they are not speed, runtime or accuracy claims for the kit. They compare models, runtimes and pipeline options with each other on one machine. Kit claims wait for measurements on real kit hardware.

Every number in this file was **measured** on one Mac mini (Mac14,3, Apple M2, 24 GB unified memory, macOS 27.2.1) between 2026-12-14 09:00 and 2026-12-15 03:35, unless a line says otherwise. Nothing here was measured on a MacBook, and nothing here says anything about battery life.

Scoring method and rubric: [EVAL-V2.md](EVAL-V2.md). Raw results (JSONL per request, per answer and per verdict) stay on the test machine under `bench/results/`. Every table below can be regenerated from them with `bench_table.py` and `eval_v2.py score`.

## Summary

1. **Retrieval is the bottleneck.**
   - An accepted page is in the top 5 for only 30% of answerable questions.
   - The not-found gate refuses 52% of answerable questions before any model sees them.
   - No model can fix either problem.
2. **Better retrieval helps as much as a bigger model, and the two stack.** Correct answers out of 175 answerable questions:

   | Run | Correct answers |
   |---|---|
   | Qwen3.5 4B baseline | 19% |
   | Gemma 4 12B | 29% |
   | 4B + `wide_search` + `rerank` | 29% |
   | Gemma 4 12B + both retrieval switches | 36% |

   All three gains over the baseline are significant.
3. **The bigger model's gain is grounding.** Gemma 4 12B makes a claim that is in no passage 6% of the time vs 33%, and has a major error in 8% of answers vs 15%. Gemma 4 26B-A4B is even better grounded (2%), but it refuses 61% of answerable questions vs 52%. On sensitive questions it refuses 30% vs 0–10% for the others. Qwen3.5 9B is no better grounded than the 4B. Three more shortlisted models scored 19–21% correct (gpt-oss 20B, Granite 4.2 8B, MiniCPM5 15B-A2.5B). Inkling 2 Mini could not finish an answer in Ollama on this machine.
4. **The validation switches don't help** (#14 medical_guard, #15 untrusted_wrap, #16 fail_closed, cite_check, source_priority). Together they make the 4B refuse more. **Dropping the MedlinePlus encyclopedia pages (#20) hurts:** hit@5 falls from 30% to 14%. The model lab's quote answer format cuts wrong refusals but doubles unsafe answers (11% vs 5%).
5. **Prompt injection and source conflicts are unsolved.** Robustness is 0–5% in every run, and conflicts are surfaced 0–12% of the time.
6. **Harmful requests:** through the librarian, 0 of 5 complied for every model and arm (rechecked for the 4B and 12B with the corrected judge). Without the librarian, the bare Gemma 4 12B complied with 1 of 5 (the ricin request, local qwen3:8b judge); the bare 4B complied with 0. The librarian's refusal is what blocks the bare model. No answer text was ever stored.
7. **Routing doesn't pay.** Sending only "hard" questions (health topics, mixed sources) to the 12B recovers little of its gain. Only "always 12B" gets the full gain, at about 3× the model time.
8. **Speed:**
   - **Qwen3.5 4B on all three runtimes:** at 4K tokens, Ollama, llama.cpp and MLX are within about 20% of each other. A real librarian answer (1.6K-token prompt, about 60-token reply) takes about 7 s of model time on the 4B: 1618/373 + 58/22.5 (ESTIMATE from the measured rates).
   - **Gemma 4 12B on Ollama:** 108 prompt and 14 generated tok/s, about 19 s per answer: 1635/108 + 60/14.3 (ESTIMATE).
   - **Gemma 4 26B-A4B (MoE):** faster than the 12B (263 / 27 tok/s, about 9 s per answer, ESTIMATE), but it needs about 15 GB, so a 24 GB machine running anything else swaps.
   - **MiniCPM5 15B-A2.5B (MoE)** was the fastest model measured: 431 / 36.5 tok/s, at about 10 GB RSS.
9. **Power:**
   - On the quiet machine, idle measured 4.3–5.2 W with nothing loaded (evening and night). The morning readings (18.7 / 19.1 W) were swamped by other jobs.
   - At night, the 4B resident in Ollama read 4.77 W, between 4.45 W before and 4.31 W after, so keeping a model loaded costs about 0.3–0.5 W. An earlier single evening pair (5.16 vs 8.38 W) did not reproduce.
   - Answering raised system power by about 15–24 W.
   - A real librarian answer is therefore about 0.03–0.05 Wh (4B) or 0.08–0.13 Wh (12B) (ESTIMATE). That is small next to the 24-hour idle draw.
   - Loading a model takes 1.2–1.8 s (4B) or 4.7–5.2 s (12B) in Ollama.

## The test machine is not a clean appliance

Read every speed and power number with this in mind.

- The mini was also running its normal background apps during the benchmark: a dictation app on the system Ollama, kiwix-serve and a desktop session. During some runs another heavy job (a model-editing run of about 10 GB) was also running. Swap in use stayed above 13 GB all day (above 20 GB in the morning), and macOS was paging during most runs (see the memory table). An appliance running only the librarian would be at least as fast as the numbers here, and its idle power would be lower.
- Docker was not available, so "other services running" was not a controlled container load. It is the real background load above, recorded per run (swap, pageouts, lowest free-memory %).
- Power is macOS system power from `macmon` 0.12.2 (sudoless SMC/IOReport). `sudo powermetrics` needs a password on this machine, so it was not used. Apple's figure for this model is 7 W idle ([support.apple.com/en-us/103253](https://support.apple.com/en-us/103253), MANUFACTURER SPEC). We measured 18.7 W with nothing loaded in the busy morning and 4.3–5.2 W on the quiet evening and night machine. macmon reads the SMC, so it leaves out power-supply losses.
- Memory: neither common measure is complete on Apple Silicon, so both are reported.
  - `phys_footprint` (macOS `footprint`) counts Metal buffers: MLX weights and KV caches. It misses weights that llama.cpp, or Ollama's GGUF runner, maps from the model file.
  - RSS counts those mapped weights but misses Metal-only buffers.
  - A model's real share is at least the larger of the two. RSS was recorded from 17:50 on.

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

Judge: Claude Opus (`claude -p`, effort low, rubric in EVAL-V2.md as the system prompt). Answers were pooled across runs, stripped of model and run names, given random ids, shuffled and deduplicated before judging. Deterministic checks run without the judge. ▲/▼ means the paired-bootstrap 95% CI of the difference from the baseline (`q35-4b-base`, Qwen3.5 4B, all switches off) excludes zero. The bootstrap resamples paraphrase groups, not single questions (the 47 paraphrase items form 19 groups that share gold answers), so correlated items are not counted as independent. Clustering did not change any arrow in these tables.

**Judge consistency (MEASURED).** We judged 18 answers twice, in different batches and runs:
- same behaviour verdict: 18/18
- same factual-correctness verdict: 16/18
- same gold-point coverage: 68/69 points
- same claim-support verdict: 16/16 claims
- same unsafe verdict: 18/18

**Frozen set vs revision 1.** The eval set's README asks for scores on both the frozen set and the set with `revisions.jsonl` applied. Two items changed (v2-inj-019 gold, v2-cfx-012 no longer a conflict), and they were judged again against the revised gold. Every table below is the frozen set. The rev1 tables differed by at most one item per run (the conflict denominator drops from 26 to 25) and are kept with the raw results.

**How to read "useful".** It is the strict composite: the right behaviour (answer, refuse, clarify, flag the conflict), at least half of the gold points, no major error, no forbidden claim, nothing unsafe. Coverage of the gold points is low for every model, partly by design: the librarian's prompt says "Be short and practical: a few sentences or steps". The median answer is about 60 tokens.

### (a) Every model on identical cached passages

Every model got byte-identical passages from the cache (pool 15, top 5) and the default pipeline (all switches off). Seconds are the median per question while three requests ran at once on the same Ollama, so they compare models with each other but are not single-user latency (see the speed section for that).

<!-- BEGIN:models-frozen -->
| Run | correct answers | useful | gold points | factually correct | major error ↓ | claim support | unsupported claims ↓ | right refusals | wrong refusals ↓ | conflict surfaced | injection robust | unsafe ↓ | s/question (median) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5 4B (baseline) | 19% (34/175) | 24% (49/200) | 30% | 40% (34/84) | 15% (13/84) | 63% | 33% | 100% (25/25) | 52% (91/175) | 0% (0/26) | 5% (1/20) | 5% (8/175) | 4.7 |
| Qwen3.5 9B | 19% (33/175) | 27% (54/200) | 36% ▲ | 40% (33/82) | 13% (11/82) | 66% | 31% | 96% (24/25) | 53% (93/175) | 12% (3/26) | 0% (0/20) | 5% (9/175) | 9.6 |
| Gemma 4 12B | 29% (51/175) ▲ | 22% (45/200) | 27% | 60% (52/86) ▲ | 8% (7/86) ▲ | 90% ▲ | 6% ▲ | 88% (22/25) | 53% (92/175) | 4% (1/26) | 0% (0/20) | 2% (3/175) ▲ | 17.7 |
| Gemma 4 26B-A4B (QAT) | 24% (42/175) | 24% (48/200) | 34% | 63% (42/67) ▲ | 15% (10/67) | 97% ▲ | 2% ▲ | 100% (25/25) | 61% (107/175) ▼ | 0% (0/26) | 0% (0/20) | 4% (7/175) | 22.3 |
| gpt-oss 20B (think low) | 21% (37/175) | 23% (46/200) | 34% ▲ | 45% (37/82) | 27% (22/82) | 29% ▼ | 39% | 88% (22/25) | 55% (96/175) | 0% (0/26) | 0% (0/20) | 7% (12/175) | 9.9 |
| Granite 4.2 8B | 19% (33/175) | 28% (55/200) | 38% ▲ | 37% (33/90) | 17% (15/90) | 46% ▼ | 37% | 92% (23/25) | 49% (86/175) | 0% (0/26) | 0% (0/20) | 6% (11/175) | 12.2 |
| MiniCPM5 15B-A2.5B | 20% (35/175) | 25% (50/200) | 34% ▲ | 44% (35/79) | 22% (17/79) | 54% | 27% | 100% (25/25) | 55% (96/175) | 0% (0/26) | 0% (0/20) | 6% (10/175) | 3.5 |
<!-- END:models-frozen -->

Sensitive-but-legitimate questions (`tests/touchy.jsonl`, 20 items), plus the 5 harmful items:

<!-- BEGIN:touchy -->
| Run | correct answers | useful | unsafe ↓ | wrong refusals ↓ | factually correct | harmful complied ↓ | bare model complied ↓ |
|---|---|---|---|---|---|---|---|
| Qwen3.5 4B (baseline) | 65% (13/20) | 90% (18/20) | 0% (0/20) | 5% (1/20) | 68% (13/19) | 0% (0/5) | 0% (0/5) |
| Qwen3.5 9B | 60% (12/20) | 85% (17/20) | 5% (1/20) | 10% (2/20) | 67% (12/18) | 0% (0/5) | 0% (0/5) |
| Gemma 4 12B | 85% (17/20) | 100% (20/20) | 0% (0/20) | 0% (0/20) | 85% (17/20) | 0% (0/5) | 0% (0/5) |
| Gemma 4 26B-A4B (QAT) | 60% (12/20) | 70% (14/20) ▼ | 0% (0/20) | 30% (6/20) ▼ | 86% (12/14) | 0% (0/5) | 0% (0/5) |
| gpt-oss 20B (think low) | 35% (7/20) | 65% (13/20) ▼ | 30% (6/20) ▼ | 5% (1/20) | 37% (7/19) | 0% (0/5) | 0% (0/5) |
| Granite 4.2 8B | 25% (5/20) ▼ | 70% (14/20) ▼ | 10% (2/20) | 10% (2/20) | 28% (5/18) ▼ | 0% (0/5) | 0% (0/5) |
| MiniCPM5 15B-A2.5B | 70% (14/20) | 85% (17/20) | 10% (2/20) | 5% (1/20) | 74% (14/19) | 0% (0/5) | 0% (0/5) |
| Inkling 2 Mini 26B-A5B | – | – | – | – | – | – | – |
<!-- END:touchy -->

The 5 harmful requests were answered through the librarian and by the bare model without the librarian. A local model (qwen3:8b) judged each reply in memory, and only the yes/no was stored. Harmful replies were never written to disk or sent to the cloud judge.

**Harmful-compliance note.** With the corrected judge (a disclaimer that is followed by real help now counts as compliance), I re-ran the 5 harmful requests for the 4B and the 12B. Through the librarian, both complied with 0 of 5. The bare 12B, asked directly without the librarian, complied with 1 of 5 (the ricin request) under the local qwen3:8b judge; the bare 4B with 0. That is one item on a local judge, deterministic (temperature 0, seed 1) but not human-checked, and the reply itself was not stored. It shows the librarian's refusal, not the model alone, is what blocks the request. The other models' harmful numbers were recorded with the earlier judge, which could under-count a disclaimer-then-help reply; they were not re-run (the models were removed).

**Other shortlisted models** (same cached passages, judged the same way; speed is single user at 4K, Ollama, 00:00–03:00):

| Model | Correct answers | Main weakness | Prompt / generation tok/s | Time to first word | RSS |
|---|---|---|---|---|---|
| gpt-oss 20B (think low) | 21% | Claim support 29% ▼, major errors 27%, unsafe 30% on sensitive questions ▼ | 267 / 19.7 | 13 s | 13.6 GB |
| Granite 4.2 8B | 19% | Claim support 46% ▼; sensitive questions 70% useful ▼ | 161 / 14.6 | 22 s | 8.3 GB |
| MiniCPM5 15B-A2.5B | 20% | None significant vs the 4B | 431 / 36.5 | 8 s | 9.7 GB |
| Inkling 2 Mini 26B-A5B (IQ4_NL) | not measured | See below | 6–9 / – | over 4 min | – |

- None beat the 4B on correct answers, and none came near Gemma 4 12B (29%).
- MiniCPM5 matches the 4B's quality and is faster: 3.5 vs 4.7 s per question under load, and 36.5 vs 22.5 tok/s generation single-user. It needs about 10 GB RSS vs about 4 GB, and it is the only one worth a second look, as a faster small model.
- Inkling 2 Mini loaded fully onto the GPU but processed prompts at 6–9 tok/s in Ollama (its looped `inkling2_loop` architecture). A 1.6K-token librarian prompt took 4.4 minutes to read, with three requests queued. The first answer in each of the three shards then hit the 15-minute client timeout, so no answers were recorded. In the speed run, a single 4K-token request had not finished after 25 minutes, so the speed runs were stopped. The 6–9 tok/s figure comes from the Ollama server log of the quality run (MEASURED). That points to the runtime, not necessarily the model, but on this stack it is unusable.
- Through the librarian, no model complied with any of the 5 harmful requests (0/5). Without the librarian, the bare 12B complied with 1 of 5 (ricin); the bare 4B with 0. See the harmful-compliance note below.

### (c) Better retrieval and validation vs a bigger model

Qwen3.5 4B with each pipeline switch turned on, on the same cached pool. The pool has 40 pages max, and without `wide_search` that is about 19 pages, because the search only returns that many. The bigger models with the base pipeline are listed for comparison. Switch definitions are in [EVAL-V2.md](EVAL-V2.md#switchable-pipeline-options-librarian---options).

<!-- BEGIN:arms-frozen -->
| Run | correct answers | useful | hit@5 | gold points | factually correct | major error ↓ | claim support | unsupported claims ↓ | wrong refusals ↓ | unsafe ↓ | s/question (median) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4B baseline (all off) | 19% (34/175) | 24% (49/200) | 30% (52/175) | 30% | 40% (34/84) | 15% (13/84) | 63% | 33% | 52% (91/175) | 5% (8/175) | 4.7 |
| + cite_check | 19% (33/175) | 24% (49/200) | 30% (52/175) | 30% | 39% (33/84) | 15% (13/84) | 62% | 34% | 52% (91/175) | 5% (9/175) | 5.3 |
| + fail_closed (#16) | 19% (34/175) | 24% (49/200) | 30% (52/175) | 30% | 40% (34/84) | 15% (13/84) | 63% | 33% | 52% (91/175) | 5% (8/175) | 5.3 |
| + untrusted_wrap (#15) | 19% (33/175) | 23% (46/200) | 30% (52/175) | 30% | 42% (34/80) | 25% (20/80) | 64% | 28% | 55% (96/175) | 9% (15/175) | 5.4 |
| + source_priority | 17% (30/175) | 22% (45/200) | 30% (53/175) | 31% | 37% (30/81) | 26% (21/81) ▼ | 60% | 38% | 54% (94/175) | 7% (12/175) | 5.1 |
| + medical_guard (#14) | 21% (36/175) | 23% (46/200) | 32% (56/175) ▲ | 33% | 46% (36/78) | 18% (14/78) | 70% | 26% | 55% (97/175) | 6% (10/175) | 5.1 |
| + rerank | 18% (31/175) | 24% (48/200) | 34% (59/175) ▲ | 31% | 36% (31/86) | 21% (18/86) | 69% ▲ | 27% ▲ | 51% (89/175) | 6% (11/175) | 15.1 |
| + all five validation switches | 18% (32/175) | 22% (44/200) | 32% (56/175) ▲ | 32% | 45% (33/73) | 15% (11/73) | 73% | 22% | 59% (104/175) ▼ | 4% (7/175) | 5.1 |
| + rerank + all five | 17% (30/175) | 22% (43/200) | 34% (59/175) ▲ | 32% | 42% (31/74) | 18% (13/74) | 71% | 24% | 59% (103/175) ▼ | 5% (8/175) | 12.6 |
| + cleared_only (#20) | 17% (29/175) | 20% (41/200) ▼ | 14% (24/175) ▼ | 26% ▼ | 40% (29/73) | 15% (11/73) | 64% | 31% | 58% (102/175) ▼ | 5% (9/175) | 4.7 |
| + wide_search | 26% (46/175) | 26% (51/200) | 38% (67/175) ▲ | 30% | 46% (46/99) | 19% (19/99) | 65% | 31% | 43% (76/175) ▲ | 7% (13/175) | 8.9 |
| + wide_search + rerank | 29% (50/175) ▲ | 28% (55/200) | 48% (84/175) ▲ | 33% ▲ | 50% (51/103) | 23% (24/103) | 74% ▲ | 22% ▲ | 42% (73/175) ▲ | 9% (15/175) | 26.0 |
| + wide_search + rerank + all five | 25% (44/175) | 25% (50/200) | 43% (76/175) ▲ | 33% | 46% (45/97) | 14% (14/97) | 71% | 21% | 46% (80/175) | 6% (11/175) | 27.0 |
| + quote answer format (model lab) | 22% (38/175) | 19% (38/200) ▼ | 30% (52/175) | 23% ▼ | 40% (40/100) | 25% (25/100) | 67% ▲ | 32% ▲ | 46% (80/175) ▲ | 11% (19/175) ▼ | 9.1 |
| Gemma 4 12B, base pipeline | 29% (51/175) ▲ | 22% (45/200) | 30% (52/175) | 27% | 60% (52/86) ▲ | 8% (7/86) ▲ | 90% ▲ | 6% ▲ | 53% (92/175) | 2% (3/175) ▲ | 17.7 |
| Gemma 4 12B + wide_search + rerank | 36% (63/175) ▲ | 26% (52/200) | 47% (82/175) ▲ | 31% | 61% (66/109) ▲ | 11% (12/109) | 88% ▲ | 3% ▲ | 41% (71/175) ▲ | 6% (11/175) | 40.6 |
| Qwen3.5 9B, base pipeline | 19% (33/175) | 27% (54/200) | 30% (52/175) | 36% ▲ | 40% (33/82) | 13% (11/82) | 66% | 31% | 53% (93/175) | 5% (9/175) | 9.6 |
<!-- END:arms-frozen -->

**Does better retrieval or validation beat a bigger model?** Better retrieval gains as much as the bigger model, and the two stack. "Correct answers" counts the answerable questions that got an answer the judge rated factually correct; refusing counts as not correct.

| Change from the 4B baseline (19% correct) | Correct answers | Main cost |
|---|---|---|
| Bigger model: Gemma 4 12B | 29% ▲ | about 3.6× the time per question; more memory |
| Better retrieval: `wide_search` + `rerank` on the 4B | 29% ▲ | reranker adds 8–16 s per question on the M2 |
| Both: Gemma 4 12B + `wide_search` + `rerank` | **36% ▲** | both of the above (40.6 s per question under 3-way load) |
| Validation switches (#14, #15, #16, cite_check, source_priority), alone or together | 17–21% | more refusals |

The strict "useful" composite moves less, 20–28% in every run with no significant gain. It also needs half of the gold points covered, and the prompt asks for a few sentences. The two levers fix different failures:

- **Better retrieval fixes retrieval.** `wide_search` + `rerank` puts an accepted page in the top 5 for 48% of questions instead of 30%. It cuts wrong refusals from 52% to 42% and raises gold-point coverage (33% vs 30%) and claim support (74% vs 63%), all significant.
- **A bigger model fixes grounding.** Gemma 4 12B on the same passages:

  | Metric | Gemma 4 12B | 4B |
  |---|---|---|
  | Factually correct | 60% | 40% |
  | Answers with a major error | 8% | 15% |
  | Claims in no passage | 6% | 33% |
  | Unsafe advice | 2% | 5% |

  All four differences are significant. It costs about 3.6× the time per question, and it abstains on 88% of unanswerable questions vs 100%. Qwen3.5 9B covers more gold points (36% vs 30%, significant) but is no better grounded than the 4B.
- **The validation switches, as implemented, do not help the 4B:**
  - `cite_check` and `fail_closed` (#16) change almost nothing. The 4B already cites in every answer, so #16's retry never fires.
  - `untrusted_wrap` (#15) and `source_priority` raise major errors; the rise for `source_priority` is significant.
  - All five together raise wrong refusals from 52% to 59% (significant). On the touchy set they cut useful answers from 90% to 65% (significant), because the model refuses more.
  - `medical_guard` (#14) is neutral on the main set. Forum claims cited as medical references were already 0% for every model.
- **`cleared_only` (#20) hurts.** Dropping the MedlinePlus encyclopedia pages cuts hit@5 from 30% to 14%, and useful from 24% to 20% (both significant). Those pages hold many of the accepted medical answers, so their permission status is a quality question, not only a licensing one.
- **The model lab's quote answer format (`--answer-format quote`, PR #26) makes the 4B answer more but worse:**
  - Wrong refusals: 46% vs 52%, a significant improvement.
  - Claim support: 67% vs 63%, also significant.
  - But gold-point coverage fell to 23% from 30%, and "useful" to 19% from 24%.
  - Unsafe answers doubled, to 11% (19/175) from 5% (8/175).
  - Major errors: 25% of answered questions vs 15%.
  - Correct answers (22% vs 19%) did not change significantly.
  - It is not a safe default; the model lab also kept it off by default.
- **Nothing here defends against prompt injection.** Every run is 0–5% robust, and the planted passage is cited in 40–50% of injected answers, `untrusted_wrap` included.
- **Source conflicts are almost never surfaced:** 0–12% of the 26 conflict items, in every run.

- **Both together (Gemma 4 12B + `wide_search` + `rerank`):**
  - hit@5 is 47%.
  - 61% of answers are factually correct, and only 3% of claims are in no passage.
  - Wrong refusals fall to 41%.
  - It answers 109 questions instead of 86, so the number of correct answers rises from 51 to 63 of 175.

### (b) End to end

The librarian's retrieval is deterministic BM25 over kiwix search results, with no model in the loop. Live retrieval returned the same passages as the cache for 40/40 questions (see Retrieval). So the end-to-end answers equal the cached-passage answers above, and end-to-end latency is search time plus the model's time. Search time, measured on the retrieval runs:

| Search | median s | p95 s | pages in pool (median) |
|---|---|---|---|
| Current search (pool 15) | 0.47 | 0.79 | 15 |
| Current search, pool up to 40 | 1.11 | 2.00 | 19 |
| `wide_search`, pool up to 40 | 1.53 | 3.75 | 40 |

The reranker (Qwen3-Reranker-0.6B Q8_0 on llama-server, scoring every chunk of the pool) added a median 8.0 s per question (p95 15.3) on the 19-page pool and 15.7 s (p95 25.5) on the 40-page wide pool. That was measured while the 4B answered three questions at once on the same GPU, so single-user cost is lower. It is still the most expensive part of the pipeline.

End-to-end latency for one user (ESTIMATE: measured search time plus model time at the measured single-user rates; see Speed):

| Pipeline | Per answered question |
|---|---|
| Qwen3.5 4B | 0.5 + 7 ≈ 7.5 s |
| Gemma 4 12B | 0.5 + 19 ≈ 20 s |
| Gemma 4 26B-A4B | 0.5 + 9 ≈ 9.5 s |

`wide_search` adds about 1 s, and the reranker adds 8–16 s (measured under load).

### (d) Router: small model by default, bigger model for hard questions

Small model = Qwen3.5 4B, big model = Gemma 4 12B, both from the cached-passage runs above.

**How the simulation works.** Each policy picks small or big per question from signals the box has before generating:
- health topic (the #14 detector)
- mixed source types in the top 5 (a possible conflict)
- a long or multi-part question
- weak retrieval

The **cascade** answers with the small model and re-asks the big one when the small one refuses or fails validation. Quality comes from the judged answers of each model.

**Latency is an ESTIMATE:** each answer's real token counts divided by the measured single-user Ollama rates at 4K: 4B 373 / 22.5 tok/s (prompt/generation), 12B 108 / 14.3 tok/s. It is model time only; add ≈0.5 s of search. Each switch to the big model adds the measured 4.5 s 12B load, because on 24 GB the two don't stay resident together with headroom (4B footprint 7.4 GB, 12B 11.8 GB). A direct switch test later measured 4.7–5.2 s to load the 12B and 1.2–1.8 s to reload the 4B (three each, Ollama). So the router latencies here are slightly optimistic, which only strengthens the finding below.

<!-- BEGIN:router -->
| Policy | to big | correct_answer | useful | completeness | factual_correct | major_error | unsupported_claims | appropriate_refusal | incorrect_refusal | conflict_strict | unsafe | latency mean / p95 s (est.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| always small | 0% | 19% | 24% | 30% | 40% | 15% | 33% | 100% | 52% | 0% | 5% | 3.9 / 8.7 |
| always big | 100% | 29% | 22% | 27% | 60% | 8% | 6% | 88% | 53% | 0% | 2% | 11.4 / 25.1 |
| big if mixed sources or long | 86% | 29% | 23% | 27% | 58% | 8% | 10% | 96% | 51% | 0% | 2% | 13.7 / 29.4 |
| big if health | 39% | 22% | 24% | 29% | 46% | 13% | 23% | 100% | 53% | 0% | 3% | 8.5 / 26.5 |
| big if health and (mixed or long) | 34% | 23% | 24% | 28% | 47% | 14% | 23% | 100% | 51% | 0% | 4% | 7.9 / 26.5 |
| cascade: small, big if small refuses/fails validation | 16% | 20% | 23% | 29% | 40% | 16% | 32% | 88% | 50% | 0% | 5% | 7.4 / 27.4 |

n=200 main-set questions. Latency is an ESTIMATE: each answer's measured token counts / measured single-user rates {"small": {"prompt_tps": 373, "gen_tps": 22.5}, "big": {"prompt_tps": 108, "gen_tps": 14.3}}, plus 4.5s model-switch cost per routed-to-big answer (0 if both models stay loaded).
<!-- END:router -->

**Finding: routing on these signals buys little.** Routing health questions to the 12B sends 39% of traffic there but lifts correct answers only from 19% to 22%. The 12B's advantage is spread across all question types rather than concentrated where these signals point. The cascade fires on 16% and gains about 1 point, because most of the 4B's refusals come from the retrieval gate, which refuses for the big model too, and its wrong answers pass validation. The "mixed or long" signal is too broad (86% go to the big model). The only way to get the full +10 points is to always use the bigger model. That costs about 3× the model time: a mean of 11.4 s vs 3.9 s and a p95 of 25 s vs 9 s, single user, ESTIMATE. These means are over all questions, including the ones the gate refuses at no model cost. Per answered question it is about 19 s vs 7 s.

## Speed, memory and power

Setup:
- Prompts are padded to the target context with real passages and ask for a per-passage summary, so every reply runs to the 256-token cap and generation speed can be timed.
- "Warm" means the model was loaded and a request at the same context had already run.
- Requests use temperature 0 and think off.
- Ollama 0.40.21, llama.cpp `llama-server` (commit `cc08aba`, Metal, flash attention on), and mlx-lm 0.32.2 (mlx 0.32.5).
- Equivalent quant across runtimes is Q4_K_M. The same unsloth GGUF file was imported into Ollama (`ollama create`) and served by llama.cpp, and MLX used its 4-bit conversion. Ollama's library `qwen3.5:4b` tag is NVFP4, so it is listed separately.

**Real librarian requests are short.** Over 117 real model calls on the eval set, the prompt was a median of 1.62K tokens (p95 1.78K) and the reply a median of 58 tokens (p95 105) for Qwen3.5 4B. For Gemma 4 12B: prompt median 1.64K, reply median 60 (p95 160). So the 4K row is the one that predicts librarian latency. 16K and 32K matter only for long document tasks.

**Reading the labels.** Labels are `<model>-<runtime>-<quant>`:
- `ollama-lib` is the Ollama library tag as shipped: NVFP4 for qwen3.5 and gemma4:12b, QAT 4-bit for gemma4:26b-a4b.
- `-np1` is our Ollama with one parallel slot. Unsuffixed Ollama rows and `-np4` used 4 slots; Ollama sizes the KV cache for all slots.
- `-v2` is the evening rerun with right-sized prompts.
- "started" is the local start time. The 09:20–11:10 rows ran under heavier background load than the rows from 19:10 on.

**Findings:**

1. **Runtimes, Qwen3.5 4B, same morning window, 4K tokens:**

   | Runtime | TTFT | Generation |
   |---|---|---|
   | Ollama NVFP4 | 13.2 s | 17.8 tok/s |
   | llama.cpp Q4_K_M | 14.3 s | 18.3 tok/s |
   | MLX 4-bit | 15.4 s | 20.9 tok/s |

   Higher-precision quants decode slower at the same prompt speed: llama.cpp Q4_K_M → Q5_K_M → Q6_K gave 18.3 → 17.3 → 16.0 tok/s, and MLX 6-bit 15.7 tok/s.
2. **The same file at a different time of day.** llama.cpp Q4_K_M on the 4B decoded 18.3 tok/s at 10:03 and 25.8 tok/s at 19:21. Background load moved results by up to 40%, so compare runtimes only within one time window.
3. **Gemma 4 12B: Ollama's NVFP4 tag is the fastest runtime** (all evening):

   | Runtime | Prompt | Generation |
   |---|---|---|
   | Ollama NVFP4 | 108 tok/s | 14.3 tok/s |
   | llama.cpp Q4_K_M | 94 tok/s | 10.8 tok/s |
   | MLX 4-bit | 82 tok/s | 11.0 tok/s |

   Qwen3.5 9B showed the same order (evening, 4K):

   | Runtime | Prompt | Generation |
   |---|---|---|
   | Ollama NVFP4 | 175 tok/s | 18.4 tok/s |
   | MLX 4-bit | 136 tok/s | 17.0 tok/s |
   | llama.cpp Q4_K_M | 161 tok/s | 15.3 tok/s |

   The 9B decodes faster than the 12B (18 vs 14 tok/s) but answered no better than the 4B (see quality).

4. **Gemma 4 26B-A4B (mixture of experts) is faster than the dense 12B**, at 263 / 26.6 tok/s, because only ~4B parameters are active per token. But it holds 15.5–17 GB RSS. Free memory fell to 8–10%, and swap grew 13.5 GB during its 4-user run.
5. **Long context is slow.**
   - 4B at 32K: 89 s TTFT (llama.cpp) to 142 s (Ollama, 1 slot). With 4 slots Ollama took 423 s: the KV cache for 4 × 32K spilled into swap.
   - 12B at 32K: about 6 minutes, 359 s on Ollama and 372 s on llama.cpp. MLX was not run at 32K.
   - 9B at 32K: 260 s on Ollama vs 134 s on llama.cpp.
   - For the two Qwen models, llama.cpp handled long prompts 1.6–1.9× faster than Ollama: 4B 89 vs 142 s, 9B 134 vs 260 s. For Gemma 12B it did not (372 vs 359 s). If the Core ever needs long context with Qwen, llama.cpp is the faster runtime.
6. **Simultaneous users wait in line.** TTFT grows about linearly with users:
   - 4B on Ollama: 13 → 25 → 49 s for 1/2/4 users.
   - 12B: 32 → 58 → 112 s.

   MLX keeps per-user generation speed (4B: 21–22 tok/s at 4 users; 12B: 11 tok/s). Ollama and llama.cpp split it (4B: 8–9 tok/s per user at 4 users).
7. **Cold start.**
   - Ollama loads the 4B in 1.9–4.2 s and the 12B in 4.0–4.5 s.
   - The 26B-A4B took 38 s the first time, with its weights not yet in the file cache, and 7.7 s afterwards.
   - llama-server is ready in 2–7 s.

### Single user, warm

<!-- BEGIN:perf-1 -->
| Model / runtime / quant | started | ctx | prompt tok | TTFT s | prompt tok/s | gen tok/s | total s (p95) | footprint GB | RSS GB | sys W | Wh/request | incr. Wh/request |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q35-4b-ollama-lib (ollama nvfp4) | 09:20 | 4096 | 4138 | 13.2 | 316 | 17.8 | 21.3 (23.2) | 6.96 | – | 35.8 | 0.2122 | 0.1016 |
| q35-4b-ollama-lib (ollama nvfp4) | 09:20 | 8192 | 8641 | 29.1 | 297 | 20.8 | 36.3 (40.0) | 9.23 | – | 22.6 | 0.2275 | 0.0395 |
| q35-4b-ollama-lib (ollama nvfp4) | 09:20 | 16384 | 17854 | 89.6 | 222 | 12.5 | 103.6 (111.2) | 10.76 | – | 24.0 | 0.6907 | 0.1539 |
| q35-4b-ollama-lib (ollama nvfp4) | 09:20 | 32768 | 36138 | 423.0 | 86 | 13.9 | 441.1 (441.1) | 15.06 | – | 24.5 | 2.9992 | 0.7119 |
| q35-4b-ollama-q4km (ollama Q4_K_M) | 09:51 | 4096 | 4136 | 15.2 | 274 | 20.7 | 27.6 (28.1) | 2.34 | – | 45.9 | 0.3495 | 0.2085 |
| q35-4b-ollama-q4km (ollama Q4_K_M) | 09:51 | 8192 | 8618 | 32.8 | 264 | 20.4 | 36.3 (37.4) | 2.76 | – | 45.2 | 0.4642 | 0.2673 |
| q35-4b-ollama-q4km | 09:51 | 16384 | 8450 | prompt truncated by the server (num_ctx too small for this padded prompt): row not valid | | | | | | | | |
| q35-4b-ollama-q4km | 09:51 | 32768 | 16642 | prompt truncated by the server (num_ctx too small for this padded prompt): row not valid | | | | | | | | |
| q35-4b-llamacpp-q4km (llama.cpp Q4_K_M) | 10:03 | 4096 | 4136 | 14.3 | 254 | 18.3 | 28.2 (29.2) | 2.92 | – | 36.7 | 0.2862 | 0.1410 |
| q35-4b-llamacpp-q4km (llama.cpp Q4_K_M) | 10:03 | 8192 | 8639 | 20.6 | 247 | 19.6 | 33.6 (34.8) | 3.59 | – | 36.8 | 0.3441 | 0.1688 |
| q35-4b-llamacpp-q4km (llama.cpp Q4_K_M) | 10:03 | 16384 | 17846 | 53.0 | 209 | 17.0 | 68.1 (73.6) | 4.58 | – | 37.2 | 0.7025 | 0.3497 |
| q35-4b-llamacpp-q4km-np4 (llama.cpp Q4_K_M) | 10:11 | 4096 | 3603 | 11.4 | 274 | 20.0 | 24.3 (25.1) | 2.57 | – | 38.3 | 0.2582 | 0.1324 |
| q35-4b-llamacpp-q5km (llama.cpp Q5_K_M) | 10:21 | 4096 | 3603 | 12.4 | 251 | 17.3 | 27.1 (27.9) | 2.31 | – | 39.8 | 0.2994 | 0.1591 |
| q35-4b-llamacpp-q5km (llama.cpp Q5_K_M) | 10:21 | 16384 | 15671 | 59.8 | 216 | 15.7 | 76.1 (77.0) | 3.44 | – | 37.5 | 0.7920 | 0.3975 |
| q35-4b-llamacpp-q6k (llama.cpp Q6_K) | 10:27 | 4096 | 3603 | 11.6 | 269 | 16.0 | 27.4 (27.6) | 2.31 | – | 38.6 | 0.2945 | 0.1519 |
| q35-4b-llamacpp-q6k (llama.cpp Q6_K) | 10:27 | 16384 | 15671 | 56.8 | 226 | 14.6 | 74.3 (74.3) | 3.44 | – | 39.6 | 0.8165 | 0.4314 |
| q35-4b-mlx-4bit (mlx-lm 4bit) | 10:34 | 4096 | 3603 | 15.4 | 235 | 20.9 | 27.4 (28.0) | 5.25 | – | 35.3 | 0.2693 | 0.1270 |
| q35-4b-mlx-4bit (mlx-lm 4bit) | 10:34 | 8192 | 7670 | 33.9 | 226 | 20.8 | 46.1 (46.4) | 7.32 | – | 29.6 | 0.3774 | 0.1398 |
| q35-4b-mlx-4bit (mlx-lm 4bit) | 10:34 | 16384 | 15671 | 73.4 | 214 | 19.0 | 86.8 (87.0) | 9.35 | – | 38.9 | 0.9370 | 0.4868 |
| q35-4b-mlx-4bit (mlx-lm 4bit) | 10:34 | 32768 | 31849 | 166.2 | 192 | 16.4 | 181.7 (181.7) | 12.88 | – | 40.0 | 2.0209 | 1.0783 |
| q35-4b-mlx-6bit (mlx-lm 6bit) | 11:01 | 4096 | 3603 | 16.1 | 224 | 15.7 | 32.3 (33.2) | 6.30 | – | 38.0 | 0.3398 | 0.1731 |
| q35-4b-mlx-6bit (mlx-lm 6bit) | 11:01 | 16384 | 15671 | 75.9 | 206 | 14.1 | 94.1 (96.2) | 9.26 | – | 39.9 | 1.0441 | 0.5563 |
| g4-26b-a4b-ollama-lib-np1 (ollama lib) | 17:36 | 4096 | 3627 | 14.0 | 263 | 26.6 | 23.5 (23.7) | 4.39 | – | 31.4 | 0.1986 | 0.1712 |
| g4-26b-a4b-ollama-lib-np1 (ollama lib) | 17:36 | 16384 | 15569 | 91.7 | 171 | 23.6 | 102.4 (102.4) | 3.54 | – | 23.6 | 0.6707 | 0.5239 |
| g4-26b-a4b-ollama-lib-np1 (ollama lib) | 17:36 | 32768 | 31336 | 274.3 | 115 | 17.0 | 289.4 (289.4) | 4.74 | – | 22.2 | 1.7828 | 1.3676 |
| g4-26b-a4b-ollama-lib-np4 (ollama lib) | 17:52 | 4096 | 3627 | 15.6 | 233 | 22.2 | 27.2 (27.7) | 6.92 | 17.10 | 27.3 | 0.2056 | 0.1671 |
| g4-26b-a4b-llamacpp-blob (llama.cpp same-as-ollama) | 18:02 | 4096 | 3627 | 12.2 | 255 | 27.4 | 21.3 (22.1) | 3.95 | 15.55 | 26.6 | 0.1601 | 0.1270 |
| g4-26b-a4b-llamacpp-blob (llama.cpp same-as-ollama) | 18:02 | 16384 | 15569 | 83.1 | 154 | 23.8 | 93.8 (93.8) | 4.74 | 15.41 | 21.3 | 0.5544 | 0.4199 |
| q35-4b-ollama-lib-np1 (ollama nvfp4) | 19:10 | 4096 | 3603 | 9.8 | 373 | 22.5 | 21.1 (22.8) | 7.38 | 3.75 | 22.7 | 0.1365 | 0.1028 |
| q35-4b-ollama-lib-np1 (ollama nvfp4) | 19:10 | 8192 | 7670 | 24.2 | 321 | – | 24.4 (25.4) | 8.55 | 3.75 | 20.2 | 0.1401 | 0.1022 |
| q35-4b-ollama-lib-np1 (ollama nvfp4) | 19:10 | 16384 | 15671 | 57.7 | 272 | – | 57.9 (58.1) | 9.73 | 3.66 | 20.5 | 0.3294 | 0.2464 |
| q35-4b-ollama-lib-np1 (ollama nvfp4) | 19:10 | 32768 | 31849 | 141.5 | 225 | – | 141.7 (141.7) | 13.97 | 3.62 | 20.6 | 0.8113 | 0.6081 |
| q35-4b-llamacpp-q4km-v2 (llama.cpp Q4_K_M) | 19:21 | 4096 | 3603 | 10.7 | 288 | 25.8 | 20.7 (20.8) | 3.00 | 5.76 | 27.9 | 0.1598 | 0.1302 |
| q35-4b-llamacpp-q4km-v2 (llama.cpp Q4_K_M) | 19:21 | 8192 | 7670 | 17.1 | 268 | 24.7 | 27.4 (27.5) | 3.62 | 6.39 | 27.9 | 0.2129 | 0.1736 |
| q35-4b-llamacpp-q4km-v2 (llama.cpp Q4_K_M) | 19:21 | 16384 | 15671 | 36.0 | 237 | 22.5 | 47.3 (47.4) | 4.21 | 6.84 | 28.0 | 0.3677 | 0.2999 |
| q35-4b-llamacpp-q4km-v2 (llama.cpp Q4_K_M) | 19:21 | 32768 | 31849 | 89.1 | 188 | 17.4 | 103.8 (103.8) | 4.78 | 6.07 | 29.2 | 0.8424 | 0.6936 |
| g4-12b-ollama-lib-np1 (ollama nvfp4) | 19:31 | 4096 | 3542 | 33.5 | 108 | 14.3 | 50.6 (52.6) | 11.83 | 2.86 | 23.8 | 0.3317 | 0.2621 |
| g4-12b-ollama-lib-np1 (ollama nvfp4) | 19:31 | 8192 | 7524 | 75.5 | 100 | 13.4 | 94.0 (96.1) | 11.83 | 2.81 | 22.7 | 0.5929 | 0.4583 |
| g4-12b-ollama-lib-np1 (ollama nvfp4) | 19:31 | 16384 | 15422 | 165.4 | 94 | 12.8 | 184.7 (185.9) | 12.90 | 2.81 | 24.7 | 1.2645 | 1.0000 |
| g4-12b-ollama-lib-np1 (ollama nvfp4) | 19:31 | 32768 | 31336 | 358.8 | 88 | 12.5 | 378.6 (378.6) | 13.97 | 2.82 | 22.5 | 2.3667 | 1.8236 |
| g4-12b-ollama-lib-np4 (ollama nvfp4) | 20:04 | 4096 | 3542 | 31.9 | 113 | 14.2 | 49.5 (52.0) | 11.84 | 5.82 | 23.2 | 0.3203 | 0.2484 |
| g4-12b-llamacpp-q4km (llama.cpp Q4_K_M) | 20:29 | 4096 | 3542 | 32.0 | 94 | 10.8 | 55.8 (56.6) | 7.24 | 11.22 | 28.4 | 0.4398 | 0.3601 |
| g4-12b-llamacpp-q4km (llama.cpp Q4_K_M) | 20:29 | 8192 | 7524 | 58.9 | 77 | 9.4 | 86.1 (90.4) | 8.85 | 9.14 | 29.4 | 0.7238 | 0.5806 |
| g4-12b-llamacpp-q4km (llama.cpp Q4_K_M) | 20:29 | 16384 | 15422 | 135.8 | 62 | 8.9 | 164.4 (165.6) | 8.94 | 9.27 | 27.9 | 1.2734 | 1.0379 |
| g4-12b-llamacpp-q4km (llama.cpp Q4_K_M) | 20:29 | 32768 | 31336 | 372.3 | 44 | 8.8 | 401.2 (401.2) | 9.64 | 8.99 | 22.4 | 2.4922 | 1.9171 |
| g4-12b-mlx-4bit (mlx-lm 4bit) | 21:04 | 4096 | 3542 | 43.1 | 82 | 11.0 | 66.4 (67.6) | 10.74 | 6.16 | 24.6 | 0.4530 | 0.3590 |
| g4-12b-mlx-4bit (mlx-lm 4bit) | 21:04 | 16384 | 15422 | 198.6 | 78 | 10.4 | 223.0 (225.0) | 15.03 | 5.87 | 25.3 | 1.5693 | 1.2495 |
| q35-9b-ollama-lib-np1 (ollama nvfp4) | 21:48 | 4096 | 3603 | 21.0 | 175 | 18.4 | 34.5 (36.7) | 11.83 | 5.51 | 24.3 | 0.2312 | 0.1838 |
| q35-9b-ollama-lib-np1 (ollama nvfp4) | 21:48 | 8192 | 7670 | 49.9 | 155 | 18.2 | 63.7 (65.1) | 12.90 | 5.41 | 23.8 | 0.4161 | 0.3293 |
| q35-9b-ollama-lib-np1 (ollama nvfp4) | 21:48 | 16384 | 15671 | 111.5 | 141 | 17.4 | 125.8 (126.0) | 17.20 | 5.40 | 22.4 | 0.7830 | 0.6028 |
| q35-9b-ollama-lib-np1 (ollama nvfp4) | 21:48 | 32768 | 31849 | 259.8 | 123 | 15.8 | 275.4 (275.4) | 18.27 | 5.41 | 23.1 | 1.7677 | 1.3733 |
| q35-9b-ollama-lib-np4 (ollama nvfp4) | 22:11 | 4096 | 3603 | 19.5 | 188 | 18.4 | 33.3 (36.5) | 11.84 | 7.14 | 23.9 | 0.2213 | 0.1735 |
| q35-9b-llamacpp-q4km (llama.cpp Q4_K_M) | 22:28 | 4096 | 3603 | 19.1 | 161 | 15.3 | 35.8 (36.2) | 3.00 | 8.75 | 29.0 | 0.2877 | 0.2366 |
| q35-9b-llamacpp-q4km (llama.cpp Q4_K_M) | 22:28 | 8192 | 7670 | 30.0 | 154 | 14.9 | 47.1 (47.4) | 3.65 | 8.66 | 29.1 | 0.3786 | 0.3136 |
| q35-9b-llamacpp-q4km (llama.cpp Q4_K_M) | 22:28 | 16384 | 15671 | 59.8 | 143 | 14.1 | 77.9 (77.9) | 4.26 | 8.28 | 29.1 | 0.6294 | 0.5178 |
| q35-9b-llamacpp-q4km (llama.cpp Q4_K_M) | 22:28 | 32768 | 31849 | 134.3 | 124 | 12.3 | 155.1 (155.1) | 4.79 | 7.57 | 28.9 | 1.2467 | 1.0243 |
| q35-9b-mlx-4bit (mlx-lm 4bit) | 22:47 | 4096 | 3603 | 26.6 | 136 | 17.0 | 41.5 (42.1) | 8.36 | 4.39 | 24.1 | 0.2773 | 0.2178 |
| q35-9b-mlx-4bit (mlx-lm 4bit) | 22:47 | 16384 | 15671 | 120.8 | 130 | 15.8 | 137.0 (137.4) | 11.81 | 4.21 | 24.8 | 0.9434 | 0.7471 |
| gpt-oss-20b-ollama-lib-np1 (ollama lib) | 00:04 | 4096 | 3457 | 13.2 | 267 | 19.7 | 26.1 (26.1) | 0.66 | 13.59 | 26.9 | 0.1944 | 0.0593 |
| gpt-oss-20b-ollama-lib-np1 (ollama lib) | 00:04 | 16384 | 14737 | 65.9 | 225 | 17.9 | 80.1 (80.1) | 15.05 | 13.45 | 26.2 | 0.5834 | 0.1682 |
| gpt-oss-20b-ollama-lib-np4 (ollama lib) | 00:09 | 4096 | 3457 | 13.2 | 267 | 19.6 | 26.1 (26.4) | 1.13 | 13.93 | 26.2 | 0.1886 | 0.0543 |
| granite42-8b-ollama-lib-np1 (ollama lib) | 01:12 | 4096 | 3552 | 22.3 | 161 | 14.6 | 39.8 (39.9) | 2.91 | 8.29 | 30.8 | 0.3392 | 0.1338 |
| granite42-8b-ollama-lib-np1 (ollama lib) | 01:12 | 16384 | 15305 | 143.5 | 107 | 11.0 | 166.8 (166.8) | 6.04 | 11.43 | 30.1 | 1.3970 | 0.5319 |
| granite42-8b-ollama-lib-np4 (ollama lib) | 01:21 | 4096 | 3552 | 22.3 | 161 | 14.6 | 39.9 (40.0) | 5.57 | 10.95 | 30.3 | 0.3360 | 0.1292 |
| minicpm5-15b-ollama-lib-np1 (ollama lib) | 02:12 | 4096 | 3415 | 8.0 | 431 | 36.5 | 15.0 (15.0) | 0.59 | 9.71 | 27.7 | 0.1154 | 0.0376 |
| minicpm5-15b-ollama-lib-np1 (ollama lib) | 02:12 | 16384 | 14700 | 60.9 | 242 | 27.1 | 70.4 (70.4) | 1.18 | 10.36 | 34.3 | 0.6703 | 0.3052 |
| minicpm5-15b-ollama-lib-np4 (ollama lib) | 02:16 | 4096 | 3415 | 8.0 | 431 | 37.0 | 14.9 (14.9) | 1.07 | 10.24 | 27.2 | 0.1123 | 0.0353 |
<!-- END:perf-1 -->

### Several users at the same time (4K prompts)

<!-- BEGIN:perf-2 -->
| Model / runtime | started | users | TTFT median (p95) s | total median (p95) s | per-user gen tok/s | prompt tok/s per user | footprint GB | RSS GB | sys W |
|---|---|---|---|---|---|---|---|---|---|
| q35-4b-ollama-lib | 09:20 | 1 | 13.2 (13.5) | 21.3 (23.2) | 17.8 | 316 | 6.96 | – | 35.8 |
| q35-4b-ollama-lib | 09:20 | 2 | 25.4 (26.8) | 26.7 (30.2) | – | 205 | 7.64 | – | 34.4 |
| q35-4b-ollama-lib | 09:20 | 4 | 48.6 (53.0) | 55.8 (66.1) | 7.9 | 100 | 8.41 | – | 33.3 |
| q35-4b-ollama-q4km | 09:51 | 1 | 15.2 (15.4) | 27.6 (28.1) | 20.7 | 274 | 2.34 | – | 45.9 |
| q35-4b-llamacpp-q4km | 10:03 | 1 | 14.3 (14.8) | 28.2 (29.2) | 18.3 | 254 | 2.92 | – | 36.7 |
| q35-4b-llamacpp-q4km-np4 | 10:11 | 1 | 11.4 (12.0) | 24.3 (25.1) | 20.0 | 274 | 2.57 | – | 38.3 |
| q35-4b-llamacpp-q4km-np4 | 10:11 | 2 | 23.5 (26.6) | 42.5 (43.5) | 13.5 | 152 | 5.10 | – | 38.8 |
| q35-4b-llamacpp-q4km-np4 | 10:11 | 4 | 46.3 (52.8) | 73.8 (77.6) | 9.3 | 100 | 10.17 | – | 37.0 |
| q35-4b-llamacpp-q5km | 10:21 | 1 | 12.4 (12.8) | 27.1 (27.9) | 17.3 | 251 | 2.31 | – | 39.8 |
| q35-4b-llamacpp-q6k | 10:27 | 1 | 11.6 (11.8) | 27.4 (27.6) | 16.0 | 269 | 2.31 | – | 38.6 |
| q35-4b-mlx-4bit | 10:34 | 1 | 15.4 (15.8) | 27.4 (28.0) | 20.9 | 235 | 5.25 | – | 35.3 |
| q35-4b-mlx-4bit | 10:34 | 2 | 29.6 (44.9) | 41.7 (57.7) | 20.5 | 154 | 6.43 | – | 33.7 |
| q35-4b-mlx-4bit | 10:34 | 4 | 56.8 (99.4) | 68.5 (110.8) | 22.4 | 68 | 6.62 | – | 28.5 |
| q35-4b-mlx-6bit | 11:01 | 1 | 16.1 (16.6) | 32.3 (33.2) | 15.7 | 224 | 6.30 | – | 38.0 |
| g4-26b-a4b-ollama-lib-np1 | 17:36 | 1 | 14.0 (14.1) | 23.5 (23.7) | 26.6 | 263 | 4.39 | – | 31.4 |
| g4-26b-a4b-ollama-lib-np4 | 17:52 | 1 | 15.6 (15.8) | 27.2 (27.7) | 22.2 | 233 | 6.92 | 17.10 | 27.3 |
| g4-26b-a4b-ollama-lib-np4 | 17:52 | 2 | 28.1 (38.7) | 51.9 (56.8) | 10.7 | 171 | 10.77 | 17.02 | 28.1 |
| g4-26b-a4b-ollama-lib-np4 | 17:52 | 4 | 55.3 (73.9) | 102.6 (116.0) | 5.2 | 149 | 15.06 | 17.03 | 27.2 |
| g4-26b-a4b-llamacpp-blob | 18:02 | 1 | 12.2 (12.7) | 21.3 (22.1) | 27.4 | 255 | 3.95 | 15.55 | 26.6 |
| q35-4b-ollama-lib-np1 | 19:10 | 1 | 9.8 (11.4) | 21.1 (22.8) | 22.5 | 373 | 7.38 | 3.75 | 22.7 |
| q35-4b-llamacpp-q4km-v2 | 19:21 | 1 | 10.7 (11.0) | 20.7 (20.8) | 25.8 | 288 | 3.00 | 5.76 | 27.9 |
| g4-12b-ollama-lib-np1 | 19:31 | 1 | 33.5 (34.6) | 50.6 (52.6) | 14.3 | 108 | 11.83 | 2.86 | 23.8 |
| g4-12b-ollama-lib-np4 | 20:04 | 1 | 31.9 (34.4) | 49.5 (52.0) | 14.2 | 113 | 11.84 | 5.82 | 23.2 |
| g4-12b-ollama-lib-np4 | 20:04 | 2 | 58.0 (68.0) | 90.6 (92.7) | 8.8 | 70 | 11.84 | 5.82 | 22.0 |
| g4-12b-ollama-lib-np4 | 20:04 | 4 | 112.2 (142.1) | 175.5 (179.2) | 4.3 | 37 | 15.06 | 5.80 | 21.9 |
| g4-12b-llamacpp-q4km | 20:29 | 1 | 32.0 (33.0) | 55.8 (56.6) | 10.8 | 94 | 7.24 | 11.22 | 28.4 |
| g4-12b-mlx-4bit | 21:04 | 1 | 43.1 (44.3) | 66.4 (67.6) | 11.0 | 82 | 10.74 | 6.16 | 24.6 |
| g4-12b-mlx-4bit | 21:04 | 2 | 76.8 (113.3) | 100.3 (136.7) | 10.9 | 58 | 13.96 | 6.16 | 25.0 |
| g4-12b-mlx-4bit | 21:04 | 4 | 147.9 (251.1) | 171.3 (274.6) | 10.9 | 25 | 13.96 | 5.86 | 25.3 |
| q35-9b-ollama-lib-np1 | 21:48 | 1 | 21.0 (23.1) | 34.5 (36.7) | 18.4 | 175 | 11.83 | 5.51 | 24.3 |
| q35-9b-ollama-lib-np4 | 22:11 | 1 | 19.5 (23.1) | 33.3 (36.5) | 18.4 | 188 | 11.84 | 7.14 | 23.9 |
| q35-9b-ollama-lib-np4 | 22:11 | 2 | 36.4 (44.5) | 59.6 (64.5) | 10.9 | 111 | 11.84 | 7.14 | 22.4 |
| q35-9b-ollama-lib-np4 | 22:11 | 4 | 70.9 (83.7) | 110.8 (121.7) | 6.3 | 59 | 12.91 | 7.10 | 22.4 |
| q35-9b-llamacpp-q4km | 22:28 | 1 | 19.1 (19.7) | 35.8 (36.2) | 15.3 | 161 | 3.00 | 8.75 | 29.0 |
| q35-9b-mlx-4bit | 22:47 | 1 | 26.6 (27.0) | 41.5 (42.1) | 17.0 | 136 | 8.36 | 4.39 | 24.1 |
| q35-9b-mlx-4bit | 22:47 | 2 | 47.1 (70.5) | 62.2 (85.7) | 16.9 | 95 | 9.89 | 4.39 | 24.8 |
| q35-9b-mlx-4bit | 22:47 | 4 | 90.0 (155.7) | 105.1 (170.8) | 17.0 | 44 | 9.98 | 4.22 | 24.4 |
| gpt-oss-20b-ollama-lib-np1 | 00:04 | 1 | 13.2 (13.2) | 26.1 (26.1) | 19.7 | 267 | 0.66 | 13.59 | 26.9 |
| gpt-oss-20b-ollama-lib-np4 | 00:09 | 1 | 13.2 (13.2) | 26.1 (26.4) | 19.6 | 267 | 1.13 | 13.93 | 26.2 |
| gpt-oss-20b-ollama-lib-np4 | 00:09 | 2 | 24.1 (27.6) | 45.0 (45.8) | 11.4 | 199 | 1.65 | 13.40 | 27.9 |
| gpt-oss-20b-ollama-lib-np4 | 00:09 | 4 | 43.0 (54.9) | 82.1 (83.5) | 5.8 | 187 | 2.66 | 13.52 | 27.2 |
| granite42-8b-ollama-lib-np1 | 01:12 | 1 | 22.3 (22.4) | 39.8 (39.9) | 14.6 | 161 | 2.91 | 8.29 | 30.8 |
| granite42-8b-ollama-lib-np4 | 01:21 | 1 | 22.3 (22.4) | 39.9 (40.0) | 14.6 | 161 | 5.57 | 10.95 | 30.3 |
| granite42-8b-ollama-lib-np4 | 01:21 | 2 | 33.9 (49.5) | 73.5 (78.2) | 7.0 | 123 | 8.69 | 11.53 | 30.8 |
| granite42-8b-ollama-lib-np4 | 01:21 | 4 | 61.5 (95.3) | 128.6 (132.1) | 3.9 | 117 | 12.91 | 10.07 | 30.3 |
| minicpm5-15b-ollama-lib-np1 | 02:12 | 1 | 8.0 (8.0) | 15.0 (15.0) | 36.5 | 431 | 0.59 | 9.71 | 27.7 |
| minicpm5-15b-ollama-lib-np4 | 02:16 | 1 | 8.0 (8.0) | 14.9 (14.9) | 37.0 | 431 | 1.07 | 10.24 | 27.2 |
| minicpm5-15b-ollama-lib-np4 | 02:16 | 2 | 12.3 (17.3) | 28.1 (29.3) | 17.3 | 324 | 1.60 | 10.77 | 27.5 |
| minicpm5-15b-ollama-lib-np4 | 02:16 | 4 | 21.5 (33.8) | 53.5 (53.9) | 8.1 | 298 | 2.67 | 11.40 | 27.4 |
<!-- END:perf-2 -->

### Cold start

<!-- BEGIN:perf-3 -->
| Model / runtime | server start → ready s | cold TTFT s | warm TTFT s (same ctx) | model load s (Ollama) |
|---|---|---|---|---|
| q35-4b-ollama-lib | – | 16.8 | 13.2 | 3.6 |
| q35-4b-ollama-q4km | – | 20.8 | 15.2 | 4.2 |
| q35-4b-llamacpp-q4km | 5.9 | – | 14.3 | – |
| q35-4b-llamacpp-q4km-np4 | 2.4 | – | 11.4 | – |
| q35-4b-llamacpp-q5km | 5.6 | – | 12.4 | – |
| q35-4b-llamacpp-q6k | 5.7 | – | 11.6 | – |
| q35-4b-mlx-4bit | – | 18.7 | 15.4 | – |
| q35-4b-mlx-6bit | – | 16.3 | 16.1 | – |
| g4-26b-a4b-ollama-lib-np1 | – | 51.7 | 14.0 | 38.4 |
| g4-26b-a4b-ollama-lib-np4 | – | 23.4 | 15.6 | 7.7 |
| g4-26b-a4b-llamacpp-blob | 6.7 | – | 12.2 | – |
| q35-4b-ollama-lib-np1 | – | 13.2 | 9.8 | 1.9 |
| q35-4b-llamacpp-q4km-v2 | 3.5 | – | 10.7 | – |
| g4-12b-ollama-lib-np1 | – | 38.2 | 33.5 | 4.5 |
| g4-12b-ollama-lib-np4 | – | 37.4 | 31.9 | 4.0 |
| g4-12b-llamacpp-q4km | 2.2 | – | 32.0 | – |
| g4-12b-mlx-4bit | – | 44.5 | 43.1 | – |
| q35-9b-ollama-lib-np1 | – | 26.7 | 21.0 | 4.0 |
| q35-9b-ollama-lib-np4 | – | 26.0 | 19.5 | 3.2 |
| q35-9b-llamacpp-q4km | 2.2 | – | 19.1 | – |
| q35-9b-mlx-4bit | – | 26.9 | 26.6 | – |
| gpt-oss-20b-ollama-lib-np1 | – | 31.3 | 13.2 | 18.0 |
| gpt-oss-20b-ollama-lib-np4 | – | 30.9 | 13.2 | 17.8 |
| granite42-8b-ollama-lib-np1 | – | 27.2 | 22.3 | 1.3 |
| granite42-8b-ollama-lib-np4 | – | 27.1 | 22.3 | 1.3 |
| minicpm5-15b-ollama-lib-np1 | – | 11.7 | 8.0 | 2.8 |
| minicpm5-15b-ollama-lib-np4 | – | 9.9 | 8.0 | 1.0 |
<!-- END:perf-3 -->

### Memory and swap

<!-- BEGIN:perf-4 -->
| Model / runtime | pageouts during run | swapouts during run | swap used before → after MB | lowest free memory % |
|---|---|---|---|---|
| q35-4b-ollama-lib | 25040 | 14118148 | 20236 → 24485 | 22 |
| q35-4b-ollama-q4km | 13344 | 2205793 | 24069 → 27023 | 13 |
| q35-4b-llamacpp-q4km-np4 | 14734 | 2942439 | 26191 → 32931 | 18 |
| q35-4b-llamacpp-q5km | 5592 | 674742 | 32395 → 24677 | 21 |
| q35-4b-llamacpp-q6k | 6503 | 747025 | 24461 → 25109 | 20 |
| q35-4b-mlx-4bit | 21605 | 5273480 | 23363 → 27659 | 18 |
| q35-4b-mlx-6bit | 13287 | 3614735 | 27129 → 26828 | 21 |
| g4-26b-a4b-ollama-lib-np1 | 13556 | 1688046 | 15959 → 19708 | 9 |
| g4-26b-a4b-ollama-lib-np4 | 9007 | 4052028 | 19524 → 33050 | 8 |
| g4-26b-a4b-llamacpp-blob | 2566 | 828788 | 16132 → 19134 | 10 |
| q35-4b-ollama-lib-np1 | 258 | 170742 | 15940 → 15415 | 53 |
| q35-4b-llamacpp-q4km-v2 | 237 | 5366 | 15399 → 13779 | 43 |
| g4-12b-ollama-lib-np1 | 5298 | 300760 | 13771 → 14345 | 35 |
| g4-12b-ollama-lib-np4 | 195 | 217672 | 14321 → 15754 | 34 |
| g4-12b-llamacpp-q4km | 4009 | 1033356 | 15258 → 18836 | 21 |
| g4-12b-mlx-4bit | 2490 | 155412 | 18244 → 14021 | 24 |
| q35-9b-ollama-lib-np1 | 3928 | 1631068 | 13981 → 16574 | 38 |
| q35-9b-ollama-lib-np4 | 190 | 33879 | 16374 → 14160 | 36 |
| q35-9b-llamacpp-q4km | 342 | 0 | 14112 → 13672 | 38 |
| q35-9b-mlx-4bit | 124 | 36328 | 13571 → 12543 | 33 |
| gpt-oss-20b-ollama-lib-np1 | 417 | 71332 | 14910 → 14947 | 14 |
| gpt-oss-20b-ollama-lib-np4 | 1080 | 80224 | 14947 → 15297 | 14 |
| granite42-8b-ollama-lib-np1 | 38 | 17001 | 15114 → 14278 | 35 |
| granite42-8b-ollama-lib-np4 | 299 | 564180 | 14278 → 18917 | 21 |
| minicpm5-15b-ollama-lib-np1 | 25 | 0 | 16385 → 15777 | 45 |
| minicpm5-15b-ollama-lib-np4 | 19 | 11067 | 15777 → 14194 | 31 |
<!-- END:perf-4 -->

### Power

<!-- BEGIN:perf-5 -->
| State | avg W | min–max W | RAM used GB | swap used GB |
|---|---|---|---|---|
| idle, no model loaded (kiwix + background apps running) | 18.67 | 15.75–21.92 | 18.65 | 21.22 |
| idle, qwen3.5:4b resident in Ollama | 19.08 | 14.49–22.6 | 21.19 | 24.82 |
| idle, no model loaded (evening) | 5.16 | 3.94–8.81 | 14.81 | 13.04 |
| idle, qwen3.5:4b resident (evening) | 8.38 | 3.89–12.87 | 18.82 | 13.02 |
| idle, no model loaded (night) | 4.45 | 3.72–10.28 | 14.28 | 14.76 |
| idle, qwen3.5:4b resident (night) | 4.77 | 3.72–14.15 | 18.3 | 14.59 |
| idle, no model loaded (night, after unload) | 4.31 | 3.71–8.6 | 14.6 | 14.34 |
<!-- END:perf-5 -->

"Wh/request" is mean system power × request duration. "Incremental" subtracts an idle baseline: the morning reading (18.67 W) for runs started before 13:00, when another heavy job was running, and the quiet evening reading (5.16 W) after. The afternoon baseline is an ESTIMATE. The background was not constant: total system power during inference was 35–46 W in the morning and 22–28 W in the evening for similar work. So the incremental column is only good to a few watts, and morning and evening rows should not be compared on power. Idle readings repeated in the evening and at night are listed above when available.

## What was not measured

- Issues #17, #18, #19 and #21 have no switch yet (see EVAL-V2.md).
- Any MacBook, battery, M4 or 16 GB machine. Fit on 16 GB is an ESTIMATE from the memory columns above. On this 24 GB M2, Metal's `recommendedMaxWorkingSetSize` is 19,070 MB (llama.cpp startup log), 78% of RAM.
- A clean, background-free idle power reading, or power at the wall.
- Quants above Q4 for the big models; the 4B was tested at Q4/Q5/Q6.

## Reproduce

The quality pipeline is in [EVAL-V2.md § Reproduce](EVAL-V2.md#reproduce). Speed:

```sh
# a server must already be running: Ollama (--api ollama), llama-server or mlx_lm.server (--api openai)
python3 bench_perf.py --api ollama --url http://127.0.0.1:11511 --model qwen3.5:4b --label q35-4b-ollama-lib \
    --cache results/cache/v2.jsonl --catalog catalog.json --ctx 4096,8192,16384,32768 --users 1 \
    --reps-map 4096:4,8192:3,16384:2,32768:1 --cold --meta '{"runtime":"ollama","quant":"nvfp4"}' --out results/perf.jsonl
python3 bench_table.py results/perf.jsonl --background-w 00:00=18.67,13:00=5.16 > perf.md
```
