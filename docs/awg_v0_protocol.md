# AWG-BC7 v0 — executable feasibility pilot (2026-12-05)

> This is a **non-confidential demonstration of known building blocks**, not a patented invention or a completed competitive encoder. The research thesis retains its registered Russian title; its current testable algorithmic direction is documented in the separate thesis repository.

## What was implemented

1. **Features:** an orthonormal two-level, separable 2×2 Haar transform applied within each 4×4 RGB block; first/second-level detail energies and a normalized detail fraction.
2. **Candidate inputs:** baseline (unchanged RGB), fixed soft-threshold values 2 and 8, adaptive threshold `t_b = 8(1 - 0.85 r_b)` with block-wise two-scale energy fraction `r_b`. Thresholding acts on the first-level detail coefficients. This is **not** BayesShrink and is **not** the prior V3 Sobel implementation.
3. **Encoding:** full image is encoded four times with the *same* Microsoft `texconv.exe` BC7_UNORM_SRGB profile.
4. **Exact selection:** decode candidate images; compute `SSE_b = Σ_(p in block b,c∈RGB)(I_p,c - decoded_p,c)^2`; for each 4×4 block choose its lowest-error candidate, keeping the baseline in the candidate set.
5. **BC7 assembly:** copy exactly 16 bytes from each chosen encoded block, preserving identical DX10 DDS headers and row-major BC7 layout. Decode the hybrid output with the original Microsoft decoder, and verify it is **pixel-identical** to the selected candidate blocks.
6. **Two selectors:** `exhaustive` (all four candidates per block) and `routed` (baseline + one candidate chosen by fixed two-scale energy thresholds 0.02 and 0.15). Routing here **does not save encode time**: the four full images were encoded before routing.

## Repeat the synthetic feasibility run

From a Windows checkout of the default `main` branch, with Python 3.11 and requirements installed:

```powershell
python -m pytest tests/test_awg_v0.py tests/test_dds.py -q
python -m scripts.run_awg_pilot --output-dir results/experiments/awg_v0/local_01 --size 64 --seed 20261205
```

Requirements: `tools/texconv.exe` executable, Windows with DirectXTex runtime. Output directory must be empty; results are under `results/` (ignored by Git). The synthetic input cases are `gradient`, `checker`, `stripes`, and `noise`, using a fixed seed; **they are not independent scientific validation**.

The GitHub Actions [AWG v0 pilot workflow](../.github/workflows/awg-v0-pilot.yml) runs Linux pure-Python tests followed by Windows BC7 encoding/decoding and uploads a 30-day artifact with `raw_results.csv`, decoded images, DDS, `REPORT.md`, `environment.json` and SHA256 manifest. Archived artifacts expire; copy verified numeric evidence to a durable, immutable location for thesis citations.

## The exact baseline safeguard

For each block and unchanged-original baseline candidate `a0`, exhaustive error selection implies

```text
SSE_b(chosen) <= SSE_b(baseline)
sum_b SSE_b(chosen) <= sum_b SSE_b(baseline).
```

This conclusion holds **only** for additive RGB SSE in the same decoded pixel domain, inclusion of the baseline and correct independent block assembly. It is not a new theoretical theorem, a claim of patent novelty, a speed guarantee, or a guarantee about SSIM/LPIPS in every case.

## Limitations and next design gate

- v0 encodes **four whole images** before any per-block choice; it is expected to be **slower** than one BC7 encode.
- No RTX/GPU sampling benchmark is implemented; texconv uses CPU (-nogpu).
- The pilot uses only four **synthetic** 64×64 textures. Do not select method parameters on these and claim a held-out result.
- 4×4 blocking can create seams; this pilot chooses by additive SSE, not an edge-aware or perceptual global metric.
- The approximate routing's thresholds 0.02 and 0.15 are engineering placeholders, not calibrated evidence.
- All native BC7 DDS retain 8 bpp. Neither VRAM saving nor 100× disk compression is demonstrated.
- Patent search is not complete. Public code publication is not confidential.
- Real speedup requires a **block-level encoder interface or integrated BC7 mode/partition search**, so routing can avoid expensive candidate encodes. Comparative benchmarks must include a strong quality-matched BC7 preset, not only the fastest/default preset.
- A subsequent V4 experiment will require licensed, independently sourced textures with family-level splits and repeated PC timing trials.

## Sources

- Microsoft BC7 specification: https://learn.microsoft.com/en-us/windows/win32/direct3d11/bc7-format
- Mallat, 1989: https://doi.org/10.1109/34.192463
- Donoho, 1995: https://doi.org/10.1109/18.382009
- Related texture compression methods: https://doi.org/10.1111/j.1467-8659.2012.03203.x
- Thesis methodology: https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research/blob/main/04_Experiments/V4_BENCHMARK_PROTOCOL_RU.md
