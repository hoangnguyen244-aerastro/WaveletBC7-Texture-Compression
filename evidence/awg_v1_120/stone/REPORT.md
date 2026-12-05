# AWG-BC7 v1 — batch research measurements

Material: stone; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 42.5047 | 553.39 | 0.990958 | 4.659 |
| fast_plain | 40.6574 | 37.64 | 0.984601 | 7.903 |
| wavelet_fast | 35.0104 | 69.67 | 0.932646 | 21.186 |
| routed_exact | 42.5138 | 1048.12 | 0.990970 | 4.644 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
