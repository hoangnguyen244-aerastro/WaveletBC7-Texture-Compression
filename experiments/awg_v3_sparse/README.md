# AWG-BC7 v3 — Sparse Wavelet Predictive Coding + BC7 Escape

> Branch: `experiment/awg-v3-sparse-wavelet-atlas-bc7`  
> Thesis title unchanged: **ИССЛЕДОВАНИЕ ВЛИЯНИЯ АДАПТИВНОЙ ВЕЙВЛЕТ-ПРЕДОБРАБОТКИ НА КАЧЕСТВО БЛОЧНОГО СЖАТИЯ ТЕКСТУР BC7**.

## Hypothesis / Giả thuyết

Texture macrotiles 32×32 often contain repeated or predictable patterns. An atlas/predictor can remove redundancy; an **integer lifting Wavelet transform** may make remaining prediction residuals sparse enough that an entropy-coded stream is **smaller than conventional 8-bpp BC7**. Tile-level BC7 fallback handles unpredictable areas.

This is a **custom hybrid file format**, not a standard BC7 bitstream. It needs a custom decoder. If decoded output is later transcoded to BC7 for GPU upload, VRAM returns to 8 bpp; disk savings do not imply direct GPU VRAM savings.

### Planned codec (does not exist yet)

1. 1024×1024 RGB into 32×32 tiles; build exact-duplicate tile dictionary and nearby predictive references.
2. For each tile consider: `COPY`, `PREDICT + integer Wavelet residual`, `BC7`, optional `BC7 + enhancement residual`.
3. Encode residual via reversible 5/3 lifting/Haar integer wavelet, quantization and entropy coding. Count actual dictionary/header/mode/index/latent/entropy bytes.
4. Make a rate–distortion–encode-time decision with total bit cost including decoder-required side data. For scientific benchmarking, **no optimistic bitrate estimates** count as file sizes.
5. Reconstruct independently, score vs original RGB and benchmark wall time. Compare wavelet residual vs **spatial residual + same entropy coder**, DCT residual, PNG/Zstd, standard BC7 Full, and Zstd-compressed BC7.
6. A fallback of all tiles to BC7 produces approximately the BC7 payload size **plus** hybrid overhead, so there is no universal compression guarantee.

### Mathematics

```text
R_t = X_t - P_t
C_t = W_lifting(R_t)
X_hat_t = P_t + W_lifting_inverse(C_hat_t)

Choose m_t = argmin_m [D_t(m) + lambda_R * R_t(m) + lambda_T * T_t(m)]
```

This does not prove a new patentable algorithm; related dictionary, predictive/wavelet and hybrid texture compression have prior art. A true gain must survive ablation against prediction without Wavelet, BC7+Zstd, and alternatives.

### GTX 1650/1660 / CPU feasibility

This branch is **CPU-first** and uses NumPy/Pillow, with no requirement for NVIDIA RTX hardware or Tensor Cores. A working one-day technical demo is more likely than a full neural encoder. The first step is the fast redundancy/sparsity feasibility study below; **it is not a real compressed codec**.

### Dataset and independent-test constraints

Existing `resources/textures/train/albedo` contains 120 PNG files total, partitioned deterministically by existing `scripts.run_awg_v1.manifest` into 72 train /24 validation /24 test. Use **only 72 train** for method selection. The old validation/test set was used in v1, so it cannot be claimed as a new independent test.

### Starting commands

```powershell
git switch experiment/awg-v3-sparse-wavelet-atlas-bc7
python -m scripts.check_sparse_feasibility --limit 6 --output results/experiments/awg_v3_sparse/pilot_6.csv
python -m scripts.check_sparse_feasibility --output results/experiments/awg_v3_sparse/train72.csv
```

The script inventories exact repeated 32×32 RGB macrotiles and sparsity of **one-level Haar coefficients of the left-neighbor tile residual** at two analysis thresholds. The reported rates are **diagnostics only**, not achieved compression rates or a decoder bitstream. Outcomes must not be presented as better than BC7 until a complete encoder+decoder and its actual file sizes exist.

### First-day scientific gate

- [ ] Check whether exact tile copies exist in each material.
- [ ] Check residual sparsity and correlation after predictor, by material.
- [ ] If residual is dense: stop the naive "100×" assumption and improve the predictor.
- [ ] Implement a simple independent bitstream decoder with checksum and actual byte count.
- [ ] Compare at several quantization settings, same original RGB/PSNR and identical resolution.
- [ ] Calculate encode time, decode time and PSNR; confirm no source leakage.
- [ ] Never claim that a compressed file which expands to BC7 also reduces GPU VRAM.

**Status:** branch, protocol and preliminary diagnostic script; no finished hybrid codec or benchmark superiority claimed.
