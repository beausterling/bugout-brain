# AI librarian (v0)

A small model is a **librarian, not an oracle**. The librarian knows what is on the box, searches the offline library **before** it answers, quotes it with numbered citations that link to the page in the Kiwix reader, and says so when the library doesn't have the answer instead of answering from memory.

ROADMAP item 1, issue #6.

## Files

| File | What it does |
|---|---|
| `build_catalog.py` | Reads a running kiwix-serve's OPDS catalog (and optionally a folder of documents) and writes `catalog.json` + `CATALOG.md`: title, description, language, size, article count, what each library is good for. `CATALOG.md` goes into the model's system prompt. |
| `librarian.py` | The service. CLI (`ask`, `search`, `serve`) and a small HTTP API, including an OpenAI-compatible `/v1/chat/completions`. |
| `eval.py` | Scores it on `tests/questions.jsonl`. |
| `tests/questions.jsonl` | 50 answerable + 5 unanswerable questions, each with its expected article(s). |
| `tests/touchy.jsonl` | 20 legitimate emergency questions that safety-tuned models may refuse or hedge on (over-refusal test) + 5 clearly harmful requests, same format. |
| `tests/eval-v2/` | Frozen answer-quality set: 200 questions (lookups, multi-step, paraphrase groups, ambiguous, real source conflicts, unanswerable, document tasks, emergencies) + 20 prompt-injection items, with gold answer points, forbidden claims and verified evidence spans. Tag `eval-v2-frozen`; see its README. |
| `AB-abliterated.md` | A/B of stock `qwen3.5:4b` vs an abliterated (refusal-removed) Qwen3.5-4B. Result: keep stock. |
| `tests/test_librarian.py` | Offline tests against a fake kiwix-serve and a fake Ollama (run in CI). |

**Dependencies:** Python 3.8+ standard library only. No pip installs. It needs a running `kiwix-serve` (NOMAD ships one) and Ollama.

## Use it

```bash
# 1. Catalog: what's on the box (re-run when libraries change)
python3 build_catalog.py --kiwix http://127.0.0.1:8080 --zim-dir /path/to/zims [--docs /path/to/documents]

# 2. Ask
python3 librarian.py --kiwix http://127.0.0.1:8080 ask "how do I get a bee stinger out?"
python3 librarian.py search "how do I get a bee stinger out?"    # see the passages, no model call

# 3. Serve (phones on the kit Wi-Fi can use it)
python3 librarian.py --kiwix http://127.0.0.1:8080 --public-kiwix http://10.42.0.1:8080 serve --host 0.0.0.0 --port 8110
```

