# AWG-BC7 v0 — synthetic-only pilot

**Not a scientific validation or patent novelty result.** Four procedurally generated textures, size 64×64, one Windows runner and one timing sample.

## Exact decoded-image SSE (sum of squared RGB errors; lower is better)

| Pattern | BC7 baseline | Wavelet-routed | Exhaustive candidates |
|---|---:|---:|---:|
| gradient | 25027 | 25027 | 24947 |
| checker | 4096 | 4096 | 4096 |
| stripes | 4096 | 4096 | 4096 |
| noise | 16985503 | 16703243 | 16607389 |

All methods produce native BC7 DDS at identical payload size; no storage/VRAM gain claimed.
Encode times in raw CSV are **not comparable as optimized encoder speeds**: every AWG mode pays for all four full-image candidate encodes, plus feature extraction, decoding, selection and assembly. No speed improvement is demonstrated.
The lower-or-equal SSE property is a consequence of baseline inclusion and exact per-block minimization; it is not evidence of invention novelty or an algorithm being superior to other BC7 encoders.
Do not use these patterns to select parameters and then report them as an independent held-out dataset.
