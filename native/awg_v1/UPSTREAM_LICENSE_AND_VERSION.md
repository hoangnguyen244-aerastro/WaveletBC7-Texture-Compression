# Upstream block-level BC7 codec

Source: https://github.com/richgel999/bc7enc_rdo

Pinned commit: b9438627eef73a1157e84201b6fa6eb2ffd6d9f0

Compiled files: bc7enc.cpp, bc7enc.h, bc7decomp.cpp, bc7decomp.h.

License option: **MIT** (Copyright 2020–2021 Richard Geldreich Jr.).

Full upstream license: https://github.com/richgel999/bc7enc_rdo/blob/b9438627eef73a1157e84201b6fa6eb2ffd6d9f0/LICENSE

Upstream encoding in bc7enc.cpp for opaque RGB uses modes 1 and 6.
This is not a full search over the eight BC7 modes. The experimental
AWG v1 baseline and proposed variants use exactly this pinned upstream
library, allowing same-encoder comparisons. The Wavelet-driven
candidate policy has not been established as scientifically or patentably novel.
