# 104.98 tokens/s on a GTX 1080 Ti — Qwen4 35B A3B with up to 259,632 input tokens

**New experiment** · [V4.28 GOLDEN vs Hybrid](data/v4.28/README.md) compares warmed requests and a 122-request replay. Run the [offline checks](tests/test_v428.py) with `python -m unittest discover -s tests -v`. The measurements below cover V4.20.

**Two separate measurements.** After a long coding session, the model decoded 1,336 tokens in 12.726 seconds across two code responses with 3,473 input tokens each. That gives **104.98 tokens/s** excluding prefill. In a separate long-context test, it correctly returned a tool result at **259,632 input tokens**. That final reply was only 11 tokens, too short to estimate sustained decode speed.

![Code throughput and context capacity measured separately, with GPU expert slots over the growing conversation](charts/results.png)

## What changed on an 11 GB card?

On native Windows, one GTX 1080 Ti (Pascal SM61) shared the workload with 40 GB of DDR4-2400 system RAM. A full 16.25 GiB copy of the mixture-of-experts weights lived in pinned host RAM. The GPU cached a subset. The entire model did not fit in VRAM.

Strata's Elastic KV lets the attention cache take physical pages from GPU expert storage as the conversation grows. Starting at 16,384 KV cells left 3,363 GPU expert slots available in run C01. At the longest input, 1,710 remained. A new 8,947-token request returned **all 1,653 slots** before prefill, without a model reload.

A second test used an actual coding workflow. After a checked milestone, StateMachine opened a new OpenCode session and passed a compact record of the work. The engine saw **188,429 → 5,934 input tokens** and returned **1,220 slots**. Request setup took **440.2 ms**, including other preparation. The gap between HTTP calls was 2.74 seconds. The new session recovered a randomly generated value from the old session through Direct History and passed an independent artifact check.

The short request triggered the shrink. Closing a session alone did not do it. We observed restored slot capacity and subsequent cache hits. The server did not expose a separate count of successfully repopulated slots.

## How much time did it save?

![Two rounds of 61 requests by configuration](charts/replay.png)

| KV profile | Round 1 | Round 2 | Mean HTTP time | Functional checks | Correct tool cases |
|---|---:|---:|---:|---:|---:|
| A · fixed 128K | 340.05 s | 364.01 s | 352.03 s | 109/122 | 39/50 |
| B · elastic 128K to 256K | 355.31 s | 349.90 s | 352.61 s | 110/122 | 40/50 |
| C · elastic 16K to 256K | 326.31 s | 338.36 s | 332.33 s | 108/122 | 37/50 |

**C took 5.6% less time than A on average** across two paired rounds. It also generated fewer tokens. At a common workload of 240,000 fresh input and 11,000 output tokens, the estimated saving falls to 4.6%. Two rounds on one desktop do not establish a speed guarantee or a quality advantage. The 61-request replay included code, tool calls and retrieval tasks up to roughly 75K. The 259K test ran separately.

## Data and setup

- [Methodology, caveats and column definitions](METHODS.md)
- [All 366 replay requests plus separate probe measurements, numeric telemetry only](data/requests.csv) — filter phase = replay
- [Six run summaries](data/summary.csv) and [five verified session transitions](data/handoffs.csv)
- [Fixed control](profiles/A.json), [128K start](profiles/B.json) and [16K start](profiles/C.json) — engine argument templates and environment settings

This is a results release. The underlying requests, conversations, software, model files and expert profiles are excluded. You can recompute the comparisons from the CSVs. Exact regeneration requires the original workload and build.

## Credits

- [Niko1221 and Strata contributors](https://github.com/Niko1221/Strata) for the inference engine and Elastic KV.
- [7mz4-dev and contributors](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels) for the Pascal SM61 port and optimized kernels.
- [Omko AI](https://huggingface.co/omko-ai/Qwen4-35B-A3B-llama_cpp-GGUF) for the IQ4_XS GGUF quantization of Qwen4-35B-A3B.

Independent GTX Code V4.20 measurements by atlas-ocm.
