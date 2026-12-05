# AWG-BC7 v1 — batch research measurements

Material: metal; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.2486 | 376.02 | 0.987061 | 2.721 |
| fast_plain | 43.3253 | 20.84 | 0.978773 | 4.907 |
| wavelet_fast | 37.5446 | 37.69 | 0.933026 | 12.913 |
| routed_exact | 45.2558 | 644.79 | 0.987086 | 2.708 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
