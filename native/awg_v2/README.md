# AWG-BC7 v2: candidate selection by budgeted refinement
This research prototype **does not preprocess/change original texture pixels**.

Provenance: native blocks encoded using Richard Geldreich's bc7enc/decomp
from MIT-licensed https://github.com/richgel999/bc7enc_rdo, commit
b9438627eef73a1157e84201b6fa6eb2ffd6d9f0.

The v2 package is an original experimental budgeted routing wrapper
around a **pre-existing third-party BC7 block encoder**, not a new BC7
bitstream standard or proof of patent novelty.

Each 4x4 RGB block first receives cheap mode6 BC7. Candidate blocks are
selected via a deterministic exact K/top budget ranking (K=floor(N*pct/100))
using random hash, variance, Haar detail energy, decoded cheap error or
multiplicative fused error*(0.5+2*Haar-detail-fraction). Selected blocks
receive one additional BC7 encode (mode 1/6, full partitions); after
independent decode the candidate replaces the original code **only if**
SSE is strictly smaller. Consequently the output bitstream has exact
per-block error no worse than the cheap mode6 baseline, but NOT necessarily
no worse than the slow full BC7 encoder. The block format remains 8 bpp.

Quality must be compared on the same-source decoded RGB with paired PSNR/
SSIM/MSE, encoding CPU time (including ranking and decode), #candidate calls,
and equal-budget random/variance/error-only routing controls.

The existing 120-texture set was viewed in v1, so only its TRAIN split
is used for engineering/selection; a genuinely external texture dataset
is necessary for fresh scientific validation.
