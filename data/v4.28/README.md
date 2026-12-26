# GTX Code V4.28 · GOLDEN vs Hybrid

On a GTX 1080 Ti 11 GB running Qwen4-35B-A3B Lite IQ4_XS under native Windows, Hybrid gained **0.395 tokens/s (+0.29%)** on the median warmed P3 request. The observed ranges overlapped. GOLDEN remains the control.

| Measurement | GOLDEN (A) | Hybrid (B) |
|---|---:|---:|
| Warm P3 · median HTTP tokens/s | 137.490 | 137.885 |
| Warm P3 · min to max HTTP tokens/s | 130.83–141.62 | 132.21–146.09 |
| Warm P3 · aggregate engine decode tokens/s | 136.526 | 136.803 |
| LOW replay · total request time (s) | 680.218 | 669.766 |
| LOW replay · generated tokens | 21,941 | 21,546 |
| LOW replay · strict checks passed | 88/122 | 88/122 |
| LOW replay · functional checks passed | 103/122 | 103/122 |
| LOW replay · accepted drafts | 73.29% | 68.76% |

Hybrid finished the LOW replay 10.452 seconds sooner (1.54%) and produced 395 fewer tokens (1.80%). The output lengths differed, so the time difference alone cannot isolate the effect of the engine changes. Equal pass counts also leave open which individual requests passed.

## What the files contain

[results.json](results.json) has four aggregates. A is the GOLDEN Elast build. B uses UP32, mapped combine (Zero Copy) and the original Spec 8 table.

- **RA and RB** cover warmed P3. Four independent processes ran in order RA1, RB1, RB2, RA2. Each ran P1–P5, a primer and five measured P3 repeats. Each repeat reused 7,089 of 7,094 input tokens and generated 256 tokens. The table separates the median HTTP rate from aggregate engine decode.
- **LA and LB** cover 122 LOW requests per build. The `wall` field sums request intervals in seconds, excluding model load time and gaps between requests.

[economics.csv](economics.csv) lists exploratory comparisons and the final ABBA run. The `from`, `to` and `delta` columns are in tokens/s. Only **Final ABBA** links directly to the RA and RB medians. The exploratory Hybrid gain of 8.07 tokens/s used different runs and a different baseline.

**Open measurement question** · The final CSV row reports a window time change of +0.1476 ms. Subtracting the JSON `window_ms` values gives 32.320 − 32.163 = +0.157 ms. The aggregates alone cannot explain the difference. Both values are preserved. The checks leave the window time and slot deltas unverified.

## Check the numbers

Run `python -m unittest discover -s tests -v` from the repository root with Python 3. The [tests](../../tests/test_v428.py) use only the standard library. They check counts, ranges, draft acceptance, tokens per window, throughput differences and the link between the two files.

These checks run offline. Recomputing medians from individual requests or repeating the hardware experiment would require the original private workload, logs and local build. This release contains only aggregate data for V4.28.
