# Evaluation protocol

Written before any test sentence was sent to Savant. Frozen 2026-12-12 00:08 CST.

## Question

Does giving Savant the whole corpus translate better than giving it the 128K tokens that a strong retriever picks?

- **Primary comparison:** FULL against R128, on the same test sentences with the same prompt.
- **Primary metric:** corpus chrF++ (sacreBLEU, character order 6, word order 2), separately for Hawrami to English and English to Hawrami. The
  difference comes with a paired bootstrap 95% interval (resampling sentences) and a two-sided p-value. With two directions, a direction counts as a
  win only at p < 0.025.
- **Secondary:** FULL+R32 (the whole corpus plus a copy of the retriever's best 32K tokens beside the question; this condition uses
  retrieval), C0 (no corpus), R32, random parts of the corpus at 128K, 512K and 1M tokens, the bundled corpus alone, and FULL with one block
  removed.
- **Second test set:** 36 everyday sentences whose Hawrami a fluent speaker approved by ear. They came from an earlier fine-tuned
  model, so they favour its wording. They only compare FULL with R128.
- Results by variety and sentence length are exploratory.

## Fixed choices

| Choice | Value |
| --- | --- |
| Model | `subq-savant-1.4`, temperature left at its default |
| Reasoning effort | low for every condition. On validation high effort helped the no-corpus condition (about +2 chrF++) and made no consistent difference to R128 |
| Sentences per request | 5 for FULL and R128. Both did better at 5 than at 25 on validation (FULL was compared at 25 sentences, Hawrami to English only), so each runs at its best size and the sizes are equal |
| Prompts | `hic/prompts/` (`cat hic/prompts/* hic/task.py \| sha256sum` starts 5ebd0184395d) |
| Context | the corpus in this repo plus the two book-derived blocks that `scripts/fetch_books.py` downloads (35,164 entries, hash `d5235dad8076`) |
| Retriever | `hic/retrieve.py` (f9f1bc80f892): four rankers (word BM25, character 4-gram BM25, cross-script consonant BM25, static multilingual embeddings), fused by rank; budget split grammar 6%, glossaries 12%, pairs 82%; working notes always included |
| Test sentences | the first 250 of PARME's Hawrami test split in a fixed random order balanced by variety and length (`run_eval.split_rows`), so every prefix is a fair sample |
| Retries | a request is repeated only for sentences with no parseable answer, at most 3 times |

## Size and stopping

One full-context request takes about four minutes and only one can run at a time, so the test is a subset. It runs in blocks of 25 sentences,
both directions per block. No new full-context block starts after 08:00 CST on 12 December. If that cuts the run short, the result is the
blocks that finished, for every system. No test output is scored before the run has stopped. Every system, including the earlier fine-tuned
models, is scored on exactly the sentences FULL answered.

Run afterwards, as time allows and in this order: a set of whole-corpus questions (see `docs/set_questions.md`), the no-corpus condition,
size-curve points and block-removal runs on a smaller prefix of the same sentences.

Nothing here was tuned on test sentences. Validation results behind these choices are in `results/val.md`.

## Changes after freezing

- 12 December, about 06:00, before any test output was scored: the bundled-corpus run and the block-removal runs were dropped for lack of time. The 2M point of the size
  curve and FULL+R32 became optional. The size curve covers the first 50 sentences of the test order, and FULL is scored on the same 50 for it.
- The main run, its size, its order and its stopping rule did not change.
- The prompt hash above covered every file in `hic/prompts/` at the freeze. `sets.txt` was added later for the whole-corpus questions, and `demo.txt` (the demo page only)
  now also asks for a Latin reading. The files the translation runs use are unchanged: `cat hic/prompts/{extra_en-hac,extra_hac-en,pointers,system,translate}.txt
  hic/task.py | sha256sum` starts 944558131d8c.

- 12 December, evening: the 1M and 2M points and FULL+R32 were not run. The size curve has random parts of 128K and 512K tokens. Two copies of the script overlapped, so 20 (T128) and 45
  (T512) sentences were answered twice. The first answer was kept for each, decided before scoring.

## How the run ended

All 250 sentences per direction finished. The last block started at 07:42, so the stopping rule was never needed. Every request ended normally and every
sentence has an answer, so nothing was dropped or retried. Ten C0 answers into Hawrami came back in Latin script and were scored as they were.
