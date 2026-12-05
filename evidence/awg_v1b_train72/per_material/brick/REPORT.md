# AWG-BC7 v1 — batch research measurements

Material: brick; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 43.2324 | 552.89 | 0.991040 | 3.716 |
| fast_plain | 41.3358 | 37.62 | 0.985010 | 6.849 |
| wavelet_routing_plain | 41.4679 | 52.39 | 0.985149 | 6.609 |
| wavelet_fast | 35.8349 | 68.70 | 0.936252 | 18.607 |
| routed_exact | 43.2394 | 1062.78 | 0.991048 | 3.707 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
