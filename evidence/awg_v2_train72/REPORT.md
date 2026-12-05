# AWG-BC7 v2 — controlled 72-TRAIN 1024x1024 selection experiment

**Exploratory training-only; all previous v1 images were already inspected. NOT a new independent test.**
Methods share original RGB input, pinned MIT bc7enc modes 1/6 and identical quality evaluation.
All upgrade methods: first fast mode6 pass, rank 65536 blocks, refine exact top K via full bc7enc, keep a candidate only if its decoded RGB SSE is smaller.
No wavelet soft-threshold is used; block data are not changed before BC7 encoding.
Timing includes the cheap pass, feature scoring, ranking and extra BC7 calls; excludes PNG I/O and offline quality metrics.
Each original is processed once per mode with warmup and 2 timed repetitions (native median); hosted Ubuntu CPU.

| Method | N | Mean PSNR, dB | Mean encoding, ms | ΔPSNR vs full, dB | ΔPSNR vs fast, dB |
|---|---:|---:|---:|---:|---:|
| baseline | 72 | 45.1645 | 510.91 | +0.0000 | +0.0000 |
| fast_plain | 72 | 43.4956 | 35.34 | +0.0000 | +0.0000 |
| upgrade_random_25 | 72 | 43.8409 | 170.19 | -1.3235 | +0.3453 |
| upgrade_variance_25 | 72 | 44.2428 | 176.21 | -0.9217 | +0.7471 |
| upgrade_wavelet_10 | 72 | 43.9062 | 98.95 | -1.2583 | +0.4106 |
| upgrade_wavelet_25 | 72 | 44.2366 | 176.92 | -0.9279 | +0.7409 |
| upgrade_wavelet_50 | 72 | 44.6555 | 307.50 | -0.5090 | +1.1598 |
| upgrade_error_10 | 72 | 44.3514 | 90.75 | -0.8131 | +0.8557 |
| upgrade_error_25 | 72 | 44.7470 | 168.08 | -0.4174 | +1.2514 |
| upgrade_error_50 | 72 | 45.0225 | 297.54 | -0.1420 | +1.5269 |
| upgrade_fused_10 | 72 | 44.3157 | 98.71 | -0.8487 | +0.8201 |
| upgrade_fused_25 | 72 | 44.6994 | 176.59 | -0.4651 | +1.2037 |
| upgrade_fused_50 | 72 | 44.9937 | 306.85 | -0.1708 | +1.4980 |

## Pareto frontier on THIS TRAIN dataset only
baseline, fast_plain, upgrade_error_10, upgrade_error_25, upgrade_error_50

## Training-only illustrative quality constraints (not preset validation targets)
- Allow <=0.1 dB mean PSNR deficit from full bc7enc: baseline
- Allow <=0.5 dB mean PSNR deficit: upgrade_error_25
- Allow <=1.0 dB mean PSNR deficit: upgrade_error_10

These are decisions fitted to this development dataset. External held-out data or genuinely independent texture families are required before claiming optimum.
The top-ranking purely error-based and random/variance controls prevent misattributing a budgeted BC7 benefit to Wavelet features.
No reduction in BC7 8bpp/VRAM, GPU sampling acceleration, independent patent novelty, or comparison with state-of-the-art encoders is demonstrated.

Source commit: 90542abcf061bf8643c8f51f4ef1c3bb33a629bd
Pinned upstream bc7enc commit: b9438627eef73a1157e84201b6fa6eb2ffd6d9f0
