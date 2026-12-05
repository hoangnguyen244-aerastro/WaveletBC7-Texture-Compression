# AWG-BC7 v1 — batch research measurements

Material: fabric; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.6511 | 569.03 | 0.989361 | 2.685 |
| fast_plain | 44.7745 | 37.98 | 0.985918 | 3.745 |
| upgrade_random_25 | 44.9724 | 186.93 | 0.986796 | 3.480 |
| upgrade_variance_25 | 45.1202 | 193.88 | 0.986806 | 3.445 |
| upgrade_wavelet_10 | 44.9778 | 107.54 | 0.986337 | 3.608 |
| upgrade_wavelet_25 | 45.1178 | 193.52 | 0.986852 | 3.437 |
| upgrade_wavelet_50 | 45.3167 | 337.18 | 0.987707 | 3.176 |
| upgrade_error_10 | 45.2136 | 99.18 | 0.987112 | 3.400 |
| upgrade_error_25 | 45.3754 | 185.61 | 0.987855 | 3.166 |
| upgrade_error_50 | 45.5271 | 329.29 | 0.988638 | 2.916 |
| upgrade_fused_10 | 45.1935 | 107.95 | 0.987058 | 3.419 |
| upgrade_fused_25 | 45.3513 | 195.14 | 0.987789 | 3.190 |
| upgrade_fused_50 | 45.5062 | 338.56 | 0.988568 | 2.941 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
