# AWG-BC7 v1 — batch research measurements

Material: wood; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, upgrade_random_25, upgrade_variance_25, upgrade_wavelet_10, upgrade_wavelet_25, upgrade_wavelet_50, upgrade_error_10, upgrade_error_25, upgrade_error_50, upgrade_fused_10, upgrade_fused_25, upgrade_fused_50; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 46.3774 | 462.01 | 0.994240 | 1.764 |
| fast_plain | 45.2941 | 31.71 | 0.992687 | 2.403 |
| upgrade_random_25 | 45.5336 | 154.24 | 0.993076 | 2.244 |
| upgrade_variance_25 | 45.8300 | 154.98 | 0.993227 | 2.110 |
| upgrade_wavelet_10 | 45.5929 | 88.05 | 0.992933 | 2.255 |
| upgrade_wavelet_25 | 45.8049 | 156.97 | 0.993225 | 2.123 |
| upgrade_wavelet_50 | 46.0715 | 274.85 | 0.993661 | 1.953 |
| upgrade_error_10 | 46.0063 | 80.10 | 0.993681 | 1.996 |
| upgrade_error_25 | 46.2073 | 150.57 | 0.993987 | 1.872 |
| upgrade_error_50 | 46.3259 | 267.96 | 0.994163 | 1.797 |
| upgrade_fused_10 | 45.9645 | 88.08 | 0.993654 | 2.016 |
| upgrade_fused_25 | 46.1682 | 158.40 | 0.993957 | 1.892 |
| upgrade_fused_50 | 46.3011 | 277.27 | 0.994142 | 1.810 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
