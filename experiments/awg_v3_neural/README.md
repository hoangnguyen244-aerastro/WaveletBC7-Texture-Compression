# AWG-BC7 v3 — Wavelet + lightweight neural texture coding (experimental)

> Branch: `experiment/awg-v3-neural-wavelet-bc7`  
> Official thesis title remains: **ИССЛЕДОВАНИЕ ВЛИЯНИЯ АДАПТИВНОЙ ВЕЙВЛЕТ-ПРЕДОБРАБОТКИ НА КАЧЕСТВО БЛОЧНОГО СЖАТИЯ ТЕКСТУР BC7**.

## Research question / Câu hỏi

Does a **small wavelet-conditioned learned residual codec** (plus an optional BC7 fallback) reduce actual serialized disk bitrate at comparable decoded RGB PSNR/SSIM, without disproportionate training/encoding/decode cost?

**Not NVIDIA RTXNTC:** this is a GTX-16-friendly research prototype, not a clone or replacement for NVIDIA's proprietary/SDK implementation. NVIDIA's NTC trains per material and combines correlated albedo, normal, roughness etc. Our existing collection has **albedo RGB only**, so NVIDIA multi-channel results do NOT transfer.

### Minimal decoder design to implement

1. Read 1024×1024 original RGB (discard alpha without compositing, identical to existing baseline).
2. Partition into 128×128 or 256×256 patches. Reversible Haar/5/3 lifting gives LL + high-frequency subbands.
3. Learn small CNN/MLP from low-resolution LL and quantized latent features to reconstruct detail; optionally store *quantized wavelet residual* after learned prediction.
4. Save **actual** bitstream: weights (if per-texture), quantized latent and residual, entropy payload, header and patch metadata.
5. For patches that are inefficient, optional **BC7 fallback** stored in the custom archive, with the entire decoder/transcoder path measured.
6. Reconstruct RGB from the archive and measure PSNR, SSIM, MAE, decoded size and total encode/decode time. Do NOT report GPU VRAM savings if the decoder transcodes back into standard BC7 (8 bpp).

**Required ablation to make Wavelet scientifically necessary:** same tiny model and training budget with (a) no Wavelet, (b) Haar/5/3 Wavelet inputs, (c) Wavelet but no learned predictor, (d) BC7 only. Keep the same encoder/decoder and final file accounting. Include model weights and all stored metadata in bpp. Comparing against BC7 Full at equal PSNR is mandatory; compare also Zstd-compressed BC7 if time permits.

### Hardware / GTX 16-series

GTX 1650/1660 Turing GPUs lack Tensor Cores; the current NVIDIA RTXNTC SDK's **compression minimum is stated as RTX 2000-series**, whereas some SDK decompression paths work on earlier Shader Model 6 GPUs. This branch is designed to run a tiny PyTorch model on CUDA **if the installed build still supports compute capability 7.5**, otherwise CPU. Test with `python scripts/check_neural_hardware.py`; a working CUDA device is NOT a guarantee that a large model trains quickly.

- For 4 GB VRAM: begin with patches 128×128, batch 1–2, modest feature count (e.g. 8–16), preferably no extra material channels.
- Training a neural representation per *each* of 72 full textures plus statistically rigorous benchmarks in 1 day is **not guaranteed**. First run 1–6 train images, a limited number of steps, and verify serialization+decode.
- A one-day goal is a **technical feasibility demo**, not confirmed novelty or world-leading GPU benchmarks.
- NTC reference: Vaidyanathan et al. (2023), DOI https://doi.org/10.1145/3592407 ; official SDK https://github.com/NVIDIA-RTX/RTXNTC .
- This branch must not silently copy NVIDIA NTC benchmarks into its results.

### Existing dataset and leakage policy

`resources/textures/train/albedo` stores **120** original PNGs (6 materials ×20). The established deterministic V3 manifest allocates **72 train /24 validation /24 test**; use `scripts.run_awg_v1.manifest` to select `split == "train"`, not the containing folder's name. All 120 were inspected in earlier AWG cycles; this is exploratory development, **not an untouched independent test**. Record source SHA256.

### First-day success checklist

- [ ] Hardware probe saved with CUDA device, memory, PyTorch and software versions.
- [ ] Six 1024×1024 train originals verified by PNG SHA256.
- [ ] Forward + decode of one trained 128×128 patch works; reconstruction after saving/reloading is identical.
- [ ] Compressed **bytes on disk** include network weights, latent, entropy stream and side data.
- [ ] Compare BC7 Full, BC7 Fast, learned no-Wavelet, learned Wavelet (matched training steps).
- [ ] Report wall-clock **including training** and online decoder time separately from inference-only.
- [ ] Optional 72 train evaluation only after initial sample works; fail closed if out of memory.
- [ ] Do not claim VRAM improvement or real-time GPU sampling until a genuine GPU decoder is tested.

### Starting commands

```powershell
git switch experiment/awg-v3-neural-wavelet-bc7
python scripts/check_neural_hardware.py --output results/experiments/awg_v3_neural/hardware.json
python -c "from scripts.run_awg_v1 import manifest; from collections import Counter; print(Counter(x['split'] for x in manifest('resources/textures/train/albedo')))"
```

**Status:** experiment branch and research protocol/hardware probe exist; a neural encoder **is not yet implemented/trained**. Do not invent benchmark numbers.
