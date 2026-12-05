# AWG-BC7 v1 — batch research measurements

Material: organic; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 47.7160 | 467.90 | 0.992020 | 2.726 |
| fast_plain | 45.3714 | 34.58 | 0.985905 | 5.001 |
| upgrade_random_25 | 45.8341 | 159.04 | 0.987408 | 4.436 |
| upgrade_variance_25 | 46.3720 | 176.74 | 0.988654 | 3.984 |
| upgrade_wavelet_10 | 45.9902 | 99.29 | 0.987216 | 4.469 |
| upgrade_wavelet_25 | 46.3831 | 176.27 | 0.988702 | 3.959 |
| upgrade_wavelet_50 | 46.9002 | 298.36 | 0.990464 | 3.323 |
| upgrade_error_10 | 46.3669 | 92.15 | 0.988526 | 3.984 |
| upgrade_error_25 | 47.0158 | 163.15 | 0.990263 | 3.402 |
| upgrade_error_50 | 47.4641 | 280.63 | 0.991494 | 2.946 |
| upgrade_fused_10 | 46.3288 | 97.68 | 0.988454 | 4.021 |
| upgrade_fused_25 | 46.9068 | 170.51 | 0.990175 | 3.437 |
| upgrade_fused_50 | 47.4086 | 288.54 | 0.991436 | 2.965 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
