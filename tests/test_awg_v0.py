"""Pure-Python AWG core tests; no BC7 decoder needed for logic tests."""
from __future__ import annotations

import struct
import numpy as np
import pytest
from src.awg_bc7.core import (
    CANDIDATES, haar_block_features, make_candidate, choose_blocks,
    stitch_bc7, block_sse,
)
from src.wavelet_bc7.dds import inspect_bc7_dds


def test_constant_and_blockwise_reconstruction():
    rng = np.random.default_rng(42)
    rgb = rng.integers(0, 256, (8, 12, 3), dtype=np.uint8)
    f = haar_block_features(rgb)
    assert f["detail_fraction"].shape == (2, 3)
    assert (f["detail_fraction"] >= 0).all()
    assert (f["detail_fraction"] <= 1).all()
    assert np.array_equal(make_candidate(rgb, "baseline"), rgb)
    assert all(make_candidate(rgb, name).shape == rgb.shape for name in CANDIDATES)
    flat = np.full((8, 8, 3), 88, dtype=np.uint8)
    assert np.array_equal(make_candidate(flat, "adaptive_8"), flat)
    assert np.allclose(haar_block_features(flat)["detail_fraction"], 0)


def test_reject_bad_inputs():
    with pytest.raises(ValueError):
        haar_block_features(np.zeros((8, 7, 3), dtype=np.uint8))
    with pytest.raises(ValueError):
        haar_block_features(np.zeros((8, 8, 4), dtype=np.uint8))
    with pytest.raises(ValueError):
        make_candidate(np.zeros((8, 8, 3), dtype=np.uint8), "unknown")


def test_exhaustive_improves_or_ties_baseline_sse():
    original = np.full((8, 8, 3), 100, dtype=np.uint8)
    d0 = np.full_like(original, 110)
    d1 = np.full_like(original, 102)
    d2 = np.full_like(original, 105)
    d3 = np.full_like(original, 108)
    f = haar_block_features(original)
    selected, errors = choose_blocks(original, [d0, d1, d2, d3], f)
    assert np.all(selected == 1)
    assert np.all(errors[1] < errors[0])
    assert block_sse(original, d1).sum() <= block_sse(original, d0).sum()


def test_routed_always_keeps_baseline_fallback():
    original = np.full((8, 8, 3), 100, dtype=np.uint8)
    decoded = [original.copy(), *(np.full_like(original, n) for n in (106, 107, 108))]
    f = haar_block_features(original)
    choice, errors = choose_blocks(original, decoded, f, mode="routed")
    assert np.all(choice == 0)
    assert np.all(errors[0] == 0)


def _fake_dds(width=8, height=8, fill=0):
    header = bytearray(148)
    header[:4] = b"DDS "
    struct.pack_into("<I", header, 4, 124)
    struct.pack_into("<I", header, 12, height)
    struct.pack_into("<I", header, 16, width)
    struct.pack_into("<I", header, 28, 1)
    struct.pack_into("<I", header, 76, 32)
    header[84:88] = b"DX10"
    struct.pack_into("<5I", header, 128, 99, 3, 0, 1, 0)
    return bytes(header) + bytes([fill]) * (width // 4 * height // 4 * 16)


def test_dds_stitch_preserves_block_order_and_format(tmp_path):
    paths = []
    for i in range(len(CANDIDATES)):
        path = tmp_path / f"candidate{i}.dds"
        path.write_bytes(_fake_dds(fill=i + 1))
        paths.append(path)
    out = stitch_bc7(paths, np.array([[0, 1], [3, 2]], dtype=np.uint8), tmp_path / "mixed.dds")
    payload = out.read_bytes()[148:]
    assert [payload[i * 16] for i in range(4)] == [1, 2, 4, 3]
    assert inspect_bc7_dds(out).payload_bytes == 64
    for i in range(4):
        assert len(set(payload[i*16:(i+1)*16])) == 1


def test_dds_stitch_checks_headers_and_shape(tmp_path):
    ps=[]
    for i in range(4):
        p=tmp_path/f"x{i}.dds";p.write_bytes(_fake_dds(fill=i));ps.append(p)
    with pytest.raises(ValueError):
        stitch_bc7(ps, np.zeros((1, 4), dtype=np.uint8), tmp_path/"bad.dds")
    ps[1].write_bytes(_fake_dds(width=4, height=8, fill=1))
    with pytest.raises(ValueError):
        stitch_bc7(ps, np.zeros((2, 2), dtype=np.uint8), tmp_path/"bad2.dds")
