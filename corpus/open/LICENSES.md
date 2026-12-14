# Licences of the corpus files

The MIT licence at the top of this repository covers the code, `LRN.jsonl`, `NEW.jsonl` and the original text in `LHN.jsonl`. Every other file here keeps
the licence of its source. Full licence texts are in [`licenses/`](licenses).

| File | Source and author | Licence | What was changed |
| --- | --- | --- | --- |
| `PAR.jsonl`, `../eval/parme_*.jsonl`, and the quoted examples in `LHN.jsonl` | [PARME](https://github.com/DOLMA-NLP/PARME) at `6df9269`, copyright 2025 Sina Ahmadi; Ahmadi, Sennrich and volunteer translators, ACL 2025 | [MIT](licenses/PARME-MIT.txt) | Hawrami part only. Training rows that overlap the validation or test rows were removed. Encoding was normalised. |
| `HEW.jsonl`, `HLX.jsonl`, `VRB.jsonl` | Masoud Mohammadirad, *A grammar of Hewramî*, Language Science Press 2026, [doi:10.5281/zenodo.17140766](https://doi.org/10.5281/zenodo.17140766), from the [LaTeX sources](https://github.com/langsci/517) at `3edb1ef` | [CC BY 4.0](licenses/CC-BY-4.0.txt) | LaTeX was converted to plain text and split into numbered entries. Figures and the bibliography were left out. |
| `NAR.jsonl` | Masoud Mohammadirad, *A dataset of object agreement in Hewramî*, 2025, [doi:10.5281/zenodo.17372963](https://doi.org/10.5281/zenodo.17372963) | [CC BY 4.0](licenses/CC-BY-4.0.txt) | Only the sentence and translation columns were kept, as numbered entries. |
| `IGT.jsonl` | Masoud Mohammadirad, *Echoes of the past: Hewramî narratives*, Open Text Collections 4, Language Science Press 2025, [doi:10.5281/zenodo.17140764](https://doi.org/10.5281/zenodo.17140764), from the [CLDF data, hawr1243a](https://github.com/OpenTextCollections/hawr1243a) at `d3df4af` | [CC BY 4.0](licenses/CC-BY-4.0.txt) | Each word was joined with its gloss, as numbered entries. |
| `MONO.jsonl` | Ako Marani, [Hawrami Kurdish TTS dataset](https://mozilladatacollective.com/datasets/cml0wtouz026wno075aq7v201), Mozilla Data Collective; steward: University of Melbourne | [CC BY 4.0](licenses/CC-BY-4.0.txt) | Only the transcripts are used, as numbered entries. No audio is included. Encoding was normalised. |
| `NT.jsonl` | Hawrami New Testament, translated from the Persian ULB by the translator listed as "shorsh", from [Bible Translation Tools](https://content.bibletranslationtools.org/shorsh); English from the [Berean Standard Bible](https://berean.bible) (public domain) | [CC BY-SA 4.0](licenses/CC-BY-SA-4.0.txt) | The Hawrami was paired with the English verses passage by passage. Pairs with an implausible length ratio were removed. Encoding was normalised. This adapted file is also CC BY-SA 4.0. |

`scripts/fetch_books.py` also downloads 13,900 literary sentence pairs that are **not in this repo**: Sina Ahmadi, Razhan Hameed and Rico
Sennrich, *Literary Translations and Synthetic Data for Machine Translation of Low-resourced Middle Eastern Languages*, IWSLT 2025,
[DOLMA-NLP/bitext-mining](https://github.com/DOLMA-NLP/bitext-mining), CC BY 4.0 with the extra term "Use of the data to reconstruct any
original literary work is not permitted." The script shuffles the rows and removes any that overlap the test set.

None of these authors or publishers has endorsed this project.

D. N. MacKenzie's *The Dialect of Awroman* (1966) is cited as a reference. None of its text is in this repository or in the prompt behind any published result.

## New Testament repositories

Each book is `https://content.bibletranslationtools.org/shorsh/hac_<book>_text_reg`, used at these commits: 1co `ac1804b6d9`, 1jn `55d4ee57c3`, 1pe `21359c5b08`, 1th `b3c41f1abc`, 1ti `bb3fe5755a`, 2co `01e6d48f33`, 2jn `1ff268c34b`, 2pe `1f6e33be17`, 2th `1b7e5d0065`, 2ti `f28b380b8e`, 3jn `79e7172488`, act `12a99b58dd`, col `f3528aff60`, eph `fd64bd22f0`, gal `9ee7616f90`, heb `2ab79604e8`, jas `c31393605e`, jhn `1f1d7444f0`, jud `e9ce4c0719`, luk `f1cb8e6b71`, mat `137eedf291`, mrk `97179031a6`, phm `384e08b863`, php `35482d4a0c`, rev `f597d5b41f`, rom `b1a31c7fb6`, tit `5da0f570b0`.
