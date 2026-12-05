## 🔬 AWG v2 — ĐÃ CÓ KẾT QUẢ 936 PHÉP ĐO VÀ BIỂU ĐỒ PARETO

- **[📊 Xem biểu đồ chất lượng–thời gian](evidence/awg_v2_train72/pareto_quality_time.png)**
- **[📈 Xem biểu đồ ngân sách mã hóa 10/25/50%](evidence/awg_v2_train72/gain_vs_upgrade_budget.png)**
- **[📋 Báo cáo kiểm toán 72 TRAIN × 13 phương pháp](evidence/awg_v2_train72/REPORT.md)** · **[CSV](evidence/awg_v2_train72/raw_72x13.csv)** · **[SHA256](evidence/awg_v2_train72/VALIDATION.json)**
- **[📄 Báo cáo học thuật tiếng Nga trong repository luận văn](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research/blob/main/04_Experiments/AWG_V2/RESULTS_TRAIN72_RU.md)**
- **[⚙️ Ba profile được chọn trên tập train](configs/awg_v2_pareto_profiles.json)**

**Quan sát:** error-guided refinement 25% đạt mean PSNR 44,747 dB / 168,08 ms, so với full BC7 45,164 dB / 510,91 ms. Các biến thể Wavelet-scored **không** nằm trên đường biên Pareto của tập train. Chưa có chứng minh về ưu thế của Wavelet, patent novelty, GPU hoặc 100× compression. Mọi phương án vẫn là standard BC7 8 bpp.

---

## 🔬 AWG v1b — ablation trên 72 ảnh TRAIN 1024×1024, không dùng test

**[ĐỌC BÁO CÁO ABLA­TION](evidence/awg_v1b_train72/REPORT.md)** · **[360 dòng CSV](evidence/awg_v1b_train72/raw_results_train72.csv)** · **[72 ảnh được kiểm toán SHA256](evidence/awg_v1b_train72/VALIDATION.json)**

| Trên 72 ảnh train | PSNR trung bình | Thời gian native encode TB |
|---|---:|---:|
| BC7 baseline | 45.1645 dB | 462.87 ms |
| Fast BC7 (không Wavelet) | 43.4956 dB | 30.95 ms |
| Wavelet routing nhưng **không sửa pixel** | 43.5970 dB | 45.02 ms |
| Wavelet routing **và soft-threshold** | 37.2758 dB | 57.67 ms |
| BC7 + kiểm tra chọn ứng viên chính xác | 45.1716 dB | 837.40 ms |

**Kết quả nguyên nhân trên train:** khi giữ **cùng chính sách chọn BC7 fast/full**, thao tác tiền xử lý Wavelet soft-threshold giảm PSNR **6,3211 dB** so với phương án không chỉnh pixel, đồng thời làm chậm encoding. Như vậy công thức Wavelet hiện tại không có bằng chứng cải thiện codec. Đây là dữ liệu phát triển, **không phải test độc lập**, và vẫn cần dataset bên ngoài để kiểm nghiệm thiết kế tiếp theo.

---

## 📊 AWG-BC7 — kết quả mới nhất trên 120 ảnh texture gốc 1024×1024

**[XEM BẢNG KẾT QUẢ ĐẦY ĐỦ](evidence/awg_v1_120/REPORT.md)** · **[480 dòng dữ liệu gốc](evidence/awg_v1_120/raw_results_120.csv)** · **[kiểm toán SHA256](evidence/awg_v1_120/VALIDATION.json)** · **[luận văn Nga — Chương 5](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research/blob/main/04_Experiments/AWG_V1/RESULTS_120_RU.md)**

| CPU research mode (bc7enc pinned) | Mean PSNR | Mean encode time | Description |
|---|---:|---:|---|
| Baseline BC7 | 45.0424 dB | 453.8 ms | Original RGB, standard search profile |
| Fast BC7 no wavelet | 43.3520 dB | 29.4 ms | Fast mode6-only |
| Wavelet fast (AWG v1) | 37.1506 dB | 56.7 ms | Worse than fast_plain in both quality and time |
| Routed exact (AWG v1) | 45.0493 dB | 812.9 ms | Includes baseline candidate, minuscule quality gain |

**Kết luận khoa học:** Wavelet fast v1 hiện tại **không vượt BC7**, và fast_plain là đối chứng quan trọng. Số liệu dựa trên 120 PNG 1024×1024 (6 nhóm ×20), 480 lần đánh giá method/image, 1 warmup + 2 native-encode repetitions trên máy ảo GitHub-hosted Ubuntu CPU. Đây **không** phải benchmark GPU, không có chứng cứ giảm VRAM, hay 100×, và chưa phải phát minh được chứng nhận tính mới.

**[AWG v1b — ablation tách Wavelet preprocessing khỏi fast/full mode routing](.github/workflows/awg-v1b-train-ablation.yml)**: chỉ đánh giá 72 ảnh TRAIN; không gọi kết quả sau hiệu chỉnh là independent test trên 24 ảnh đã xem. Toàn bộ 120 ảnh gốc được giữ nguyên.

---

## ✅ AWG-BC7 — latest verified engineering evidence (05 Dec 2026)

