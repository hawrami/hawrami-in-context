# What the demo video shows (64 seconds, captions, no voice)

The video drives the real page with **Recorded runs**, so the waits are skipped; the page shows each run's date and real time. To see the same thing:
`HIC_PUBLIC=1 uv run hic serve`, then open http://127.0.0.1:8787. No key is needed. `HIC_PUBLIC=1` hides the text of the books in copyright.

| Time | On screen |
| --- | --- |
| 0:00 | The page: what Hawrami is |
| 0:06 | The corpus table: 3.6 million tokens in one prompt, no training, no search index |
| 0:17 | Recorded run "I did not see your brother, but my sister saw him yesterday.", and the corpus entry behind one word |
| 0:33 | "Stories that mention money": 11 of 14 from the whole corpus, 14 of 14 from filtered search |
| 0:43 | "Verbs that never occur in the stories": 18 of 20 from the whole corpus, 12 from filtered search, with 7 and 6 wrong items |
| 0:51 | The results table from the README |
| 1:00 | The repository address |

The second question is one of only two on which the whole corpus found more than filtered search. On average filtered search is ahead by 19 points of F1.
