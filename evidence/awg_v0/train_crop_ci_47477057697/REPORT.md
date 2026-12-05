# AWG-BC7 v0 — training-only texture-crop engineering pilot

**Not a scientific validation or patent novelty result.** 6 training-set texture crops, size 64×64, one Windows runner and one timing sample.

## Exact decoded-image SSE (sum of squared RGB errors; lower is better)

| Pattern | BC7 baseline | Wavelet-routed | Exhaustive candidates |
|---|---:|---:|---:|
| brick_traincrop | 63073 | 62925 | 62920 |
| fabric_traincrop | 2407 | 2407 | 2407 |
| metal_traincrop | 24604 | 24564 | 24564 |
| organic_traincrop | 14249 | 14249 | 14242 |
| stone_traincrop | 203005 | 202425 | 202425 |
| wood_traincrop | 94287 | 94204 | 94047 |

All methods produce native BC7 DDS at identical payload size; no storage/VRAM gain claimed.
Encode times in raw CSV are **not comparable as optimized encoder speeds**: every AWG mode pays for all four full-image candidate encodes, plus feature extraction, decoding, selection and assembly. No speed improvement is demonstrated.
The lower-or-equal SSE property is a consequence of baseline inclusion and exact per-block minimization; it is not evidence of invention novelty or an algorithm being superior to other BC7 encoders.
Do not use these patterns to select parameters and then report them as an independent held-out dataset.
