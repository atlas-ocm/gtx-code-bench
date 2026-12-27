# GTX Code V4.28 · Qwen4 35B A3B on a GTX 1080 Ti

**Can a 2017 GPU with 11 GB of VRAM still handle local coding work?** We tested a Windows build of Strata on a single GTX 1080 Ti with 40 GB of system RAM. Our experimental fork, **FuckWell Turbo V3**, finished a 122-request coding replay in **669.77 seconds**, compared with **680.22 seconds** for our preserved Pascal baseline. Both passed 103 of 122 functional checks.

The largest numbers came from **three different tests**.

| Measurement | Hybrid result | What we measured |
|---|---:|---|
| Short P3 benchmark | **149.32 tokens/s** | Best client-reported decode on a warm 7,094-token prompt, 256 tokens generated |
| Code editing | **174.46 tokens/s** | Engine decode for renaming a method and updating its callers, 358 tokens generated |
| Long context | **259,632 input tokens** | Correct tool result after reading the entire input, 11 tokens generated |

The median P3 result was **137.89 tokens/s** across ten warm runs, compared with **137.49** for the baseline. The difference was smaller than the variation between processes. We kept the baseline for daily use.

## Who built what

| Layer | Authors and contributions |
|---|---|
| Inference engine | [Niko1221 and the Strata contributors](https://github.com/Niko1221/Strata) developed Strata, including Elastic KV and the underlying inference and speculative decoding machinery. |
| Pascal support | [7mz4-dev and contributors](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels/tree/ad1472d12a87b801c54521438c7820f8cf9ba1cc) brought Strata to Pascal SM61. [Myrinia’s Turbo contribution](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels/pull/16) supplied DP4A prefill and decode optimizations and profiling work. Both builds in this comparison inherit that work. |
| Model quantization | [Omko AI](https://huggingface.co/omko-ai/Qwen4-35B-A3B-llama_cpp-GGUF) provided the IQ4_XS GGUF used in these tests. |
| FuckWell Turbo V3 and GTX Code | [atlas-ocm](https://github.com/atlas-ocm) built and tested the Windows fork, implemented a Pascal-specific UP32 path, adapted selected upstream patches, and developed the GTX Code workflow and benchmark suite. |

### What we changed in FuckWell Turbo V3

We started from the Pascal port of [Strata revision 781d7d5](https://github.com/Niko1221/Strata/commit/781d7d55abe30e99eb9394a8601f68536cf99f6c). **Classic** is our local development branch. **Hybrid** is the configuration we tested with both of the following changes enabled.

- **UP32 on SM61.** We adapted the idea behind [nentor’s work on SM86](https://github.com/Niko1221/Strata/pull/8778) to the Lite model geometry (width 2,048, rank 256, four channels). One CUDA thread block handles a full 32-column quantization group. That removes synchronization between two halves of the group. We used this path only for verification windows up to five tokens. At eight tokens the original kernel was faster.
- **Zero Copy Combine.** We backported the mapped-memory approach from [osnoser1’s Strata PR #9539](https://github.com/Niko1221/Strata/pull/9539) to the older single-GPU engine. The combine kernel reads CPU expert results directly from pinned host memory and GPU expert results from VRAM. The four-token verification graph went from 1,578 to 1,498 nodes.

We also ported the final-layer fix from [osnoser1’s PR #8528](https://github.com/Niko1221/Strata/pull/8528). We kept the optional head fusion disabled because enabling it changed the output sequence in our checks. Our four-column Q4_K Down variant ran faster in isolation but slowed P3 in both pairs, so we left it off.

## What survived the full benchmark?

**GOLDEN** is the preserved native Windows Pascal build. Each build ran in two fresh processes, in GOLDEN → Hybrid → Hybrid → GOLDEN order. Each process ran the port’s five-prompt suite, one P3 primer, then five timed P3 repeats. The first P3 reused no input tokens. Each timed repeat reused 7,089 of 7,094. All 20 repeats generated 256 tokens.

| P3 measurement | GOLDEN | Hybrid |
|---|---:|---:|
| First P3 in each process, tokens/s | 116.91, 127.99 | 127.54, 127.28 |
| Median of ten warm repeats, tokens/s | 137.49 | 137.89 |
| Warm range, tokens/s | 130.83–141.62 | 132.21–146.09 |
| Aggregate engine decode, tokens/s | 136.53 | 136.80 |
| Mean verification time per window | 27.93 ms | 27.94 ms |

![Short P3 screening results alongside all 20 warm repeats in four independent processes](charts/v428-p3.png)

The **149.32** peak came from a separate short run. The engine timed the same response at **148.32 tokens/s** (256 tokens in 1.726 seconds). A second short process peaked at 146.62. In the full suite, Hybrid peaked at 146.09.

We checked the arithmetic separately with the expert cache fixed at 3,500 slots and adaptation off. Across the build comparisons leading to Hybrid, each adjacent pair matched on all **375,708,160 FP32 logit values** from 338 records and returned the same five answers. The live runs used automatic cache sizing and adaptation. Outputs varied even between baseline runs.

## Coding replay and long context

We replayed the same 61 requests twice per build with reasoning set to **LOW**. The 244 request executions covered coding, tool calls and retrieval up to about 75K tokens. Times below sum HTTP request durations, including prefill and generation. They exclude model loading and pauses between requests.

| Replay metric | GOLDEN | Hybrid |
|---|---:|---:|
| Round 1 | 339.305 s | 342.201 s |
| Round 2 | 340.913 s | 327.565 s |
| Total | 680.22 s | 669.77 s |
| Engine prefill / decode, tokens/s | 1,104.35 / 94.29 | 1,107.67 / 96.15 |
| Output tokens, including reasoning | 21,941 | 21,546 |
| MTP draft acceptance | 73.29% | 68.76% |
| Strict checks | 88/122 | 88/122 |
| Functional checks | 103/122 | 103/122 |

Hybrid took **1.54% less time** overall. It lost the first round and generated 395 fewer tokens across both rounds. These two runs cannot isolate a kernel speedup. On four extra code-generation checks, GOLDEN passed 4/4 and Hybrid passed 3/4.

**Editing.** Hybrid passed eight checks covering renames, a defect fix, documentation, a refactor, TypeScript annotations, a unified diff and new code. Aggregate engine decode was **152.04 tokens/s**. The fastest case was the method rename. The new-code case reached 98.65 tokens/s. This test used temperature zero with thinking off.

**Memory.** A 16.25 GiB copy of the expert weights lived in pinned system RAM. The GPU cached a subset. With Elastic KV, both builds correctly returned a tool result at 259,632 fresh input tokens. The input alone took about four minutes to process. A subsequent 8,950-token request returned 1,651 slots to the GPU expert cache on each build.

**Session continuity.** In a separate Hybrid run, GTX Code’s StateMachine opened a new OpenCode session after a checked milestone. Input fell from 122,640 to 5,932 tokens, and Strata returned 813 expert slots without reloading the model. The worker used Direct History to read the earlier session and recovered a random identifier from the saved tool output. The final artifact passed. GOLDEN wrote labels alongside the requested values and failed the first check, so it never reached the handoff. One attempt per build cannot establish a reliability difference.

## Data and measurement notes

- [V4.28 selected request measurements](data/v428.csv) include the two short screens, four full suites with warm repeats, all 244 replay requests, two long probes and the selected edit profile. [Screening and ablation results](data/v428-ablation.csv) show changes we kept and rejected.
- Both builds used native Windows, Pascal SM61, Turbo DP4A, IQ4_XS and probabilistic top MTP Spec 8. P3 used a 98,304-entry draft vocabulary. The LOW replay used 32,768 entries and int8 Elastic KV starting at 16,384 cells, growing in steps of 8,192 up to 262,144.
- In the request CSV, filter by `phase`. For the warm P3 median use `suite` rows whose request starts with `warm` and take the median of `client_decode_tps` for each build. For aggregate engine throughput divide total generated tokens by total decode seconds. For the replay, strict checks enforce the expected output format. Functional checks also credit usable answers that differ in formatting. Blank fields mean the measurement or check was inapplicable or unavailable.
- This repository contains benchmark data and documentation. The local fork, GTX Code and StateKernel sources, model files, private prompts and session logs are excluded. The measurements support recalculation of the tables. Exact regeneration requires the original workloads and builds.

## Earlier study

[V4.20 — Elastic KV and StateMachine](V4.20.md) covers the earlier 104.98 tokens/s code measurement, 366-request KV comparison and session handoffs. The [original methodology](METHODS.md) and [launch templates](profiles/) belong to that study.
