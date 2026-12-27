# GTX Code V4.28 · FuckWell Turbo V3 on a GTX 1080 Ti

We built **FuckWell Turbo V3**, a native Windows fork of the community Pascal port of Strata, to run Qwen4 35B A3B on a single GTX 1080 Ti with 11 GB of VRAM and 40 GB of system RAM. We implemented a 32-column CUDA kernel for Pascal, adapted Zero Copy Combine to the older engine, and checked both changes against the original computations.

| Test | Control | Hybrid | Observed change |
|---|---:|---:|---:|
| Short P3 screen · same binary, both changes off vs on | 136.595 tokens/s | 144.665 tokens/s | **+5.91% throughput** |
| Full P3 ABBA · preserved Pascal build vs Hybrid after the five-prompt suite | 137.490 tokens/s | 137.885 tokens/s | **+0.29% throughput** |
| Coding replay · 122 requests per build, LOW reasoning | 680.22 s | 669.77 s | **1.54% less time** |

**In the full comparison, variation between processes exceeded the gain.** Both builds passed 103 of 122 functional replay checks. We kept the preserved Pascal build for daily use and retained Hybrid as an experimental profile.

## What we engineered

**Classic** is our development branch, based on the Pascal port of [Strata revision 781d7d5](https://github.com/Niko1221/Strata/commit/781d7d55abe30e99eb9394a8601f68536cf99f6c). **Hybrid** enables UP32 and Zero Copy Combine together. **GOLDEN** is the preserved native Windows Pascal build used in the full comparison.

### UP32 · one CUDA block per quantization group

We adapted the idea behind [nentor’s SM86 work](https://github.com/Niko1221/Strata/pull/8778) to Pascal SM61 and the Lite model geometry (width 2,048, rank 256, four channels). Our kernel assigns all 32 columns of a quantization group to one CUDA block. This removes an atomic operation and a global memory fence between the two halves of the group.

We timed the full GR read in a kernel microbenchmark with the residual update and fused quantization enabled. At a four-token verification window, it fell from **45.54 to 43.05 µs** per read, a 5.47% reduction. At eight tokens it rose from 72.51 to 74.48 µs. We therefore limited UP32 to windows of five tokens or fewer and kept the original kernel for wider windows.

### Zero Copy Combine · fewer transfers between CPU and GPU

We backported the mapped-memory approach from [osnoser1’s Strata PR #9539](https://github.com/Niko1221/Strata/pull/9539) to the older single-GPU engine. Our integration lets the combine kernel read CPU expert results directly from pinned host memory while reading GPU expert results from VRAM. It preserves the wait for the CPU to finish writing.

The four-token verification graph went from **1,578 to 1,498 nodes**. In the short Zero Copy comparison, mean time per decode window fell by **0.902 ms**. Graph size and elapsed time measure different effects.

### Numerical validation

We fixed the expert cache at 3,500 slots, started from the same expert ranking and disabled adaptation. In each adjacent build comparison leading to Hybrid, we checked **375,708,160 FP32 logit values across 338 records**. We found zero differences. The five answers matched, and both sides accepted 928 of 1,088 MTP drafts. This check covers the recorded inputs. Live tests used automatic cache sizing and adaptation, and outputs varied even between GOLDEN runs.

## Short P3 tests · which changes helped?

P3 is a 7,094-token prompt from the Pascal port’s benchmark. Each process ran P3 once cold and three times warm. We took the median client-reported decode rate of those three warm requests, then averaged the process medians for each setting. The counts below show independent processes before and after each change.

| Change | Processes | Before → after (tokens/s) | Change | Decision |
|---|:---:|---:|---:|---|
| Four-column Q4_K Down | 2 → 2 | 142.425 → 139.195 | −2.27% | Faster in isolation, slower in both P3 pairs. Left off. |
| Zero Copy Combine alone | 2 → 2 | 136.500 → 140.580 | +2.99% | Enabled in Hybrid. |
| UP32 alone | 2 → 1 | 136.595 → 143.120 | +4.78% | Enabled for short windows. |
| Existing PLE fusion option alone | 2 → 1 | 136.595 → 142.980 | +4.67% | Tested again with Hybrid. |
| **UP32 + Zero Copy** | **2 → 2** | **136.595 → 144.665** | **+5.91%** | Advanced to the full ABBA comparison. |
| Add PLE fusion to Hybrid | 2 → 2 | 144.665 → 138.980 | −3.93% | Left off. The two process medians were 146.80 and 131.16. |

**Removing one change at a time** brought Hybrid from 144.665 to 142.120 tokens/s without UP32 (−1.76%) and to 143.120 without Zero Copy (−1.07%). Each removal had one process. The standalone comparisons used different controls during development, so their percentages cannot be added. The [ablation CSV](data/v428-ablation.csv) identifies each run and records changes in window time and expert cache capacity.

The combined screen also illustrates why throughput needs a second check. Mean time per window changed by only **+0.008 ms** with both changes enabled. One Hybrid process averaged 4.84 tokens per window, compared with 4.47 and 4.49 in the two control processes. The 5.91% throughput gain includes that variation.

We separately ported the final-layer correction from [osnoser1’s PR #8528](https://github.com/Niko1221/Strata/pull/8528). Enabling optional head fusion changed the output sequence in our checks. We left head fusion disabled. The single before/after comparison for the correction went from 139.82 to 141.76 tokens/s, too little evidence to attribute a speedup to the fix.

## Full ABBA · did the gain hold after a long prompt?

Each build ran in two fresh processes in **GOLDEN → Hybrid → Hybrid → GOLDEN** order. Each process ran the port’s full P1–P5 suite, including a 91,487-token P5 prompt, followed by a P3 primer and five timed P3 repeats. The first P3 reused no input tokens. Each timed repeat reused 7,089 of 7,094. All 20 repeats generated 256 tokens. Here we report the median of all ten warm repeats per build.

| P3 measurement | GOLDEN | Hybrid |
|---|---:|---:|
| First P3 in each process, tokens/s | 116.91, 127.99 | 127.54, 127.28 |
| Median of ten warm repeats, tokens/s | 137.490 | 137.885 |
| Warm range, tokens/s | 130.83–141.62 | 132.21–146.09 |
| Aggregate engine decode, tokens/s | 136.53 | 136.80 |
| Mean verification time per window | 27.93 ms | 27.94 ms |

![Short P3 screening results alongside all 20 warm repeats in four independent processes](charts/v428-p3.png)

The **149.32 tokens/s** client peak came from a separate short run. The engine timed the same response at **148.32 tokens/s** (256 tokens in 1.726 seconds). A second short process peaked at 146.62. In the full suite, Hybrid peaked at 146.09.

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

Hybrid took **1.54% less time** overall. It was slower in the first round and generated 395 fewer tokens across both rounds. These two runs cannot isolate a kernel speedup. On four extra code-generation checks, GOLDEN passed 4/4 and Hybrid passed 3/4.

### Separate editing and long-context tests

**Editing.** Hybrid passed eight checks covering renames, a defect fix, documentation, a refactor, TypeScript annotations, a unified diff and new code. Aggregate engine decode was **152.04 tokens/s**. Renaming a method and updating its callers reached **174.46 tokens/s** over 358 generated tokens. The new-code case reached 98.65 tokens/s. This test used temperature zero with thinking off.

**Memory.** A 16.25 GiB copy of the expert weights lived in pinned system RAM. The GPU cached a subset. With Elastic KV, both builds correctly returned a tool result at **259,632 fresh input tokens**. The reply was just 11 tokens. The input alone took about four minutes to process. A subsequent 8,950-token request returned 1,651 slots to the GPU expert cache on each build.

**Session continuity.** In a separate Hybrid run, GTX Code’s StateMachine opened a new OpenCode session after a checked milestone. Input fell from 122,640 to 5,932 tokens, and Strata returned 813 expert slots without reloading the model. The worker used Direct History to read the earlier session and recovered a random identifier from the saved tool output. The final artifact passed. GOLDEN wrote labels alongside the requested values and failed the first check, so it never reached the handoff. One attempt per build cannot establish a reliability difference.

## Who built what

| Layer | Authors and contributions |
|---|---|
| Inference engine | [Niko1221 and the Strata contributors](https://github.com/Niko1221/Strata) developed Strata, including Elastic KV and the underlying inference and speculative decoding machinery. |
| Pascal support | [7mz4-dev and contributors](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels/tree/ad1472d12a87b801c54521438c7820f8cf9ba1cc) brought Strata to Pascal SM61. [Myrinia’s Turbo contribution](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels/pull/16) supplied DP4A prefill and decode optimizations and profiling work. Both builds in this comparison inherit that work. |
| Model quantization | [Omko AI](https://huggingface.co/omko-ai/Qwen4-35B-A3B-llama_cpp-GGUF) provided the IQ4_XS GGUF used in these tests. |
| FuckWell Turbo V3 and GTX Code | [atlas-ocm](https://github.com/atlas-ocm) built and tested the Windows fork, implemented a Pascal-specific UP32 path, adapted selected upstream patches, and developed the GTX Code workflow and benchmark suite. |

## Data and measurement notes

- [V4.28 selected request measurements](data/v428.csv) include the two short screens, four full suites with warm repeats, all 244 replay requests, two long probes and the selected edit profile.
- Both builds used native Windows, Pascal SM61, Turbo DP4A, IQ4_XS and probabilistic top MTP Spec 8. P3 used a 98,304-entry draft vocabulary. The LOW replay used 32,768 entries and int8 Elastic KV starting at 16,384 cells, growing in steps of 8,192 up to 262,144.
- In the request CSV, filter by `phase`. For the warm P3 median use `suite` rows whose request starts with `warm` and take the median of `client_decode_tps` for each build. For aggregate engine throughput divide total generated tokens by total decode seconds. For the replay, strict checks enforce the expected output format. Functional checks also credit usable answers that differ in formatting. Blank fields mean the measurement or check was inapplicable or unavailable.
- This repository contains benchmark data and documentation. The local fork, GTX Code and StateKernel sources, model files, private prompts and session logs are excluded. The measurements support recalculation of the tables. Exact regeneration requires the original workloads and builds.

## Earlier study

[V4.20 — Elastic KV and StateMachine](V4.20.md) covers the earlier 104.98 tokens/s code measurement, 366-request KV comparison and session handoffs. The [original methodology](METHODS.md) and [launch templates](profiles/) belong to that study.
