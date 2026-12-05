# AWG-BC7 v1 — batch research measurements

Material: fabric; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.6444 | 421.06 | 0.988574 | 3.032 |
| fast_plain | 44.7373 | 22.12 | 0.985351 | 4.514 |
| wavelet_fast | 38.6094 | 56.66 | 0.931344 | 12.350 |
| routed_exact | 45.6461 | 713.27 | 0.988576 | 3.029 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
