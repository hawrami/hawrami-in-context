# Validation runs

These runs chose the settings in docs/protocol.md. Names read condition, effort, then requests of 5 sentences (`b5`) or 25 (no suffix). `noNEW` leaves out the
new sentences. FULL was run on only 25 sentences per direction at 5 per request, so the intervals are wide.

What was decided: 5 sentences per request for FULL and R128, low effort, and the new sentences stay in (with them minus without, 100 sentences: +1.0
to English, interval -1.1 to +3.1; +0.3 to Hawrami, -1.5 to +2.0, so no measurable effect either way).

### Hawrami to English (val)

| System | Sentences | Context tokens | chrF++ (95% CI) | BLEU | FULL-low-b5 minus this (95% CI) | p |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| C0-high | 25 | 1,527 | 28.2 (22.9 to 33.9) | 10.0 | +7.2 (+1.8 to +12.7) | 0.011 |
| C0-low | 25 | 1,527 | 27.1 (22.7 to 31.0) | 6.3 | +8.3 (+2.2 to +14.5) | 0.006 |
| FULL-low | 25 | 3,597,971 | 34.1 (29.4 to 38.5) | 10.7 | +1.3 (-4.2 to +7.0) | 0.656 |
| FULL-low-b5 | 25 | 3,596,953 | 35.4 (27.5 to 43.3) | 15.8 | - | - |
| R128-high | 25 | 130,093 | 33.0 (27.3 to 39.5) | 11.1 | +2.4 (-5.7 to +10.3) | 0.556 |
| R128-high-b5 | 25 | 129,078 | 37.8 (30.6 to 45.0) | 17.0 | -2.4 (-7.3 to +2.4) | 0.326 |
| R128-low | 25 | 130,093 | 32.8 (27.5 to 38.1) | 11.6 | +2.6 (-5.3 to +10.2) | 0.521 |
| R128-low-b5 | 25 | 129,078 | 39.0 (31.4 to 46.5) | 19.8 | -3.6 (-8.3 to +0.4) | 0.080 |
| R128-noNEW-low-b5 | 25 | 129,045 | 36.1 (31.0 to 41.6) | 15.7 | -0.7 (-7.2 to +5.3) | 0.797 |

### English to Hawrami (val)

| System | Sentences | Context tokens | chrF++ (95% CI) | BLEU | FULL-low-b5 minus this (95% CI) | p |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| C0-high | 25 | 1,178 | 20.5 (17.6 to 23.5) | 1.1 | +4.6 (+1.3 to +8.0) | 0.006 |
| C0-low | 25 | 1,178 | 17.3 (14.7 to 20.0) | 0.9 | +7.8 (+5.2 to +10.9) | 0.000 |
| FULL-low-b5 | 25 | 3,596,961 | 25.1 (21.9 to 28.5) | 3.4 | - | - |
| R128-high | 25 | 129,652 | 24.3 (21.2 to 27.6) | 2.1 | +0.8 (-1.7 to +3.1) | 0.501 |
| R128-high-b5 | 25 | 128,770 | 26.7 (22.9 to 30.2) | 3.7 | -1.6 (-4.2 to +0.8) | 0.216 |
| R128-low | 25 | 129,652 | 24.9 (21.6 to 28.7) | 3.1 | +0.2 (-2.3 to +2.5) | 0.854 |
| R128-low-b5 | 25 | 128,770 | 25.8 (22.6 to 29.2) | 3.5 | -0.6 (-4.2 to +2.7) | 0.734 |
| R128-noNEW-low-b5 | 25 | 128,740 | 27.7 (24.0 to 32.4) | 4.2 | -2.5 (-5.6 to +0.0) | 0.054 |
