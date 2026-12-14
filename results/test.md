### Hawrami to English (test)

| System | Sentences | Context tokens | chrF++ (95% CI) | BLEU | FULL minus this (95% CI) | p |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| C0 | 250 | 514 | 23.9 (22.5 to 25.5) | 4.8 | +8.4 (+6.6 to +10.3) | 0.000 |
| R128 | 250 | 129,008 | 33.6 (31.7 to 35.7) | 12.0 | -1.3 (-2.9 to +0.3) | 0.120 |
| T128 | 50 | 129,876 | 30.6 (26.2 to 35.6) | 11.1 | +2.1 (-1.0 to +5.3) | 0.176 |
| T512 | 50 | 517,164 | 31.7 (28.1 to 35.9) | 9.3 | +1.0 (-1.9 to +3.7) | 0.475 |
| FULL | 250 | 3,596,958 | 32.4 (30.4 to 34.5) | 11.3 | - | - |
| Glimmer-base | 250 | - | 20.2 (18.9 to 21.5) | 2.3 | +12.2 (+10.2 to +14.2) | 0.000 |
| Glimmer-v1 | 250 | - | 34.7 (32.5 to 37.2) | 15.8 | -2.4 (-4.4 to -0.4) | 0.018 |
| Glimmer-v2 | 250 | - | 36.3 (34.1 to 38.7) | 17.3 | -4.0 (-6.0 to -1.9) | 0.000 |

Exploratory breakdown (groups looked at after the run, no correction for multiple looks):

| Group | Sentences | FULL | R128 | FULL minus R128 (95% CI) |
| --- | ---: | ---: | ---: | --- |
| variety Hawraman Takht | 83 | 33.5 | 34.0 | -0.5 (-3.5 to +2.5) |
| variety Jawaru | 84 | 28.8 | 29.8 | -1.0 (-3.1 to +1.1) |
| variety Lhon | 83 | 35.2 | 37.9 | -2.8 (-6.0 to +0.5) |
| 1 to 6 words | 62 | 32.9 | 33.6 | -0.7 (-5.0 to +3.7) |
| 7 to 11 words | 123 | 30.9 | 33.1 | -2.2 (-4.5 to +0.1) |
| 12 or more words | 65 | 33.8 | 34.4 | -0.5 (-3.3 to +2.2) |

### English to Hawrami (test)

| System | Sentences | Context tokens | chrF++ (95% CI) | BLEU | FULL minus this (95% CI) | p |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| C0 | 250 | 509 | 16.9 (15.9 to 18.0) | 0.4 | +8.1 (+6.9 to +9.2) | 0.000 |
| R128 | 250 | 128,590 | 25.8 (24.6 to 27.1) | 2.1 | -0.8 (-1.8 to +0.1) | 0.103 |
| T128 | 50 | 129,881 | 24.4 (21.8 to 27.4) | 1.3 | +1.6 (-1.6 to +5.1) | 0.371 |
| T512 | 50 | 517,169 | 26.7 (23.4 to 30.7) | 3.3 | -0.7 (-2.8 to +1.2) | 0.475 |
| FULL | 250 | 3,596,964 | 25.0 (23.9 to 26.2) | 1.7 | - | - |
| Glimmer-base | 250 | - | 2.0 (1.3 to 2.9) | 0.1 | +23.0 (+21.6 to +24.4) | 0.000 |
| Glimmer-v1 | 250 | - | 21.3 (19.6 to 22.9) | 1.0 | +3.7 (+2.2 to +5.3) | 0.000 |
| Glimmer-v2 | 250 | - | 26.2 (24.8 to 27.6) | 2.4 | -1.2 (-2.4 to +0.1) | 0.075 |

Exploratory breakdown (groups looked at after the run, no correction for multiple looks):

| Group | Sentences | FULL | R128 | FULL minus R128 (95% CI) |
| --- | ---: | ---: | ---: | --- |
| variety Hawraman Takht | 83 | 26.8 | 28.3 | -1.5 (-3.2 to -0.0) |
| variety Jawaru | 84 | 22.5 | 23.6 | -1.1 (-2.8 to +0.6) |
| variety Lhon | 83 | 25.4 | 24.8 | +0.6 (-1.2 to +2.4) |
| 1 to 6 words | 62 | 24.8 | 25.1 | -0.2 (-3.5 to +3.0) |
| 7 to 11 words | 123 | 24.5 | 25.4 | -0.8 (-2.2 to +0.5) |
| 12 or more words | 65 | 25.7 | 26.6 | -1.0 (-2.5 to +0.4) |