- **[📊 6 real-material TRAIN crops — verified BC7 results and PNGs](evidence/awg_v0/train_crop_ci_47477057697/REPORT.md)** · [original-source SHA256 audit](evidence/awg_v0/train_crop_ci_47477057697/EVIDENCE_AUDIT.json)
- **[🧪 4 synthetic patterns — verified BC7 results](evidence/awg_v0/ci_run_47476831589/REPORT.md)** · [original CSV](evidence/awg_v0/ci_run_47476831589/raw_results.csv)
- **[🧮 Source algorithm](src/awg_bc7/core.py)** · [Windows training-crop workflow](.github/workflows/awg-train-crop-smoke.yml) · [Thesis scientific discussion](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research/blob/main/04_Experiments/AWG_V0/TRAIN_CROP_2026-12-05_REPORT_RU.md)

Both passes verify standard BC7 DDS block assembly and **SSE no worse than the included baseline** for the selected blocks. They do **not** show encoder-speed or VRAM benefits, patent novelty, or independent statistical validation. The 6 original sources were all from the reserved TRAIN split; only center crops 64×64 were tested.

---

## NEW — AWG-BC7 v0 executable research prototype

**[📌 Protocol and reproducible Windows pilot](docs/awg_v0_protocol.md)** · **[🧪 Research code](src/awg_bc7/core.py)** · **[📊 GitHub Actions pilot](.github/workflows/awg-v0-pilot.yml)**

This is a non-confidential proof of feasibility, **not** a new patented encoder or a proven speed/size improvement. Candidate-by-candidate whole-image encoding is slower by construction; exact block selection only supplies a same-encoder MSE baseline safeguard. Older V3 workflows and the original 120 textures remain untouched.

---

# WaveletBC7 — Texture Compression Research (V3)

**Canonical development branch: `main` (the only remaining branch).**

Research question: **How does fixed or edge-adaptive Haar-wavelet preprocessing affect reconstructed RGB albedo texture quality after BC7 block compression?** Quality improvement is **not presumed**.

This repository contains the original code, texture inputs, test suite and GitHub Actions experiment definitions. Thesis drafts, sources and scientific writing are organized separately in [WaveletBC7-Thesis-Research](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research).

## V3 research status

- 120 RGB/RGBA albedo textures across **brick, fabric, metal, organic, stone, wood** (20 each), size 1024×1024.
- Original PNGs unchanged. Only **RGB** is analyzed; alpha is ignored, without blending.
- Reproducible, material-stratified split: **72 reserved train / 24 validation / 24 held-out test**. Train is **not** used to fit V3.
- Validation compares baseline BC7 with Fixed / Adaptive Haar preprocessing at strengths 0.5, 1, 2, 4. Parameters selected by mean paired ΔPSNR on validation only.
- Held-out test compares baseline with locked Fixed and Adaptive strengths.
- Metrics: PSNR, SSIM, MAE, edge-region MAE, preprocessing/encoding/decoding timings and DDS bytes.
- [Successful V3 validation run](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44264613921) and [successful held-out test run](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44277231913).
- Original frozen V3 implementation checkpoint: `565ec67ec80e1a34c68f65a6deb48647ca1d1365` (still available in **main history**).
- **Numerical findings require reaggregation and verification against actual raw CSV artifacts before being used in thesis claims.** Do not assume gain over baseline.

## Repository map

| Path | Purpose |
| --- | --- |
| `src/wavelet.py` | One-level Haar DWT; fixed and Sobel edge-adaptive soft threshold |
| `src/wavelet_bc7/` | Research runner, texconv codec, DDS inspection, paired analysis, RGB extraction |
| `src/metrics.py` | Image quality metrics |
| `scripts/run_research.py` | Run an experiment from a JSON config |
| `scripts/prepare_v3_validation.py` | Build deterministic stratified split and validation config |
| `scripts/select_v3_parameters.py` | Lock strengths from validation alone |
| `scripts/prepare_v3_test.py` | Build held-out test config |
| `scripts/generate_report.py` | Generate actual result summaries and charts |
| `desktop/main.py` | Existing experimental PySide6 research interface |
| `tests/` | Python tests, including migrated DDS parsing checks |
| `resources/textures/` | Original texture assets (do not change for audit) |
| `docs/` | Scientific protocols, reproducibility notes and prior exploratory work |
| `.github/workflows/` | CI and retained experiment definitions |

Historical exploratory work and V1/V2 workflows are preserved as supporting evidence but should **not** be presented as held-out V3 measurements. The original implementation history remains in main even after redundant branch names were removed. See [cleanup audit](docs/branch_consolidation_2026-12-03.md).

## Windows installation

Requirements: Windows, Python 3.11 x64, Git. From repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1
```

This creates a project-local `.venv`, installs Python dependencies and runs setup checks. See [Windows installation guide](docs/windows_setup.md). The project uses [Microsoft DirectXTex texconv](https://github.com/microsoft/DirectXTex); record its binary hash/version for reproducible scientific results.

## Run tests and launch research tools

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -q
.\.venv\Scripts\python.exe -m scripts.run_research --config configs/pilot.json
```

The `pilot.json` data set is a **software smoke test only**, not a scientific validation set. To see the experimental desktop GUI, use `start_studio.bat` after setup. Run fresh output directories to avoid accidentally overwriting evidence.

## Scientific safeguards

1. Compare decoded images to the **original RGB input**, not preprocessed image.
2. Keep codec binary/profile, color space, dimensions, and mip levels consistent between methods.
3. BC7 is fixed-rate at fixed size and mip count: **do not claim byte-size reduction** merely from preprocessing.
4. Never re-tune methods based on held-out test results and then report the same test as independently held out.
5. Preserve source, hash, and license/provenance notes before distributing dataset files.
6. Negative results and limitations are valid research outcomes.

No obsolete branches remain; the single `main` retains the research and legacy histories.
