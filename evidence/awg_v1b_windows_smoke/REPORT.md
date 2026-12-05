# AWG-BC7 v1 — batch research measurements

Material: brick; split: train; images: 1; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 1 times after 0 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.9856 | 594.34 | 0.993829 | 1.639 |
| fast_plain | 45.0051 | 33.59 | 0.992474 | 2.054 |
| wavelet_routing_plain | 45.1631 | 40.63 | 0.992556 | 1.980 |
| wavelet_fast | 37.6779 | 53.34 | 0.951341 | 11.099 |
| routed_exact | 45.9862 | 1127.60 | 0.993829 | 1.639 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
