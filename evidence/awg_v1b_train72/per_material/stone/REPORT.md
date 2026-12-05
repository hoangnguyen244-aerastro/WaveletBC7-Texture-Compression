# AWG-BC7 v1 — batch research measurements

Material: stone; split: train; images: 12; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_routing_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 42.2795 | 458.35 | 0.990333 | 4.816 |
| fast_plain | 40.2838 | 26.76 | 0.982537 | 8.539 |
| wavelet_routing_plain | 40.3893 | 41.10 | 0.982785 | 8.282 |
| wavelet_fast | 35.0577 | 51.05 | 0.934205 | 20.920 |
| routed_exact | 42.2898 | 865.76 | 0.990349 | 4.798 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
