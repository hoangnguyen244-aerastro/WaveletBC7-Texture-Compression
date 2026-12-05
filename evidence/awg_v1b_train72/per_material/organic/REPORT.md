# AWG-BC7 v1 — batch research measurements

Material: organic; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 47.7160 | 362.91 | 0.992020 | 2.726 |
| fast_plain | 45.3714 | 30.92 | 0.985905 | 5.001 |
| wavelet_routing_plain | 45.4574 | 45.17 | 0.986339 | 4.734 |
| wavelet_fast | 39.8462 | 56.42 | 0.957256 | 11.075 |
| routed_exact | 47.7334 | 616.34 | 0.992025 | 2.719 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
