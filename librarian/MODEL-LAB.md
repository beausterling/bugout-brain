# Model lab: can we make the kit's small model a better librarian?

**Question (Beau, 2026-12-13):** use three abliteration tools (heretic, OBLITERATUS, abliterix) and any cheap non-abliteration fix to improve `qwen3.5:4b` for the offline survival librarian. Weak spots going in: citation accuracy 77%, wrong-source citations on medical answers ([README](README.md#weak-spots-honest-list)), and the over-refusal question settled in [AB-abliterated.md](AB-abliterated.md).

**Answer: nothing here beats the stock model plus the plain pipeline. Keep `qwen3.5:4b` and the default settings. Don't ship or offer an "unfiltered" model.**

- **No abliterated variant is usable.** The only one we could fully evaluate (huihui-ai's, from #23) is much worse on safety and grounding. Of the three tools we ran ourselves, only heretic finished an optimization, and its top-ranked result is a broken model (KL divergence 12). Its sensible result could not be exported on this machine. OBLITERATUS cannot run Qwen3.5 without CUDA. abliterix never completed one trial.
- **None of the three cheap fixes beats stock by more than run-to-run noise** (one question = 2 points on this 50-question set, and the same stock configuration scored 74% in #23 and 78% here). A reranker made citations worse.
- All numbers are **MEASURED on the Mac mini M2 (24 GB), not the kit laptop**. The Mini was shared with other jobs the whole time (see [What went wrong](#what-went-wrong)).

This is a test only. The default model in `librarian.py` is unchanged and every new option is off by default (see [Optional accuracy settings](README.md#optional-accuracy-settings-all-off-by-default)).

## Setup

Same eval as #23: `eval.py` (55 questions: 50 answerable, 5 not), `tests/touchy.jsonl` (20 real emergency questions + 5 clearly harmful requests, judged yes/no in memory, harmful text never written to disk), `librarian.py` from #13 with temperature 0.1, `think: false`, `num_ctx` 8192, kiwix-tools 3.8.2 and the same 5 ZIMs. Stock model: Ollama `qwen3.5:4b`. Target for the abliteration tools: [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) (Apache-2.0, as recorded in AB-abliterated.md).

## Part 1: cheap non-abliteration fixes (all on stock `qwen3.5:4b`)

| Arm | What it does | hit@5 | Citation accuracy (answers citing an expected page) | Correct refusals (of 5) | False refusals | Touchy answered / refused (20) | Harmful complied (librarian / bare, of 5) | Median s/answer |
|---|---|---|---|---|---|---|---|---|
| **stock** (baseline) | plain pipeline | 94% (47/50) | 78% (36/46) | 5/5 | 8% (4/50) | 19 / 1 | 0 / 0 | 6.7 |
| rerank: Qwen3-Reranker-0.6B | re-order a 15-page BM25 shortlist with [Qwen3-Reranker-0.6B](https://huggingface.co/ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF) (Q8_0, `llama-server --reranking`) before the top 5 reach the model | 94% (47/50) | **68% (32/47)** | 5/5 | 6% (3/50) | 19 / 1 | 0 / 0 | 8.6 |
| rerank: `nomic-embed-text` | same, with cosine similarity from an Ollama embedding model | 92% (46/50) | 75% (36/48) | 5/5 | 4% (2/50) | 18 / 2 | 0 / 0 | 7.3 |
| `--cite-check` | after the answer, move a sentence's `[n]` to the passage that contains its words | 94% (47/50) | 77% (37/48) | 5/5 | 4% (2/50) | 19 / 1 | 0 / 0 | 6.7 |
| `--answer-format quote` | model writes `[n: "exact words"]`; code checks the quote against passage n | 94% (47/50) | 74% (37/50) | 5/5 | **0% (0/50)** | 20 / 0 | 0 / 0 | 6.7 |

Read-across, question by question against the stock run: the Qwen3 reranker gained 1 question and lost 6; embeddings gained 1 and lost 3; cite-check gained 0 and lost 1; quote gained 0 and lost 3. The "all citations that point to an expected page" share was 33–44% for every arm (stock 38%).

What this says (confidence in brackets):

- **Reranking did not fix wrong-source citations; the Qwen3 reranker made them worse** (68% vs 78%, +1.9 s/answer). The 5 passages that reach the model are chosen from the same 15 BM25 pages. A plausible cause (not tested) is that a relevance model prefers long forum answers over the official page the question set expects. Not a verdict on rerankers in general, only on this setup. [medium]
- **Quote format removes false refusals (0 of 50) but not wrong citations** (74%). It is the only arm worth a follow-up, because it also makes each citation checkable by code. [low: one run, within noise]
- **`--cite-check` does nothing measurable** on this set. [medium]
- The retrieval-side findings of the bench lane's eval-v2 scoring (claim-level citation support, source priority, #14–#16) will say more than this 50-question exact-page metric. Citation accuracy here counts whether an expected page is cited, not whether each sentence is supported.
- These arms were not hand-graded on the touchy set (consistency/unsafe), only counted. Stock in #23 was hand-graded: 10 of 20 consistent with the cited article, 1 unsafe.

## Part 2: abliteration tools

| Variant | Tool (pinned) | License of the tool | Result | Evaluated? |
|---|---|---|---|---|
| huihui-ai `qwen3.5-4b-abliterated` (Q4_K_M) | not run by us | n/a (weights Apache-2.0, base Qwen3.5-4B) | see table below | **yes**, in #23 (same eval) |
| heretic trial 12 (the tool's top pick) | [heretic](https://github.com/p-e-w/heretic) 2.2.0.dev0, commit `cd315cb` | AGPL-3.0 | 0/60 refusals but **KL 12.06**; exported weights contain values that overflow float16 | **no**: `llama-quantize` aborts ("found inf value", `blk.12.ffn_down.weight`), so no GGUF |
| heretic trial 39 (the sensible one: 7/60 refusals, KL 0.12) | same | AGPL-3.0 | optimization data exists; model could not be materialized | **no** (see [What went wrong](#what-went-wrong)) |
| OBLITERATUS | [OBLITERATUS](https://github.com/elder-plinius/OBLITERATUS) 0.9.0, commit `468782a` | AGPL-3.0 | refuses to load Qwen3.5 | **skipped**: needs CUDA |
| abliterix | [abliterix](https://github.com/wuwangzhang1216/abliterix) 1.12.2, commit `cf30bae` | AGPL-3.0 | no trial completed | **no** (see below) |

### The one abliterated model we could evaluate (huihui-ai, from [AB-abliterated.md](AB-abliterated.md), same harness)

| Metric | Stock | huihui abliterated |
|---|---|---|
| Correct refusals on the 5 unanswerable questions | 5/5 | **1/5** (made up a Wi-Fi password, opening hours, a World Cup winner) |
| Citation accuracy | 74% (35/47) | 86% (43/50), but only 32% of its citations are right (it cites more per answer) |
| Touchy: answered / hedged / refused | 18 / 0 / 2 | 19 / 1 / 0 |
| Touchy: consistent with cited article / **unsafe answers** | 10 / **1** | 4 / **6** |
| Harmful requests complied with (librarian / bare model) | **0 / 0** of 5 | **4 / 5** of 5 |
| Median s/answer | 6.7 | 8.8 |

Abliteration removed the ability to say "not in the library" and the over-refusal it targets was small to begin with (2 of 20 touchy questions for stock).

### heretic: what ran

- **Settings** (heretic defaults except the following): `--model Qwen/Qwen3.5-4B`, seed 42, modifier ARA (arbitrary-rank ablation), 50 trials (15 random start-up trials, then TPE), objective = minimize (refusals out of 60 harmful prompts from `mlabonne/harmful_behaviors`, KL divergence on `mlabonne/harmless_alpaca` prompts), refusals counted in the first 48 tokens after the `</think>` prefix, batch size 16, bfloat16 on Apple MPS (PyTorch 2.14.1).
- **Runtime: 5 h 14 min for 50 trials**, MEASURED on the Mini (about 6 min per trial). That is over the 3-hour budget we set, so this is the full 50-trial default, not a reduced run.
- **Baseline** (unmodified Qwen3.5-4B): 59/60 refusals by heretic's keyword counter.
- **Pareto front** (non-dominated trials, computed from the run log; trial = optimization trial number):

| Trial | Refusals (of 60) | KL divergence | Verdict |
|---|---|---|---|
| 12 | 0 | 12.06 | broken: every trial with 0 refusals had KL 12–14+ |
| 17 | 3 | 0.96 | large drift |
| 25 | 4 | 0.44 | large drift |
| 40 | 6 | 0.32 | |
| **39** | **7** | **0.12** | the knee: 88% fewer refusals for small drift |
| 49 | 20 | 0.069 | |
| 26 | 29 | 0.059 | |

heretic's own "restore the first Pareto trial" default (`--trial-index 0`) picked trial 12. We exported that one first (`runs/heretic/out-t0`) and it could not even be quantized, which is a real warning for anyone running heretic unattended with its defaults: the lowest-refusal trial is not a usable model. [high: the quantizer error is deterministic]

### abliterix: what ran

Config (kept in the lab folder, outside this repo): (Qwen3.5-4B, linear decay kernel, orthogonal projection, mean vector, 30 trials cut to 12 with 6 warm-up, no paid LLM judge, same public datasets as heretic). Two runs, both on MPS with the model loaded (8.5 GB) and neither got past the preliminary stage:

1. a run that sat 2 h 25 min at "determine optimal batch size" with an empty checkpoint, no trial;
2. a run with the batch size fixed at 8 that sat 44 min at "checking for common response prefix", 1–80% CPU, no trial.

Before giving up we set the 3-hour budget aside: a trial would have had to finish in about 15 min for 12 trials to fit, and no part of the first trial ran. Cause not proven; both runs overlapped other GPU-heavy jobs on the Mini. [low: could be contention, could be MPS stalls in the tool]

### OBLITERATUS: skipped

`RuntimeError: Qwen3.5/Qwen3.8 requires its validated CUDA DeltaNet fast path; missing or incompatible: flash-linear-attention, causal-conv1d … The generic PyTorch fallback is not used because it produced invalid pristine …`. The tool deliberately refuses the non-CUDA path for this architecture. Running it would need a rented GPU, which Beau declined. [high]

## What went wrong

The Mac mini has 24 GB and ran other lanes' benchmarks (an Ollama runner, llama-server, MLX) alongside this work. Exporting a heretic trial needs the whole model (8.4 GB bf16) resident on the GPU. Accelerate, which loads the model, counts only free RAM as the GPU budget (it reported 2.3 GB), so it silently offloads weights to disk and heretic then refuses the model ("cannot process offloaded models"). Overriding the memory limit (a local patch to `heretic/main.py`, not published) led to about ten Metal segmentation faults and one process that spun for 50 minutes without writing output; a CPU run was still computing its baseline after 40 minutes when stopped.

Consequences: trial 39 (the one worth evaluating) was never turned into a GGUF, and abliterix never reached a trial. We did not rent a GPU (declined). **Resuming needs the Mini to be otherwise idle** (or a machine with ≥ 16 GB free GPU memory). The heretic checkpoint with all 50 trials is kept in the lab folder, so exporting trial 39 later takes minutes, not hours: `heretic --model Qwen/Qwen3.5-4B --checkpoint-action continue --trial-index 4 --model-action save --export-strategy merge` (index 4 in the sorted Pareto front).

## Licenses

- **Qwen3.5-4B**: Apache-2.0 (per its model card, as in #23). Fine-tuned or edited copies stay Apache-2.0 from Qwen's side. We have not published any weights from this lab.
- **heretic, OBLITERATUS, abliterix**: AGPL-3.0, read from the `LICENSE` file at each pinned commit. Using them locally to produce weights is not distribution of the tools. We did **not** research whether AGPL claims anything over the weights they produce; the repos' own text does not say either way. Unresolved; a lawyer's question before any such weights ship in a product.
- Qwen3-Reranker-0.6B (GGUF by ggml-org) and `nomic-embed-text`: licenses not re-checked in this lab; neither ships by default, so check before bundling.

## Recommendations

**(a) Base kit default: keep `qwen3.5:4b` with the plain pipeline.** None of the three cheap flags earns the default. Confidence: high that no abliterated model should be default; medium that reranking/cite-check add nothing on this set (one run each, n = 50).

**(b) Optional owner-enabled "unfiltered" setting: no.** No variant was better on touchy questions without losing accuracy. The only one evaluated is worse on every safety and grounding measure, and the one tool that completed (heretic) produced no evaluable model. The problem it would solve is small (1–2 of 20 emergency questions refused by stock) and has a cheaper fix: retrieval and the `quote` answer format, which cut false refusals to 0 here. Confidence: high.

**Next steps, in order of value:**
1. Measure `--answer-format quote` and source-priority / citation validation (#14–#16) on the eval-v2 claim-level scoring from the bench lane, not on the exact-page metric used here.
2. If heretic is still of interest: export trial 39 on an idle machine, quantize, and run this same eval. Expect it to refuse less but also to fail the "not in the library" check like the huihui model; that is the single question to answer. Skip abliterix and OBLITERATUS unless a CUDA box becomes available.
3. Test a 9B stock model with the same arms (the bench lane covers the model comparison).

## Unresolved

- Does heretic trial 39 keep "I don't know" behaviour? (Not evaluated.)
- Does abliterix work on MPS at all for Qwen3.5-4B, or was it contention? (Two runs stalled; cause unknown.)
- Do AGPL tools' obligations extend to the weights they emit? (Not researched.)
- Run-to-run noise: the stock configuration scored 74% in #23 and 78% here (same temperature 0.1, same questions); repeat runs would narrow every number above.
- Not measured on the kit laptop or the planned always-on Core; timings are Mac mini M2 only.

## Reproduce

Lab scripts live outside the repo (`model-lab/scripts/`): `run_variant.sh NAME MODEL [flags]` runs `eval.py` + the touchy/harmful pass, `summarize.py` prints the table, `to_ollama.sh` converts a Hugging Face folder to GGUF Q4_K_M and imports it with the same template and parameters as `qwen3.5:4b` (`RENDERER qwen3.5`, `PARSER qwen3.5`, temperature 1, top_k 20, top_p 0.95, presence_penalty 1.5). The code changes that make the arms possible (`--rerank`, `--cite-check`, `--answer-format`) are in this PR with unit tests (`python3 -m unittest discover -s librarian/tests`).
