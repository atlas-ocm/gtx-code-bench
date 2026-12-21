# Measurement notes

## Engine

Native Windows, GTX 1080 Ti 11 GB, driver 581.57, CUDA 12, 40 GB DDR4-2400. Strata revision 781d7d55abe30e99eb9394a8601f68536cf99f6c with Pascal port ad1472d12a87b801c54521438c7820f8cf9ba1cc and a local Windows build adjustment. Geometry q4_lite, Turbo DP4A, Omko IQ4_XS, int8 KV, MTP Spec 8 with probabilistic top acceptance, LOW reasoning, temperature 1, top-p 0.95, top-k 20, min-p 0. One stream. Prefill 4096. All arms used the same initial expert ranking, copied independently for each process.

The [profiles](profiles) document the final engine arguments after server expansion. Use the [port's build and packing instructions](https://github.com/7mz4-dev/sm_61-Strata-Special-Kernels). Substitute PACK for the packed expert directory, TRUNK for the split trunk GGUF, IQ4_XS for the merged GGUF used for token embeddings, MTP for the draft assets, VOCAB for the 32,768-entry draft vocabulary and PROFILE for a fresh writable copy of the initial expert ranking. Apply environment entries to that process only. Sampling belongs in the client request. The templates describe the tested build and require local assets.

## Direct API

The driver reported CUDA virtual memory support. A 2 MiB page was mapped, written, read, unmapped and remapped successfully. We kept the VRAM reserve at 384 MiB and RAM reserve at 4 GiB. One preliminary load at 20.5 GiB available RAM fell back to partial storage and was excluded before inference. The successful retry started at about 27 GiB available. Dedicated headroom briefly fell to about 130 MiB in C02.

A used fixed 131,072 cells. B and C allowed 262,144 cells, with an 8,192-cell step and HOLD zero. B could shrink below its initial 131,072. Prompt processing could temporarily borrow 876 slots independently of KV growth. Before long inputs B02 and C01 had an estimated 1,259 and 1,916 usable 2 MiB pages versus 726 and 1,342 required, accounting for draft KV, alignment and the 128-slot floor. See [the prompt loan discussion](https://github.com/Niko1221/Strata/issues/8750).

Each growing history extended a source bundle with random markers and reused previous turns. The first marker stayed at the beginning. The middle and end probes were specific to each extension. At roughly 130K and 259K, the client checked a streamed structured read call and supplied a synthetic build ID as the tool result. A stopped at the 130K tier and missed the read call. B and C passed both tiers. The final independent short input had all three values in both elastic arms, with extra labels in B.

## Session transitions

OpenCode 2.5.1 ran two checked tasks on an isolated fixture. The first recorded three values from a large attachment and generated a GUID via PowerShell. A compact checkpoint included the original task, file change projection and check result. The GUID was absent from the next initial request. The second session retrieved it using history and produced a JSON artifact. We checked that artifact against the earlier shell output and verified an unrelated file remained unchanged. The engine process stayed alive throughout each transition.

Five transitions passed. A sixth attempt (C01, long tier) stopped before checkpoint because the first artifact included labels. The same task and check were repeated in C02 after replay. The GUID in the successful retry lacked its requested shell prefix but matched the original value. Reading broad history later pushed one compact session back to 44,037 tokens.

## Replay and interpretation

We compared 61 archived request bodies in the same order, verified byte for byte across six runs. Round 1 followed qualification in B, C, A order. Round 2 started with fresh processes in A, C, B order. The 16K long-session retry occurred after C02 replay. Prefix reuse, adaptive cache state and answer lengths varied. MTP acceptance was about 74% in round 1 and 63% in round 2 across arms. The cause of that shift is unresolved.

Sum wall by run for replay rows and average the two sums per arm. Divide the difference between A and C by A. For decode, divide total out by total dec_ms / 1000. For prefill, use fresh and pf_ms. Engine counters include retries. HTTP time excludes between-request gaps. The headline pair uses C02 code rows after handoff. The two matching C02 replay inputs before the long task measured 102.88 tokens/s.

Strict scoring includes formatting and exact tool arguments. Functional scoring allows formatting differences and checks generated code separately. All replay streams completed. JSON Schema validation found no errors, but extra calls, wrong arguments and empty visible replies occurred. A and B each had one empty replay reply.

## CSV guide

- requests.csv uses anonymous run and test labels. Input, reuse, fresh, out and reason count tokens. Wall and TTFT use seconds. PF and decode are tokens/s. MTP and hit are percentages. Accept and drafts count proposals accepted and offered. Gens counts engine generations. Empty fields mean unavailable or inapplicable.
- Before and cells track physical KV cells. Prior and slots track GPU capacity before and after a request. Gave, moved and back count slots relinquished, hot experts relocated and slots restored. Setup_ms covers the trace interval from request preparation to dispatch, including work outside remapping.
- summary.csv groups 61 requests per row. Span includes gaps. Code_T01 and Short4K are subset decode rates. Hit is the mean request hit rate. Median TTFT uses a 256-fresh-token split for bulk versus warm. Tools and OK_base are strict successes and total tool cases. Norm_s estimates 240000/PF + 11000/Decode.
- handoffs.csv uses prior and tokens for the last old and first new input sizes. Oldslots and slots are the corresponding GPU capacities. Absent indicates no GUID in the new initial input. Original records preservation of the original task text.
