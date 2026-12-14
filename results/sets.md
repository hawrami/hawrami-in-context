# Whole-corpus questions

13 questions, frozen before any call (docs/set_questions.md). Task added after validation.

| Condition | Recall | Precision | F1 | Citation shows the item | Evidence in view |
| --- | --- | --- | --- | --- | --- |
| FULL | 62% | 84% | 67% | 88% | 100% |
| R128F | 81% | 96% | 86% | 100% | 83% |
| R500F | 81% | 94% | 85% | 100% | 98% |
| R128 | 23% | 55% | 28% | 69% | 22% |
| R500 | 58% | 85% | 62% | 92% | 54% |

Empty or unreadable answers count as zero above. They are counted here, with the means over the questions each condition did answer:

| Condition | Empty | Recall when answered | Precision when answered | Wrong items, all questions |
| --- | ---: | --- | --- | ---: |
| FULL | 0 | 62% | 84% | 29 |
| R128F | 0 | 81% | 96% | 8 |
| R500F | 0 | 81% | 94% | 13 |
| R128 | 4 | 34% | 80% | 46 |
| R500 | 1 | 63% | 92% | 13 |

Means over questions. Paired bootstrap over questions, 95% interval:

- FULL minus R128F, recall: -18 points (-34 to -3)
- FULL minus R128F, precision: -12 points (-24 to -3)
- FULL minus R128F, f1: -19 points (-32 to -7)
- FULL minus R500F, recall: -19 points (-36 to -3)
- FULL minus R500F, precision: -10 points (-23 to -0)
- FULL minus R500F, f1: -18 points (-30 to -6)
- FULL minus R128, recall: +39 points (+16 to +60)
- FULL minus R128, precision: +28 points (+2 to +55)
- FULL minus R128, f1: +40 points (+17 to +60)
- FULL minus R500, recall: +4 points (-17 to +26)
- FULL minus R500, precision: -1 points (-20 to +20)
- FULL minus R500, f1: +6 points (-12 to +22)

Verdict by the rule in docs/set_questions.md, against the best retrieval version (R128F): **loss**.

| Question | True items | FULL recall / precision | R128F recall / precision | R500F recall / precision | R128 recall / precision | R500 recall / precision | R128 / R500 evidence in view |
| --- | --- | --- | --- | --- | --- | --- | --- | 
| spell-d | 22 | 23% / 50% | 36% / 100% | 32% / 100% | 5% / 100% | 9% / 100% | 4% / 9% |
| say-jawaru | 14 | 43% / 40% | 100% / 100% | 79% / 100% | 0% / 0% | 57% / 100% | 0% / 57% |
| pronoun-lhon | 18 | 28% / 83% | 56% / 100% | 100% / 100% | 28% / 100% | 28% / 100% | 28% / 50% |
| know-igt | 18 | 89% / 100% | 94% / 100% | 94% / 100% | 17% / 100% | 78% / 100% | 17% / 78% |
| rare-d | 17 | 29% / 83% | 53% / 100% | 100% / 77% | 0% / 0% | 0% / 0% | 0% / 0% |
| two-genders | 16 | 75% / 92% | 81% / 93% | 81% / 100% | 0% / 0% | 50% / 89% | 0% / 50% |
| but-takht | 11 | 18% / 100% | 91% / 100% | 64% / 100% | 73% / 100% | 91% / 100% | 73% / 100% |
| not-in-verb-list | 14 | 100% / 82% | 79% / 92% | 79% / 79% | 29% / 10% | 93% / 93% | 29% / 100% |
| never-in-stories | 20 | 90% / 72% | 60% / 67% | 80% / 80% | 5% / 100% | 35% / 78% | 5% / 35% |
| stories-king | 23 | 87% / 100% | 100% / 100% | 78% / 100% | 61% / 100% | 96% / 100% | 61% / 100% |
| stories-money | 14 | 79% / 92% | 100% / 100% | 71% / 100% | 71% / 100% | 100% / 100% | 71% / 100% |
| stories-no-god | 6 | 50% / 100% | 100% / 100% | 100% / 86% | 17% / 11% | 100% / 40% | 0% / 0% |
| alternation | 17 | 100% / 94% | 100% / 100% | 100% / 100% | 0% / 0% | 18% / 100% | 0% / 18% |
