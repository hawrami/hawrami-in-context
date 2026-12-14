# Hawrami In-Context

Hawrami (ISO 639-3 `hac`) is an endangered Kurdish language spoken along the Iran-Iraq border, with very little software that supports it. This project puts
3.6 million tokens about it into one Savant prompt: a reference grammar, glossaries, transcribed stories, the New Testament, prose by
a Hawrami writer, and about 20,000 other translated sentences. Savant then translates in both directions and answers questions about the corpus as a
whole, such as which verbs in the verb list never occur in any story. Nothing is trained, and the whole-corpus version has no search index. Every answer cites
numbered entries that you can open.

**See it in a minute, without a key:** clone, `uv sync`, `uv run hic serve`, then pick one of the recorded runs ([details](#run-it)).

## What we found

| | No corpus | **Whole corpus, 3.6M** | Good search, 128K |
| --- | ---: | ---: | ---: |
| Hawrami to English, chrF++ (250 sentences) | 23.9 | **32.4** | 33.6 |
| English to Hawrami, chrF++ (250 sentences) | 16.9 | **25.0** | 25.8 |
| 13 questions about the whole corpus, F1 | not run | **67%** | 28% plain, 86% filtered |

- **The raw corpus makes the model much better at Hawrami:** about 8 chrF++ in each direction over the same model without it, with no training.
- **On translation it nearly matches a strong retriever, which is slightly ahead.** That retriever was built for this corpus and combines four rankers. The differences are within the error on the main test. On a second set of 36 everyday
  sentences the retriever was ahead by 3.3 points.
- **On questions whose answer is a complete set, it is far ahead of plain search and behind filtered search.** With no filter written, one prompt scored 67% where plain 128K
  search scored 28%. Plain search at 500K tokens (62%) is too close to call. A filter that keeps only the entries whose source, dialect or spelling label the question names
  lifts 128K search to 86%. All 13 questions name their source by its code (such as NAR), so the filter always applies; a question in everyday words would not trigger it.
- **More corpus isn't what drives the translation gain.** A random 128K tokens already gives most of it (chart below).

So what full context offers here is simplicity: one prompt does both jobs, with no index to build and no filter to write. On this corpus that costs some accuracy and time
against a search setup built with care.

![Translation quality against context size](results/context_curve.png)

The first 50 test sentences in each direction. Bars are 95% intervals. The fine-tuned model is from earlier work and isn't part of this system.

**You can rebuild the exact prompt.** 21,248 of the 35,164 entries are in this repo ([`corpus/open`](corpus/open)). The other 13,916 are sentence
pairs from translated books. Their licence lets researchers use them, but the books are in copyright, so the text isn't copied here.
`scripts/fetch_books.py` downloads them from the authors' repository at a pinned commit, checks the hash and rebuilds the same
prompt. The scores above need that step.

## How it uses Savant

[Savant](https://subq.ai) (`subq-savant-1.4`) is the only model in the system. No model is trained or fine-tuned here.

- **One 3.6-million-token prompt.** Savant counted 3,597,971 prompt tokens for a 25-sentence request. The corpus is never split or summarised.
- **Stable prefix.** The corpus is rendered in a fixed order and is byte-identical on every call, and the question comes last, so
  prompt caching can apply. Each request carries a `prompt_cache_key`; with it, up to 3,596,800 of 3,596,999 prompt tokens came from the cache.
- **Reasoning over reference material.** The prompt asks the model to settle gender, case, clitics, tense and negation from
  the grammar and to prefer wording that human translators used.
- **Citations.** Each entry has an ID such as `PAR 812` or `HEW §4.1`. The server checks every cited ID against what the model was
  shown and removes any that don't exist. In the translation test 99.7% of 1,551 cited IDs were real. In a sample of
  50 read by the AI assistant that built this project, 37 pointed at a word or construction in the sentence, 7 were only loosely related and 6 had no
  visible connection ([details](results/citations.md)).

Calls use plain chat completions with streaming, retry with backoff, and treat a stream without a finish reason as failed
([`hic/client.py`](hic/client.py)).

## What is in the context

Counts before the question is added. Rows marked "fetched" are not in the repo.

| Block | Content | Entries | Tokens (o200k) | Licence |
| --- | --- | ---: | ---: | --- |
| MONO | Prose by a writer from Tawella, no translation | 2,152 | 157,765 | CC BY 4.0 |
| NT | New Testament passages | 3,229 | 735,614 | CC BY-SA 4.0 |
| CKB | Literary sentence pairs, Hawrami and Sorani (fetched) | 317 | 29,317 | CC BY 4.0, one extra term |
| NAR | Spoken stories with English | 5,555 | 238,308 | CC BY 4.0 |
| IGT | Stories with word-by-word glosses | 1,558 | 157,022 | CC BY 4.0 |
| HEW | Reference grammar of the Takht dialect | 303 | 210,525 | CC BY 4.0 |
| VRB | Verb list with stems | 287 | 7,521 | CC BY 4.0 |
| HLX | Hewrami-English and English-Hewrami glossaries | 2,227 | 55,700 | CC BY 4.0 |
| BIT | Literary sentence pairs, Hawrami and English (fetched) | 13,599 | 1,069,792 | CC BY 4.0, one extra term |
| PAR | PARME training pairs with variety, locality and spelling label | 5,776 | 443,804 | MIT |
| NEW | New everyday sentences | 122 | 3,526 | MIT |
| LHN | How Luhon differs from Takht | 20 | 4,261 | MIT |
| LRN | Working notes | 19 | 3,218 | MIT |
| | **Total** | **35,164** | **3,116,373** | |

With IDs and block headers the corpus is 3,323,199 o200k tokens. Savant's tokenizer isn't public; its own count is about 8% higher.

Authors, versions and licences are under [Sources used directly](#sources-used-directly).

Three small blocks were written for this project:

- **New sentences** ([`corpus/new_sentences.txt`](corpus/new_sentences.txt)). 122 short everyday sentences, one grammar point each, written for
  this project: drafted with an AI assistant and reviewed by the author, who understands spoken Hawrami.
- **How Luhon differs** ([`corpus/luhon.md`](corpus/luhon.md)). The open grammar describes the Takht dialect, while most of the test sentences
  are Luhon. These 20 sections cover the differences, and every example is quoted from a PARME training row. The standard
  reference on Luhon, MacKenzie's 1966 grammar, is still in copyright, so none of its text is used. The client refuses to send a
  prompt that overlaps with it ([`hic/closed.py`](hic/closed.py)).
- **Working notes** ([`corpus/learnings.md`](corpus/learnings.md)). These are lessons from an earlier fine-tuning project on the same
  language: how the spelling conventions map to each other, which Sorani words to avoid, which suffix slips reverse a
  sentence, and corrections from a listener who speaks Hawrami but doesn't read the script.

## Evaluation

### Translation

The question was whether 3.6 million tokens translate better than the 128,000 that a strong retriever picks. Names used below:

| Name | What the model reads |
| --- | --- |
| FULL | the whole corpus |
| R128 | 128,000 tokens picked by the retriever for each request, plus the working notes |
| C0 | no corpus, only the instructions |
| T128, T512 | a random part of the corpus of that size |
| Glimmer base, v1, v2 | not Savant: an open 30B model before and after fine-tuning on this language, from earlier work, scored on the same sentences |

All systems were scored on the same 250 sentences per direction. chrF++ runs from 0 to 100. The last column gives the paired 95% interval.

| Hawrami to English | chrF++ | BLEU | FULL minus this |
| --- | ---: | ---: | --- |
| FULL (3.6M tokens) | 32.4 | 11.3 | |
| R128 | 33.6 | 12.0 | -1.3 (-2.9 to +0.3) |
| C0 | 23.9 | 4.8 | +8.4 (+6.6 to +10.3) |
| Glimmer base | 20.2 | 2.3 | +12.2 (+10.2 to +14.2) |
| Glimmer v1, fine-tuned | 34.7 | 15.8 | -2.4 (-4.4 to -0.4) |
| Glimmer v2, fine-tuned | 36.3 | 17.3 | -4.0 (-6.0 to -1.9) |

| English to Hawrami | chrF++ | BLEU | FULL minus this |
| --- | ---: | ---: | --- |
| FULL (3.6M tokens) | 25.0 | 1.7 | |
| R128 | 25.8 | 2.1 | -0.8 (-1.8 to +0.1) |
| C0 | 16.9 | 0.4 | +8.1 (+6.9 to +9.2) |
| Glimmer base | 2.0 | 0.1 | +23.0 (+21.6 to +24.4) |
| Glimmer v1, fine-tuned | 21.3 | 1.0 | +3.7 (+2.2 to +5.3) |
| Glimmer v2, fine-tuned | 26.2 | 2.4 | -1.2 (-2.4 to +0.1) |

- **FULL against R128, the main comparison: a tie in both directions** (p = 0.12 and p = 0.10; a win needed p < 0.025). Both lean towards R128.
- **The corpus helps.** FULL beats C0 by about 8 points in both directions.
- **Fine-tuning still wins into English.** Glimmer v2 beats FULL there. Into Hawrami the difference between them is not significant.

Results by variety and sentence length are in [`results/test.md`](results/test.md). They are exploratory, and none of those groups shows a clear win for
FULL.

**Size of the context** (first 50 sentences, the chart above). Random parts of the corpus scored 30.6 (128K) and 31.7 (512K) into English against 32.8 for all of it, and 24.4
and 26.7 into Hawrami against 26.0. FULL is not significantly better than either. At the same 128K tokens, the retriever's choice scored higher than a random part: 35.3 and 27.4.

**Second set, 36 everyday sentences, English to Hawrami:** FULL 35.0, R128 38.3, a difference of -3.3 (-6.7 to -0.1, p = 0.04). The references were approved by ear by a fluent speaker
but first written by an earlier fine-tuned model, so this set only compares FULL with R128, never with Glimmer ([`results/listen.md`](results/listen.md)).

### Questions about the whole corpus

Translation needs a handful of relevant examples, and finding those is what retrieval is good at. After validation suggested
the two would be close, a second task was added: 13 questions whose answer is a complete set or an absence. Examples:

- Which verbs in the verb list never occur, in any form, in the stories?
- Which word forms break the spelling rule in working note 2?
- Which stories never mention God?

The true answers come from a script and were checked by hand, and the questions were frozen before any call
([`docs/set_questions.md`](docs/set_questions.md)). Two kinds of retrieval were run at 128,000 and 500,000 tokens: plain search, and search with a
filter that first takes the entries whose block, variety or spelling label the question names. This is how much of the true answer each one puts in
front of the model:

| Retrieval | 128K tokens | 500K tokens |
| --- | ---: | ---: |
| Plain search | 22% | 54% |
| With the filter | 83% | 98% |

| Condition | Recall | Precision | F1 | Citation shows the item | Empty answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| FULL | 62% | 84% | 67% | 88% | 0 |
| R128F, 128K with the filter | 81% | 96% | 86% | 100% | 0 |
| R500F, 500K with the filter | 81% | 94% | 85% | 100% | 0 |
| R128, 128K plain | 23% | 55% | 28% | 69% | 4 |
| R500, 500K plain | 58% | 85% | 62% | 92% | 1 |

These are means over the 13 questions. An empty answer counts as zero.

- **Verdict by the rule written before scoring: a loss.** The rule compares FULL with the best retrieval version, which is R128F. FULL minus R128F is -19 points of F1
  (95% interval -32 to -7). Against R500F it is -18 (-30 to -6).
- **More filtered text didn't help.** Going from 128K to 500K tokens put more of the evidence in view (83% to 98%), but the score stayed the same.
- **Against plain search, the size of the search matters.** FULL beats R128 by 40 points (+17 to +60). Against R500 its lead is 6 points and the interval includes zero
  (-12 to +22).
- **FULL is weakest on exact word forms scattered through thousands of sentence pairs.** On five such questions it found 18% to 43% of the set.
- **FULL found more than R128F on two questions, both about absence:** verbs missing from the verb list (14 of 14 against 11) and verbs that never occur in the
  stories (18 of 20 against 12, with 7 and 6 wrong items).
- The citation check is strict about entry IDs. On the question about money, FULL cited the stories' own line numbers (JP.103) and got no credit for them. The demo
  links such numbers to their entries.
- One item counted as wrong, the gloss "world", is arguably right. FULL and R128F both gave it, so it doesn't affect the comparison.

Every question is in the demo under "Recorded runs" with the FULL and R128F answers. All five sets of answers are in [`results/runs/sets`](results/runs/sets).

A script answers such a question exactly if somebody knows the question in advance and writes it. The task here is to ask in plain English.

### How the comparison was kept fair

- **Test data.** [PARME](https://github.com/DOLMA-NLP/PARME)'s Hawrami test split, in a fixed order balanced by variety and sentence
  length. Prompts, retriever settings, reasoning effort and sentences per request were chosen on the validation split. The test split was run after
  that, under a [written protocol](docs/protocol.md).
- **Requests of equal size.** On validation, 5 sentences per request did better than 25 for R128 in both directions and for FULL into English (the only
  direction where FULL was tried at both sizes), so both use 5.
- **Leakage.** Every corpus entry outside the grammar, glossaries and verb list was compared with all 1,998 validation and test rows in English, Hawrami and Persian (exact
  match, shared 6-word sequence, contained short sentence, or 80+ character similarity). Matches were dropped before packing. The
  same filter, run later over those three, finds no match either.
- **The retrieval baseline** searches the same entries with four rankers: BM25 on words, BM25 on character 4-grams, a
  consonant-skeleton match that lets an Arabic-script query find Latin-script glossaries, and multilingual sentence embeddings.
  Grammar and glossaries get their own share of the budget, and it always receives the working notes.
- **Same prompt everywhere.** Only the corpus part of the prompt changes between conditions.

### Limits

- PARME is public, so Savant may have seen it in pretraining. The no-context condition (C0) is the only check available here.
- chrF++ measures character overlap with one reference. The PARME translators also saw a Persian version, so some references
  differ in meaning from the English. In earlier work two human translations of the same sentences agreed at about 46 chrF++
  (32 sentences), and unrelated sentences score about 10.
- Citations don't make a translation right. In the demo's recorded Hawrami-to-English example, a human wrote "I take a deep breath and stand up"; with the whole corpus Savant gave "He
  drew a deep breath and let it out", and with retrieval "He drew a deep breath and rose".
- Hawrami spelling isn't standardised. A correct translation in another spelling loses points.
- The corpus is mostly literary and biblical prose. Everyday speech is thin, especially for the Jawaru variety.
- A full-context request is slow: in the test, the median was 223 seconds when the prompt cache hit (87 of 100 requests) and 450
  seconds when it missed. R128 took a median of 89 seconds. Queueing is not included.
- The whole-corpus questions are slower still: 10 to 25 minutes each with FULL (median 15), none of them cached, against a median of about 2 minutes for R128F
  ([`results/timing.json`](results/timing.json)).
- Only one request of this size fits in the rate limit at a time, so the test covers 250 sentences per direction of the 999 available.

## Run it

```bash
git clone https://github.com/hawrami/hawrami-in-context && cd hawrami-in-context
uv sync --extra dev
uv run hic serve                   # demo on http://127.0.0.1:8787; recorded runs need no key
uv run pytest                      # 39 tests, no key needed; one is skipped in a fresh clone

cp .env.example .env               # for live runs: add your Savant key, then: set -a; . ./.env; set +a
uv run hic translate "The girl is eating an apple."
uv run hic translate "The girl is eating an apple." --sample      # 300K-token subset, cheaper to try
```

The page has three tasks: English to Hawrami, Hawrami to English, and questions about the corpus. It can run the whole corpus and retrieval side by
side. Recorded runs work without a key. They used all 35,164 entries; a fresh clone lists the 21,248 that are in the repo.

To repeat the evaluation:

```bash
uv run hic pack                                       # sizes and the context hash
uv run python scripts/fetch_books.py                  # adds the two book blocks; prints the hash d5235dad8076
uv run hic eval FULL R128 C0 --split test --n 250 --batch 5 --effort low   # resumable
uv run hic score                                      # in a fresh clone: scores the published outputs, changes nothing
uv run hic sets run && uv run hic sets score          # the whole-corpus questions
```

`scripts/build_corpus.py` shows how each corpus file was made from its source.

## Layout

| Path | What it does |
| --- | --- |
| `hic/` | Packing, prompts, client, retriever, evaluation, whole-corpus questions, scoring |
| `app/` | Demo server and page. The API key stays on the server. |
| `corpus/` | The corpus, its manifest and licences, the working notes, and the PARME validation and test rows |
| `scripts/` | Corpus builders, the book loader, ground truth for the questions, demo recorder, blind listening sheet |
| `results/` | Scores, charts, citation check, request times, and the raw Savant outputs (`runs/`) |
| `tests/` | Run offline |
| `docs/` | Evaluation protocol and whole-corpus questions, both fixed before their runs; what the demo video shows |

## Sources used directly

Everything by other people that this project uses. Full attribution and the changes made are in [`corpus/open/LICENSES.md`](corpus/open/LICENSES.md).

**In the prompt, text included in this repo**

| Source | Version | Licence | Used for |
| --- | --- | --- | --- |
| Masoud Mohammadirad, [*A grammar of Hewramî*](https://doi.org/10.5281/zenodo.17140766), Language Science Press 2026 | LaTeX, [langsci/517](https://github.com/langsci/517) at `3edb1ef` | CC BY 4.0 | HEW, HLX, VRB |
| Masoud Mohammadirad, [*A dataset of object agreement in Hewramî*](https://doi.org/10.5281/zenodo.17372963), 2025 | Zenodo 17372963 | CC BY 4.0 | NAR |
| Masoud Mohammadirad, [*Echoes of the past: Hewramî narratives*](https://doi.org/10.5281/zenodo.17140764), Open Text Collections 4, 2025 | [hawr1243a](https://github.com/OpenTextCollections/hawr1243a) at `d3df4af` | CC BY 4.0 | IGT |
| [PARME](https://github.com/DOLMA-NLP/PARME), Sina Ahmadi, Rico Sennrich and volunteer translators, [ACL 2025](https://sinaahmadi.github.io/docs/articles/ahmadi2025parme.pdf) | `6df9269` | MIT | PAR, the examples in LHN, and the validation and test sentences |
| Ako Marani, [Hawrami Kurdish TTS dataset](https://mozilladatacollective.com/datasets/cml0wtouz026wno075aq7v201), Mozilla Data Collective, steward: University of Melbourne | 1.0, transcripts only | CC BY 4.0 | MONO |
| Hawrami New Testament, translator listed as "shorsh", [Bible Translation Tools](https://content.bibletranslationtools.org/shorsh) | 27 repositories, commits in LICENSES.md | CC BY-SA 4.0 | NT, Hawrami side |
| [Berean Standard Bible](https://berean.bible/licensing.htm) | download of October 2026 | public domain | NT, English side |

**In the prompt, text not included**

| Source | Version | Licence | Used for |
| --- | --- | --- | --- |
| Sina Ahmadi, Razhan Hameed and Rico Sennrich, *Literary Translations and Synthetic Data for Machine Translation of Low-resourced Middle Eastern Languages*, IWSLT 2025, [bitext-mining](https://github.com/DOLMA-NLP/bitext-mining) | `6e09a0f` | CC BY 4.0, and the data may not be used to reconstruct a literary work | BIT and CKB, downloaded by `scripts/fetch_books.py` |

**Models, tools and references**

| Source | Version | Licence | Used for |
| --- | --- | --- | --- |
| [SubQ Savant](https://subq.ai) | `subq-savant-1.4` | commercial API | every answer |
| [potion-multilingual-128M](https://huggingface.co/minishlab/potion-multilingual-128M), Minish | `73908c3` | MIT | embeddings in the retrieval baseline only |
| Muse Glimmer 30B on [Fireworks AI](https://fireworks.ai) | `muse-glimmer-30b`, plus two fine-tunes from earlier work | hosted model; its licence was not looked up, and no weights or outputs are in this repo | the "Glimmer" comparison rows; a fine-tune also wrote the first drafts of the 36 listening sentences |
| [fastembed](https://github.com/qdrant/fastembed), [sacreBLEU](https://github.com/mjpost/sacrebleu), [tiktoken](https://github.com/openai/tiktoken) and the packages in `pyproject.toml` | pinned in `uv.lock` | Apache-2.0, Apache-2.0, MIT | embeddings, scoring, token counts |
| [Noto Naskh Arabic](https://github.com/notofonts/arabic) | included in `app/static/fonts` | [OFL 1.1](app/static/fonts/OFL.txt) | the demo page |
| D. N. MacKenzie, *The Dialect of Awroman (Hawrāmān-ī Luhōn)*, Copenhagen 1966 | | in copyright | reference only; its text is not in this repo or in the prompt |

Our own code, working notes, new sentences and Luhon sections are [MIT](LICENSE). Every other corpus file keeps its source's licence; `NT.jsonl` is
CC BY-SA 4.0. None of these authors or publishers has endorsed this project.