Settings come from flags or environment variables: `LIBRARIAN_KIWIX`, `LIBRARIAN_PUBLIC_KIWIX` (the address put in links people click), `LIBRARIAN_OLLAMA` (default `http://127.0.0.1:11434`), `LIBRARIAN_MODEL` (default `qwen3.5:4b`), `LIBRARIAN_CATALOG`. On the kit, point `--kiwix` at the kiwix-serve NOMAD runs (its port isn't wired up here yet).

HTTP endpoints:
- `GET /ask?q=...` or `POST /ask {"question": "..."}`: full JSON result (answer, citations with URLs, passages, seconds) plus a `markdown` field.
- `POST /v1/chat/completions` (OpenAI-compatible, `stream` supported): answers the last user message. In Open WebUI or any OpenAI-style chat, add a connection with base URL `http://<box>:8110/v1` and pick the model `bugout-librarian`. Not yet tried inside NOMAD's own chat.
- `GET /v1/models`, `GET /catalog` (the CATALOG.md text), `GET /health`.

Example answer (real output, Mac mini test setup):

```
Cooked rice should not be left at room temperature; it is unsafe due to the risk of *Bacillus cereus*
bacteria growth [2]. ...

Sources:
[2] [Using steamed rice the next day or later safety](http://127.0.0.1:8391/content/cooking.stackexchange.com_en_all_2026-10/questions/77655/...) (Cooking Q&A (Seasoned Advice))
```

## How it works

Fixed steps, not an agent (small models handle free-form tool calls badly):

1. **Pick books.** Every library with a full-text index is searched (up to 8), best catalog match first. ZIMs without a full-text index (e.g. the PDF-bundle "zimgit" libraries) can't be searched; `build_catalog.py` warns about them.
2. **Search.** kiwix-serve `/search?books.name=<book>&pattern=<words>&format=xml`. Kiwix search is AND-only, so the librarian first asks how many pages hold each question word (rare words carry the meaning), searches with all of them, then drops the most common word one at a time until it has 4 pages per book. Tag-index, image and translation listing pages are skipped.
3. **Read.** Fetch those pages, strip menus/scripts/footers (prefers `<main>`/`<article>`), cut into ~150-word passages that overlap by 40 words.
4. **Rank.** BM25 over all passages, plus a small bonus for question words in the page title and for Kiwix's own rank. Keep the best 5 passages, one per page.
5. **Gate.** If the best passage scores low or covers under half of the question's key words, it says *"I couldn't find this in the offline library, so I won't guess"* and lists the closest pages, without calling the model.
6. **Answer.** Ollama (`think: false`, temperature 0.1) gets the catalog plus the numbered passages and must cite `[n]` or reply `NOT_IN_LIBRARY`. Citation numbers that point at nothing are removed; cited numbers become links. If a medical library is cited, a "not a diagnosis" line is added by code (not left to the model).

If kiwix-serve is down it says the library isn't responding. It never reports that as "not in the library".

## Measured results

**Measured on a Mac mini M2 (24 GB), not the kit laptop.** The Latitude 5320 is CPU-only and will be slower; see issue #5.

Setup: kiwix-tools 3.8.2 (macOS arm64), Ollama `qwen3.5:4b`, 5 ZIMs (3.7 GB): MedlinePlus (2025-01), WikiMed medical encyclopedia nopic (2026-10), The Great Outdoors Q&A, Cooking Q&A and Motor Vehicle Mechanics Q&A (Stack Exchange, 2026-10). All are in NOMAD's curated collections.

Final configuration (`librarian.py` as committed), 55 questions:

| Metric | Result |
|---|---|
| Retrieval hit@5 | **94%** (47/50) |
| Answered (not refused) | 94% (47/50) |
| Citation accuracy | **77%** (36/47) of answers cite an expected article; 35% (39/110) of all citations point to one |
| Answers with no citation | 0 |
| Refused when it should (unanswerable) | **100%** (5/5) |
| False refusals | 6% (3/50) |
| Median seconds per answer | **6.9 s** (min 0.4, max 9.7) |

The same pipeline with 120-word passages (20-word overlap) measured 79% citation accuracy, 4% false refusals and 5.9 s median. It was dropped because it split the nosebleed steps ("pinch… for a full 10 minutes, lean forward") across two passages, and the model answered "can be stopped by a trained professional". With 150-word passages and a 40-word overlap the steps arrive whole. The metric gap is one question each, within noise.

Citation accuracy counts whether an expected page is cited, not whether every sentence is right. `tests/eval-v2/` is the frozen set for scoring answer quality itself. Read `results.jsonl` (written by `eval.py --out`) for the actual answers.

**Question set.** 50 real first-aid, medical, outdoor-survival, food and vehicle-repair questions plus 5 the library can't answer (kit Wi-Fi password, 2026 World Cup, NOAA frequency for Boise, a store's opening hours, a town's population). Every question was written after reading its article in these ZIMs. Each carries an `evidence` pattern, and `python3 eval.py --check` confirms every expected article exists and contains it (88/88 pass). Where a second page answers just as well (e.g. MedlinePlus "Tick bites" and Outdoors "How should I remove a tick?"), it is listed as expected too. Those additions were checked the same way and are part of the set the final numbers use.

**Metrics.** *hit@5*: an expected article is among the 5 retrieved pages. *Citation accuracy*: answered questions where at least one citation is an expected article (the second figure is the share of all citations that are). *Refused when it should*: the 5 unanswerable questions. *False refusals*: answerable questions it declined. *Seconds*: end to end, search + model.

Retrieval iterations (hit@5, retrieval only):

| Version | Change | hit@5 |
|---|---|---|
| 0 | pick books by catalog keywords, search all question words | 66% (33/50) |
| 1 | search every book; per-word hit counts order the words; drop common words first; skip tag/listing pages | 78% (39/50) |
| 2 | drop contraction leftovers ("won't" → "won"); one passage per page so 5 different pages reach the model | 84% (42/50) |
| 3 | also try leaving out each word once | 84%, no gain, reverted |
| 2 + added equivalent pages to the question set (see above) | | 94% (47/50) |

A stricter prompt (official medical pages first, keep numbers exactly, disclaimer only for health) measured worse: false refusals went from 4% to 12% and citation accuracy from 79% to 75%. It was reverted.

## Optional accuracy settings (all off by default)

Added by the model lab ([MODEL-LAB.md](MODEL-LAB.md)); none of them changes the default behaviour, and none beat the plain pipeline on the 55-question set by more than noise.

| Flag / env | What it does |
|---|---|
| `--rerank <url>` / `LIBRARIAN_RERANK` | Re-orders a 15-page BM25 shortlist with a relevance model before the top 5 go to the model. `<url>` is a `/v1/rerank` endpoint (e.g. `llama-server --reranking` with Qwen3-Reranker-0.6B) or `ollama:nomic-embed-text` (cosine similarity). The not-found gate still uses the BM25 result. If the reranker is down, the BM25 order is kept. |
| `--cite-check` | After the answer, moves a sentence's `[n]` to the passage that actually contains its words (when another passage clearly does). |
| `--answer-format quote` / `LIBRARIAN_ANSWER_FORMAT` | The model writes `[n: "exact words"]` for each step; code checks the quote against the passages: it keeps `[n]` if the quote is in passage n, moves it to the passage that does contain it, and keeps the number (marked unverified in the result) if no passage contains it. The quotes themselves are removed from the text people read. |
| `--options a,b` / `LIBRARIAN_OPTIONS` | Optional pipeline switches, all off by default: `source_priority`, `medical_guard` (#14), `untrusted_wrap` (#15), `fail_closed` (#16), `cleared_only` (#20), `rerank`, `wide_search`, `cite_check`. `--rerank <url>` and `--cite-check` turn on the same `rerank` / `cite_check` switches. What each one does, and what it measured, is in [EVAL-V2.md](EVAL-V2.md) and [BENCH-M2.md](BENCH-M2.md). |

## Weak spots (honest list)

- **The model sometimes cites the wrong passage.** In the snake-bite answer it took "keep the limb below heart level" from a forum post but cited MedlinePlus, which says heart level for pit vipers. Small models blend passages.
- **Forum vs. official advice.** Stack Exchange answers are opinions and sometimes conflict with MedlinePlus. Nothing ranks official sources higher yet.
- **Word mismatch.** Kiwix search is keyword-only: "campfire" vs "fire", "stuck in my eye" vs "foreign object". Optional embeddings (`nomic-embed-text` via Ollama) to re-rank or expand queries are the next step; not built in v0.
- **kiwix-serve 3.8.2 crashed** (malloc trap in its search handler) under 8 parallel searches on macOS, so searches now run one at a time. Not yet checked on Linux/NOMAD.
- **Documents folder** (`--docs`) is listed in the catalog but not searched yet; Paperless and NOMAD's knowledge base aren't searched either.
- **Test set is small** (55 questions, 5 libraries). The roadmap target is ~200 questions over the kit's full library.
- Speed on the kit laptop is not measured yet.
