# AWG-BC7 v1 — batch research measurements

Material: fabric; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.6511 | 397.71 | 0.989361 | 2.685 |
| fast_plain | 44.7745 | 21.55 | 0.985918 | 3.745 |
| wavelet_routing_plain | 44.8460 | 36.79 | 0.986028 | 3.654 |
| wavelet_fast | 38.2888 | 47.71 | 0.931795 | 12.624 |
| routed_exact | 45.6534 | 686.74 | 0.989364 | 2.680 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
