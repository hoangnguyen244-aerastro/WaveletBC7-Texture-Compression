# AWG-BC7 v1 — batch research measurements

Material: metal; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 45.7304 | 460.46 | 0.987570 | 2.137 |
| fast_plain | 43.9142 | 31.19 | 0.980770 | 3.541 |
| wavelet_routing_plain | 43.9634 | 36.65 | 0.980846 | 3.466 |
| wavelet_fast | 37.7428 | 48.47 | 0.932256 | 12.554 |
| routed_exact | 45.7347 | 795.53 | 0.987579 | 2.135 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
