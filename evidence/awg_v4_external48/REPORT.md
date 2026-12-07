# AWG v4 test benchmark

48 RGB textures, 9 methods, 432 real measurements.

| Method | Mean bpp | Mean PSNR (dB) | Mean SSIM | Encode (ms) | Decode (ms) |
|---|---:|---:|---:|---:|---:|
| BC7_Fast | 8.0011 | 44.8639 | 0.987897 | 65.85 | 10.79 |
| BC7_Full | 8.0011 | 46.3041 | 0.992028 | 520.63 | 10.52 |
| BC7_Full_Zstd | 7.0360 | 46.3041 | 0.992028 | 526.10 | 12.38 |
| Spatial_r1_q4 | 8.0392 | 46.3041 | 0.992028 | 621.19 | 54.08 |
| Spatial_r2_q4 | 8.0386 | 46.2989 | 0.992015 | 622.22 | 54.29 |
| Spatial_r4_q8 | 8.0239 | 46.2634 | 0.991960 | 615.56 | 53.99 |
| Wavelet_r1_q4 | 8.0392 | 46.3041 | 0.992028 | 720.08 | 54.00 |
| Wavelet_r2_q4 | 8.0392 | 46.3041 | 0.992028 | 719.75 | 54.02 |
| Wavelet_r4_q8 | 8.0256 | 46.2769 | 0.991996 | 713.94 | 54.09 |

CPU single-trial wall time, not historical native-only timings. AWG1 is a custom storage format. No GPU-memory claim. Test source-family independence remains subject to provenance audit.
