# AWG-BC7 v1: full-resolution study on the existing 120-texture set

**Status:** Fixed algorithm checked across 120 input images, CPU-only, pinned MIT bc7enc modes 1/6. Descriptive measurements, not independently sourced textures and not user-PC/GPU benchmark.

Input dimensions: 1024×1024, 6×20 categories, preserved V3 split 72 development / 24 validation / 24 previously held-out.
All code paths output 128-bit/4×4 BC7 blocks. No 100× VRAM or disk reduction.
Timing from GitHub hosted Ubuntu CPU, within each material job, native block encode (Wavelet & exact candidate decode included); it excludes PNG file I/O and GPU sampling.
Warmup 1 and two measured native encoding repeats per image/mode; use the median of those two repetitions.

| Split | Mode | n | Mean PSNR, dB | Mean ΔPSNR, dB | Mean encoding time, ms | Median per-image speed ratio vs baseline |
|---|---|---:|---:|---:|---:|---:|
| train | baseline | 72 | 45.1645 | 0.0000 | 451.1 | 1.000× |
| train | fast_plain | 72 | 43.4956 | -1.6688 | 29.4 | 15.953× |
| train | wavelet_fast | 72 | 37.2758 | -7.8886 | 55.4 | 9.190× |
| train | routed_exact | 72 | 45.1716 | 0.0071 | 813.0 | 0.546× |
| validation | baseline | 24 | 43.5359 | 0.0000 | 451.7 | 1.000× |
| validation | fast_plain | 24 | 41.5722 | -1.9637 | 29.4 | 15.838× |
| validation | wavelet_fast | 24 | 35.9345 | -7.6015 | 67.0 | 9.098× |
| validation | routed_exact | 24 | 43.5447 | 0.0088 | 833.2 | 0.534× |
| test | baseline | 24 | 46.1825 | 0.0000 | 463.9 | 1.000× |
| test | fast_plain | 24 | 44.7008 | -1.4817 | 29.4 | 16.382× |
| test | wavelet_fast | 24 | 37.9910 | -8.1915 | 50.3 | 9.710× |
| test | routed_exact | 24 | 46.1871 | 0.0046 | 792.3 | 0.575× |
| all | baseline | 120 | 45.0424 | 0.0000 | 453.8 | 1.000× |
| all | fast_plain | 120 | 43.3520 | -1.6904 | 29.4 | 16.309× |
| all | wavelet_fast | 120 | 37.1506 | -7.8918 | 56.7 | 9.383× |
| all | routed_exact | 120 | 45.0493 | 0.0070 | 812.9 | 0.547× |

## Critical interpretation
- Compare wavelet_fast against fast_plain as a **combined-policy** contrast, NOT a clean Wavelet ablation: wavelet_fast changes both pixel preprocessing and the decision to use full versus fast BC7 settings for high-detail blocks. To isolate preprocessing, add a wavelet_routing_without_preprocess arm with exactly matching per-block encoder settings.
- routed_exact compares the baseline against one additional Wavelet-modified candidate, uses **two** full BC7 block encodes, and is not expected to beat baseline encoding time.
- Numeric improvements from exact selection follow from baseline inclusion; they do not prove a novel codec or perceptual superiority.
- Do not treat 120 samples as independent origins without evidence of source-family independence; bootstrap or p-values would need cluster-aware provenance.
- The held-out 24 images are now part of this evaluation; future algorithm tuning cannot call subsequent evaluations on them independent.
- External codec competition, GPU FPS, custom PC timing, compression-rate savings, patent clearance and 100× claims remain untested.

## Evidence
- raw_results_120.csv: 480 source/method observations
- paired_results.csv: 360 paired differences against the same source baseline
- summary.csv: 16 descriptive summary rows
- group folders: version metadata, input source SHA256, exact method settings and individual reports

## Reproducibility
Source commit: 7c575c86638d316d10877c8d22a10dd349dae1bb
Upstream bc7enc commit: b9438627eef73a1157e84201b6fa6eb2ffd6d9f0
