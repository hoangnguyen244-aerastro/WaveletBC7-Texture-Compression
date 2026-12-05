# AWG-BC7 v1 — batch research measurements

Material: wood; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 46.3774 | 544.93 | 0.994240 | 1.764 |
| fast_plain | 45.2941 | 37.63 | 0.992687 | 2.403 |
| wavelet_routing_plain | 45.4578 | 58.01 | 0.992786 | 2.308 |
| wavelet_fast | 36.8847 | 73.67 | 0.936260 | 14.624 |
| routed_exact | 46.3789 | 997.27 | 0.994241 | 1.762 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
