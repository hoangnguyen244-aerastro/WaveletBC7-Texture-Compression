"""AWG-BC7 v0: multi-scale Haar features and exact block-error selection.

Research prototype only. This module never claims compression-speed gains: it
encodes complete candidate images, then assembles independent 128-bit BC7 blocks.
A block-local encoder is required before candidate pruning can save encode time.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np

from src.wavelet_bc7.dds import inspect_bc7_dds

CANDIDATES = ("baseline", "soft_2", "soft_8", "adaptive_8")
HEADER_BYTES = 148
BLOCK_BYTES = 16


def _blocks(rgb: np.ndarray) -> np.ndarray:
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype != np.uint8:
        raise ValueError("AWG v0 expects HxWx3 uint8 RGB")
    height, width = rgb.shape[:2]
    if height < 4 or width < 4 or height % 4 or width % 4:
        raise ValueError("AWG v0 requires dimensions divisible by 4 and >=4")
    return rgb.astype(np.float32).reshape(
        height // 4, 4, width // 4, 4, 3
    ).transpose(0, 2, 1, 3, 4)


def _haar2(patches: np.ndarray):
    """Orthonormal, separable 2x2 Haar on the final spatial axes (-3,-2)."""
    a = patches[..., 0::2, 0::2, :]
    b = patches[..., 0::2, 1::2, :]
    c = patches[..., 1::2, 0::2, :]
    d = patches[..., 1::2, 1::2, :]
    return ((a + b + c + d) / 2,
            (a + b - c - d) / 2,
            (a - b + c - d) / 2,
            (a - b - c + d) / 2)


def _inverse_haar2(ll, lh, hl, hh):
    out = np.empty((*ll.shape[:2], ll.shape[2]*2, ll.shape[3]*2, 3), dtype=np.float32)
    out[..., 0::2, 0::2, :] = (ll + lh + hl + hh) / 2
    out[..., 0::2, 1::2, :] = (ll + lh - hl - hh) / 2
    out[..., 1::2, 0::2, :] = (ll - lh + hl - hh) / 2
    out[..., 1::2, 1::2, :] = (ll - lh - hl + hh) / 2
    return out


def haar_block_features(rgb: np.ndarray) -> dict[str, np.ndarray]:
    """Two-scale per-4x4 Haar energy; no learned parameters or data leakage."""
    patches = _blocks(rgb)
    ll, lh, hl, hh = _haar2(patches)
    coarse, h2, v2, d2 = _haar2(ll)
    axes = (2, 3, 4)
    fine = sum(np.sum(q.astype(np.float64)**2, axis=axes) for q in (lh, hl, hh))
    mid = sum(np.sum(q.astype(np.float64)**2, axis=axes) for q in (h2, v2, d2))
    dc = np.sum(coarse.astype(np.float64)**2, axis=axes)
    ratio = (fine + mid) / (fine + mid + dc + 1e-12)
    horizontal = np.sum(hl.astype(np.float64)**2, axis=axes)
    vertical = np.sum(lh.astype(np.float64)**2, axis=axes)
    anisotropy = (horizontal - vertical) / (fine + 1e-12)
    return {"fine_energy": fine, "coarse_detail_energy": mid,
            "detail_fraction": ratio, "orientation_balance": anisotropy}


def _shrink(coeff: np.ndarray, threshold: np.ndarray | float) -> np.ndarray:
    return np.sign(coeff) * np.maximum(np.abs(coeff) - threshold, 0)


def make_candidate(rgb: np.ndarray, name: str,
                   features: dict[str, np.ndarray] | None = None) -> np.ndarray:
    """One-level Haar soft-threshold on 2x2 cells; adaptive strength from two scales."""
    if name not in CANDIDATES:
        raise ValueError(f"Unknown candidate: {name}")
    patches = _blocks(rgb)
    if name == "baseline":
        return rgb.copy()
    if features is None:
        features = haar_block_features(rgb)
    ratio = features["detail_fraction"]
    if ratio.shape != patches.shape[:2]:
        raise ValueError("Feature grid does not match image block grid")
    if name == "adaptive_8":
        # Hypothesis: keep more detail in high-frequency blocks. NOT BayesShrink.
        t = 8.0 * (1.0 - 0.85 * ratio)
    else:
        t = float(name.split("_")[1])
    if not np.isscalar(t):
        t = t[..., None, None, None]
    ll, lh, hl, hh = _haar2(patches)
    rec = _inverse_haar2(ll, _shrink(lh, t), _shrink(hl, t), _shrink(hh, t))
    image = rec.transpose(0, 2, 1, 3, 4).reshape(rgb.shape)
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


def block_sse(original: np.ndarray, decoded: np.ndarray) -> np.ndarray:
    """Additive squared RGB error for each independently decoded BC7 block."""
    _blocks(original)
    if decoded.shape != original.shape or decoded.dtype != np.uint8:
        raise ValueError("decoded pixels must match original uint8 RGB")
    h, w, _ = original.shape
    delta = original.astype(np.float64) - decoded.astype(np.float64)
    return (delta * delta).reshape(h // 4, 4, w // 4, 4, 3).sum(axis=(1, 3, 4))


def choose_blocks(original: np.ndarray, decoded: list[np.ndarray],
                  features: dict[str, np.ndarray], mode: str = "exhaustive"):
    """Return chosen indices and per-candidate block SSE.

    Routed mode limits *error checks* to baseline plus one heuristic candidate;
    it does NOT make the existing whole-image encoder faster.
    """
    if mode not in {"exhaustive", "routed"}:
        raise ValueError("mode must be exhaustive or routed")
    if len(decoded) != len(CANDIDATES):
        raise ValueError("Decoded candidates must use canonical order")
    errors = np.stack([block_sse(original, img) for img in decoded])
    if features["detail_fraction"].shape != errors.shape[1:]:
        raise ValueError("Feature grid mismatch")
    if mode == "routed":
        ratio = features["detail_fraction"]
        # Fixed, predeclared heuristic; NEVER optimized on the pilot/test samples.
        proposal = np.where(ratio < 0.02, 2, np.where(ratio < 0.15, 1, 3))
        allowed = np.zeros_like(errors, dtype=bool)
        allowed[0] = True
        for i in range(1, len(CANDIDATES)):
            allowed[i] = (proposal == i)
        scores = np.where(allowed, errors, np.inf)
    else:
        scores = errors
    choices = np.argmin(scores, axis=0).astype(np.uint8)
    chosen_error = np.take_along_axis(errors, choices[None, ...], axis=0)[0]
    if not np.all(chosen_error <= errors[0] + 1e-9):
        raise AssertionError("Baseline safeguard violated")
    return choices, errors


def stitch_bc7(dds_paths: list[str | Path], choices: np.ndarray, output: str | Path):
    """Write standard BC7 DDS by replacing whole 16-byte blocks.

    Only supports equal-header, one-mip, DX10 BC7 2D textures divisible by 4.
    This is not a custom compression format.
    """
    if len(dds_paths) != len(CANDIDATES):
        raise ValueError("Expected canonical four DDS candidates")
    candidates = [Path(p) for p in dds_paths]
    info = [inspect_bc7_dds(p) for p in candidates]
    first = info[0]
    if first.width % 4 or first.height % 4:
        raise ValueError("Strict prototype requires multiples of 4")
    for other in info[1:]:
        if other != first:
            raise ValueError("BC7 DDS metadata mismatch")
    grid = (first.height // 4, first.width // 4)
    if choices.shape != grid or not np.issubdtype(choices.dtype, np.integer):
        raise ValueError("Invalid selection grid")
    if choices.min() < 0 or choices.max() >= len(candidates):
        raise ValueError("Selection index outside candidate set")
    buffers = [p.read_bytes() for p in candidates]
    if any(buf[:HEADER_BYTES] != buffers[0][:HEADER_BYTES] for buf in buffers[1:]):
        raise ValueError("Incompatible DDS headers")
    merged = bytearray(buffers[0])
    for i, index in enumerate(choices.flat):
        start = HEADER_BYTES + i * BLOCK_BYTES
        merged[start:start+BLOCK_BYTES] = buffers[int(index)][start:start+BLOCK_BYTES]
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(merged)
    inspect_bc7_dds(target)
    return target
