# AWG-BC7 v1 — batch research measurements

Material: stone; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 42.2795 | 549.74 | 0.990333 | 4.816 |
| fast_plain | 40.2838 | 37.98 | 0.982537 | 8.539 |
| upgrade_random_25 | 40.6953 | 183.41 | 0.984513 | 7.605 |
| upgrade_variance_25 | 41.0988 | 188.07 | 0.984516 | 6.970 |
| upgrade_wavelet_10 | 40.6667 | 106.18 | 0.983224 | 7.832 |
| upgrade_wavelet_25 | 41.1017 | 189.31 | 0.984529 | 6.978 |
| upgrade_wavelet_50 | 41.6511 | 330.66 | 0.986830 | 5.906 |
| upgrade_error_10 | 41.2350 | 97.38 | 0.985371 | 6.791 |
| upgrade_error_25 | 41.7252 | 180.67 | 0.987416 | 5.861 |
| upgrade_error_50 | 42.0974 | 321.23 | 0.989260 | 5.160 |
| upgrade_fused_10 | 41.1998 | 106.49 | 0.985291 | 6.856 |
| upgrade_fused_25 | 41.6870 | 189.96 | 0.987342 | 5.923 |
| upgrade_fused_50 | 42.0728 | 330.25 | 0.989206 | 5.196 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
