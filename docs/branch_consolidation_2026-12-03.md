# Branch consolidation audit — 2026-12-03

This document records the non-destructive consolidation of the experimental research history.

## Main branch
- Previous `main`: `5b8f28b8581ef89e2273b9f06d9248120ba151cf`
- Preserved as `archive/main-before-v3-consolidation-2026-12-03`.
- Current `main`: `565ec67ec80e1a34c68f65a6deb48647ca1d1365`, **fast-forward** from previous main (no force push).
- Fresh GitHub Actions `Research unit tests` for current main: [successful run 47048946710](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/47048946710).
- Existing successful V3 validation: [44264613921](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44264613921); held-out test: [44277231913](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Texture-Compression/actions/runs/44277231913).

## Branch ancestry compared against V3
The commits from these branches are already ancestors of current `main`:
1. `feature/research-framework-v1`
2. `experiment/v1-parameter-sweep`
3. `analysis/bc7-error-diagnostics-v1`
4. `data/dataset-integration-validation`
5. `experiment/automated-pilot-evidence-2026`
6. `experiment/dataset120-v2-exploratory`
7. `experiment/v3-independent-split-validation` (current main head)

**Not automatically merged:** `refactor/wavelet-bc7-v03` has 16 commits on a different branch of history. Its files include an alternative prototype pipeline and tests. Blind merging could overwrite or conflict with the more recently tested V3 runner and experiments. Preserve as a historical branch for compatibility evaluation and selective migration of useful changes. This is intentionally *not* an assertion that all branches have been fully merged.

No old branches or experiments were deleted. Dataset original files were not moved or modified in this consolidation.

## Next technical gate for the divergent refactor
1. Compare implementation/API semantics against current `src/wavelet.py`, `src/wavelet_bc7/research.py`, and `tests/`.
2. Port only necessary missing functionality to a new feature branch.
3. Run all unit tests and at least a minimal BC7 smoke test.
4. Merge by regular reviewed PR; retain untouched V3 raw evidence and split contract.

Thesis documentation is separate: [WaveletBC7-Thesis-Research](https://github.com/hoangnguyen244-aerastro/WaveletBC7-Thesis-Research).
