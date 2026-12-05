# AWG v1b 72-TRAIN 1024×1024 ablation

**Exploratory development experiment, NOT independent validation. No validation/test PNGs were read.**
This study runs after examining all 120 AWG v1 results, so it must NOT reuse the former V3 test split as fresh confirmation.

| Mode | n | Mean PSNR, dB | Mean encoding time, ms | ΔPSNR vs baseline, dB |
|---|---:|---:|---:|---:|
| baseline | 72 | 45.1645 | 462.87 | +0.0000 |
| fast_plain | 72 | 43.4956 | 30.95 | -1.6688 |
| wavelet_routing_plain | 72 | 43.5970 | 45.02 | -1.5675 |
| wavelet_fast | 72 | 37.2758 | 57.67 | -7.8886 |
| routed_exact | 72 | 45.1716 | 837.40 | +0.0071 |

**Preprocessing-only paired comparison:** wavelet_fast vs wavelet_routing_plain ΔPSNR = -6.3211 dB on 72 TRAIN images.
The two arms use exactly the same per-block fast/full BC7 routing rule; the distinction is soft-thresholding of source pixels.
Caution: conditional on the pinned original dataset, no new independent test; does not establish patent novelty or generalization.
BC7 payload remains 8 bpp. An improvement in encoding time is not automatically an improvement in visual quality.

Source commit: 56042ca2a649a0155dcc1792bfa5702608c5fe83
Upstream bc7enc SHA: b9438627eef73a1157e84201b6fa6eb2ffd6d9f0
