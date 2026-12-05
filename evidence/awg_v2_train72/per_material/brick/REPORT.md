# AWG-BC7 v1 — batch research measurements

Material: brick; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 43.2324 | 468.22 | 0.991040 | 3.716 |
| fast_plain | 41.3358 | 31.90 | 0.985010 | 6.849 |
| upgrade_random_25 | 41.7150 | 155.39 | 0.986520 | 6.071 |
| upgrade_variance_25 | 42.1178 | 156.68 | 0.986776 | 5.356 |
| upgrade_wavelet_10 | 41.7081 | 87.11 | 0.985659 | 6.123 |
| upgrade_wavelet_25 | 42.0985 | 157.47 | 0.986765 | 5.360 |
| upgrade_wavelet_50 | 42.6517 | 277.34 | 0.988608 | 4.444 |
| upgrade_error_10 | 42.2975 | 79.81 | 0.987816 | 5.086 |
| upgrade_error_25 | 42.7727 | 149.60 | 0.989314 | 4.328 |
| upgrade_error_50 | 43.0866 | 268.72 | 0.990397 | 3.900 |
| upgrade_fused_10 | 42.2584 | 87.29 | 0.987743 | 5.144 |
| upgrade_fused_25 | 42.7325 | 157.84 | 0.989271 | 4.378 |
| upgrade_fused_50 | 43.0597 | 279.26 | 0.990367 | 3.928 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
