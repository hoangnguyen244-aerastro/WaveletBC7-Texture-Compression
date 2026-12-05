# AWG-BC7 v1 — batch research measurements

Material: metal; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.7304 | 548.59 | 0.987570 | 2.137 |
| fast_plain | 43.9142 | 37.91 | 0.980770 | 3.541 |
| upgrade_random_25 | 44.2952 | 182.15 | 0.982498 | 3.187 |
| upgrade_variance_25 | 44.9177 | 186.91 | 0.983630 | 2.705 |
| upgrade_wavelet_10 | 44.5016 | 105.51 | 0.982192 | 3.046 |
| upgrade_wavelet_25 | 44.9135 | 187.96 | 0.983637 | 2.712 |
| upgrade_wavelet_50 | 45.3416 | 326.60 | 0.985478 | 2.402 |
| upgrade_error_10 | 44.9888 | 95.88 | 0.983858 | 2.711 |
| upgrade_error_25 | 45.3858 | 178.87 | 0.985600 | 2.404 |
| upgrade_error_50 | 45.6340 | 317.40 | 0.986927 | 2.214 |
| upgrade_fused_10 | 44.9494 | 104.78 | 0.983764 | 2.742 |
| upgrade_fused_25 | 45.3505 | 187.66 | 0.985508 | 2.429 |
| upgrade_fused_50 | 45.6137 | 327.23 | 0.986867 | 2.228 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
