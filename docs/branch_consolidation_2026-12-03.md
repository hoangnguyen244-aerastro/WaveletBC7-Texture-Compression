# Branch consolidation and safe cleanup audit — 2026-12-03

## Final state

**Exactly one branch is intended: `main`.** Verified after one-time [cleanup workflow run 47050064558](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/47050064558), which completed successfully and confirmed the only remaining branch was `main`.

Former `main` base: `5b8f28b8581ef89e2273b9f06d9248120ba151cf`.
Frozen V3 source: `565ec67ec80e1a34c68f65a6deb48647ca1d1365`.
History-preserving merge of divergent legacy refactor: `202c2bf7f360438d689943727f97efe7a07b2ef4`.

**Important distinction:** the divergent `refactor/wavelet-bc7-v03` commit history was retained as an additional parent of a merge commit, but its alternative implementation was **not copied into the current V3 working tree**. This prevents overwriting the validated research runner, while keeping legacy code recoverable by historical SHA.

## Redundant branches removed

The cleanup workflow checked the **exact expected SHA** of every branch and verified that it was an ancestor of current `main` through the GitHub compare API before deletion:
- `analysis/bc7-error-diagnostics-v1`
- `archive/main-before-v3-consolidation-2026-12-03`
- `data/dataset-integration-validation`
- `experiment/automated-pilot-evidence-2026`
- `experiment/dataset120-v2-exploratory`
- `experiment/v1-parameter-sweep`
- `experiment/v3-independent-split-validation`
- `feature/research-framework-v1`
- `refactor/wavelet-bc7-v03`

Deletion removed **branch labels only**, not the ancestor commits. The one-time cleanup workflows were removed from the current tree after successful completion.

## Obsolete files removed from working tree

- `src/bc7.py`: duplicate old texconv wrapper; active version is `src/wavelet_bc7/codec.py`
- `src/process_texture.py`: old demonstration pipeline with differing alpha handling; use the V3 `scripts/run_research.py`
- `scripts/plot_benchmark.py`: old benchmark CSV schema; active research summaries use `scripts/generate_report.py`
- `test_gui.py`: old manual PySide6 smoke screen; real interface is in `desktop/main.py`
- `test/test_dds.py`: relocated to `tests/test_dds.py` with corrected Python import.

All changes are reversible via `git show` / `git restore --source=<historical sha>` because historical commits are still referenced from the main history.

## Evidence preserved

- Original 120 albedo textures and input structure **not modified or deleted**.
- Original experimental scripts, reference protocol and test evidence preserved.
- V3 validation: [44264613921](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44264613921).
- V3 held-out: [44277231913](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44277231913).
- [Research unit tests for cleanup workflow commit 47049841990](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/47049841990) completed successfully.
- [Branch deletion workflow 47050064558](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/47050064558) completed successfully.

## Important limits
This cleanup validates Git ancestry and test-suite continuity, **not** equivalence of the old refactor pipeline to V3, nor independent reaggregation of all original V3 metrics. Future refactoring should happen directly from `main` with normal reviewed changes.
