# AWG-BC7 v1 — batch research measurements

Material: wood; split: all; images: 20; dimensions: 1024×1024.
Methods: baseline, fast_plain, wavelet_fast, routed_exact; each method repeated 2 times after 1 warmups.
**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**
Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.
All inputs come from existing V3 120-image collection; split assignment is deterministic.

| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |
|---|---:|---:|---:|---:|
| baseline | 46.4150 | 458.05 | 0.993918 | 1.748 |
| fast_plain | 45.0767 | 31.53 | 0.991812 | 2.502 |
| wavelet_fast | 37.1089 | 58.98 | 0.936744 | 13.959 |
| routed_exact | 46.4167 | 821.21 | 0.993918 | 1.747 |

**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.
A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.
