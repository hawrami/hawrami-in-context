# Whole-corpus questions

**Added after validation.** Validation suggested that a strong retriever translates about as well as the whole corpus. Translation needs a few
relevant examples, which is what retrieval is good at. Some questions about a language are different: the answer is a complete set, or the fact
that something never occurs. This second task tests those. It was designed after the validation results and before any test result was
scored, and no question was sent to Savant before the file below was frozen.

## How the questions were chosen (written before the questions)

Types, taken from things people ask of a corpus:

1. words spelled differently under different conventions
2. every attested form of a word in one dialect, or of one verb
3. places where a stated rule and the actual usage differ
4. things on one list that are missing from another, or that never occur in the texts
5. which texts mention something, and which never do
6. patterns that hold across a whole list

Rules:

- The true set has 5 to 25 items and can be settled by a script over the corpus. I checked every item by hand. Savant was not used.
- A borderline item (a homograph, a likely typing error, the same word in another spelling) goes on an "either way" list: giving it is neither
  right nor wrong.
- A question is dropped if a script cannot settle it. Dropped: which English meanings have different everyday words in Takht and Lhon (the corpus
  has no parallel Takht and Lhon text, so any answer would be a judgement), and which Sorani words from note LRN 13 still occur in the sentence
  pairs (most hits were homographs).
- At most three questions per type, and no question needs the blocks that are not in this repo.

## Conditions and scoring

- **FULL**: the whole corpus.
- **R128** and **R500**: the translation baseline's four rankers over the full text of every entry (IDs, varieties, localities and labels included),
  in one shared ranking, with a budget of 128,000 or 500,000 tokens.
- **R128F** and **R500F**: the same, plus a metadata filter. If the question names a block (NAR), a variety (Jawaru) or a label (H), matching entries
  come first. This is the strongest retrieval setup here, and the comparison that matters most is FULL against R128F.
- The retriever's weights were picked to put the most evidence in view, which favours retrieval. That needs no model output.
- One question per request, low effort, same model, same system prompt as the translation runs.
- **Recall** and **precision** of the items after light normalisation (`hic/setqa.py`), and F1. Means over questions, with a paired bootstrap over
  questions. With 13 questions only large differences can be told apart.
- **Citations:** for each correct item, whether at least one cited entry really shows it.
- **Coverage**, measured without a model: the share of the true items whose evidence is in the retrieved text at all. It is the ceiling for the retrieval
  conditions.
- The result is reported whichever way it goes.

If you know a question in advance, a script answers it exactly. That is how the truth was built. The task asks whether the model can answer
such a question cold.

## Before the first call

Coverage, measured before any request: R128 22%, R500 54%, R128F 83%, R500F 98%. So plain retrieval cannot answer most of these, while the
filtered retriever usually holds the evidence. For FULL to be worth its size here it has to beat R128F, or match it without anybody having to
write the filter.

Frozen 2026-12-12 00:19 CST: questions and truth `corpus/eval/set_questions.jsonl` sha256 fb7760a2409d, prompt `hic/prompts/sets.txt` d0ef828b8624, code
`hic/setqa.py` 36a487f65077.

The scoring report in `hic/setqa.py` was extended before scoring (empty answers, verdict line); requests, prompts, retrieval and grading are
unchanged.

## What counts as a win (added 2026-12-12 06:01 CST, before any scoring)

At this point the R128 and R128F requests had finished and I had seen the number of items each answer contained in the run log, but no scores. No FULL or
R500 request had been sent.

- The deciding number is mean F1 over the 13 questions. FULL is compared with the retrieval version that has the highest mean F1. Picking the best
  of four afterwards favours retrieval.
- **Win:** the 95% paired bootstrap interval of FULL minus that version lies above zero. **Loss:** it lies below zero. **Tie:** it includes zero. If the interval also
  reaches beyond 10 points either way, the tie is called inconclusive, because a real difference of that size could be hidden in it.
- Recall, precision, citation checks and the comparison with every other retrieval version are reported beside it.
- An empty or unreadable answer counts as zero in the means. The number of those is reported separately, together with the means over the
  answered questions, so that a refusal is not mistaken for a wrong answer.

## Result

A loss against the best retrieval version (R128F), by the rule above: see [`results/sets.md`](../results/sets.md). The frozen truth was not changed after scoring. One
borderline item should have been on the "either way" list: the gloss "world" in `two-genders` is marked .F in some entries and as world-M or worlds.M in others. FULL
and R128F both gave it and both were marked wrong for it.
