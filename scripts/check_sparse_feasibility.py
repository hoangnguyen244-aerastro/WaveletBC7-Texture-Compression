"""AWG sparse v3: fast diagnostic of tile repetition and Wavelet residual sparsity.

This is NOT a codec. Fractions below are NOT compressed file sizes or bpp.
Use original V3 train manifest to exclude previously inspected validation/test.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
from scripts.run_awg_v1 import manifest


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def measure_tile_stats(image: np.ndarray, tile_size: int) -> dict:
    height, width, channels = image.shape
    if channels != 3 or height % tile_size or width % tile_size:
        raise ValueError(f"Image must be RGB and a multiple of tile size: {image.shape}")

    seen = set()
    duplicates = 0
    total = 0
    sum_abs_residual = 0.0
    n_residual_values = 0
    fractions_num = {2: 0, 8: 0, 16: 0}
    fractions_den = 0
    for y in range(0, height, tile_size):
        for x in range(0, width, tile_size):
            tile = image[y:y + tile_size, x:x + tile_size]
            digest = hashlib.sha256(tile.tobytes()).digest()
            duplicates += int(digest in seen)
            seen.add(digest)
            total += 1
            if x == 0:
                continue  # No left-neighbor predictor for the first tile in each row.
            left = image[y:y + tile_size, x - tile_size:x]
            residual = tile.astype(np.int32) - left.astype(np.int32)
            sum_abs_residual += float(np.abs(residual).sum())
            n_residual_values += residual.size

            a = residual[0::2, 0::2]
            b = residual[0::2, 1::2]
            c = residual[1::2, 0::2]
            d = residual[1::2, 1::2]
            # Three first-level orthonormal Haar detail subbands.
            horizontal = (a + b - c - d) / 2.0
            vertical = (a - b + c - d) / 2.0
            diagonal = (a - b - c + d) / 2.0
            for band in (horizontal, vertical, diagonal):
                abs_coeff = np.abs(band)
                fractions_den += abs_coeff.size
                for threshold in fractions_num:
                    fractions_num[threshold] += int(np.count_nonzero(abs_coeff <= threshold))

    return {
        "tiles_total": total,
        "exact_duplicates_within_same_image": duplicates,
        "exact_duplicate_fraction": duplicates / total,
        "left_predictor_mean_abs_residual": (
            sum_abs_residual / n_residual_values if n_residual_values else 0
        ),
        **{
            f"left_residual_haar_detail_fraction_abs_le_{threshold}": (
                fractions_num[threshold] / fractions_den if fractions_den else 0
            )
            for threshold in fractions_num
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default="resources/textures/train/albedo")
    parser.add_argument("--tile-size", type=int, default=32)
    parser.add_argument("--limit", type=int, default=0,
                        help="0 means all 72 TRAIN images, otherwise take first N")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.tile_size not in (16, 32, 64):
        raise ValueError("Supported tile sizes: 16, 32, 64")
    root = Path(args.root).resolve()
    entries = [item for item in manifest(root) if item["split"] == "train"]
    if len(entries) != 72:
        raise ValueError(f"Expected 72 train images, got {len(entries)}")
    if args.limit:
        if args.limit < 1:
            raise ValueError("--limit must be positive or omitted")
        entries = entries[:args.limit]
    dest = Path(args.output)
    if dest.exists():
        raise FileExistsError(f"Refusing overwrite: {dest}")
    rows = []
    for item in entries:
        source = root / item["path"]
        with Image.open(source) as src:
            if src.size != (1024, 1024) or src.mode not in ("RGB", "RGBA"):
                raise ValueError(f"Unexpected image: {source}, {src.mode}, {src.size}")
            # Identical RGB-only policy to the existing bc7 benchmark.
            rgb = np.asarray(src.convert("RGB"), dtype=np.uint8).copy()
        row = {
            "image_id": item["image_id"],
            "material": item["material"],
            "split": item["split"],
            "source_sha256": sha256(source),
            "tile_size": args.tile_size,
            **measure_tile_stats(rgb, args.tile_size),
        }
        rows.append(row)
        print(item["image_id"], "duplicate_tiles", row["exact_duplicates_within_same_image"],
              "detail_near_zero_fraction",
              f"{row['left_residual_haar_detail_fraction_abs_le_8']:.4f}",
              flush=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", newline="", encoding="utf-8") as file:
        w = csv.DictWriter(file, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Saved diagnostics for {len(rows)} TRAIN PNGs to {dest}")
    print("NOTICE: These are preliminary statistics, not entropy-coded bytes, compression ratio, or PSNR.")


if __name__ == "__main__":
    main()
