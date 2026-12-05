# AWG-BC7 v1 — batch research measurements

Material: brick; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 43.0405 | 468.39 | 0.990564 | 3.815 |
| fast_plain | 41.1408 | 26.89 | 0.984555 | 6.779 |
| wavelet_fast | 35.6124 | 48.61 | 0.930516 | 19.100 |
| routed_exact | 43.0483 | 882.68 | 0.990573 | 3.805 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
