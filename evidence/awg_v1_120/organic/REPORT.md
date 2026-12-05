# AWG-BC7 v1 — batch research measurements

Material: organic; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 47.4010 | 445.68 | 0.991683 | 2.623 |
| fast_plain | 45.1744 | 37.51 | 0.985136 | 4.934 |
| wavelet_fast | 39.0178 | 68.44 | 0.945520 | 12.397 |
| routed_exact | 47.4152 | 767.27 | 0.991688 | 2.617 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
