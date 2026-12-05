"""Synthetic, Windows-only BC7 decode/encode pilot for AWG candidate routing.

Example: python -m scripts.run_awg_pilot --output-dir results/experiments/awg_v0/ci
Not a representative benchmark: synthetic only, n=4, single run, no speed claims.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import time
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

from src.awg_bc7.core import CANDIDATES, haar_block_features, make_candidate, choose_blocks, stitch_bc7, block_sse
from src.metrics import measure
from src.wavelet_bc7.codec import Texconv
from src.wavelet_bc7.research import environment


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def patterns(size: int, seed: int):
    y, x = np.indices((size, size))
    rng = np.random.default_rng(seed)
    gradient = np.stack((x * 255 / (size - 1), y * 255 / (size - 1),
                         (x + y) * 127.5 / (size - 1)), axis=-1)
    checker = ((x // 4 + y // 4) % 2 * 255).astype(np.uint8)
    stripes = ((x // 3) % 2 * 205 + 25).astype(np.uint8)
    return {
        "gradient": np.rint(gradient).clip(0, 255).astype(np.uint8),
        "checker": np.stack((checker, checker, 255 - checker), axis=-1),
        "stripes": np.stack((stripes, np.full_like(stripes, 128), 255 - stripes), axis=-1),
        "noise": rng.integers(0, 256, size=(size, size, 3), dtype=np.uint8),
    }


def assemble_expected(decoded, index):
    h, w, _ = decoded[0].shape
    arrs = [x.reshape(h//4, 4, w//4, 4, 3).transpose(0,2,1,3,4) for x in decoded]
    out = np.empty_like(arrs[0])
    for i, patch in enumerate(arrs):
        out[index == i] = patch[index == i]
    return out.transpose(0,2,1,3,4).reshape(h,w,3)


def run(output, texconv, size, seed, images=None, provenance=None):
    cases = patterns(size, seed) if images is None else images
    synthetic = images is None
    for key, pixels in cases.items():
        if pixels.dtype != np.uint8 or pixels.shape != (size, size, 3):
            raise ValueError(f"Invalid image case {key}: {pixels.shape} {pixels.dtype}")
    output = Path(output).resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Refusing overwrite: {output}")
    if size < 8 or size % 4:
        raise ValueError("Size must be multiple of 4 and >=8")
    exe = Path(texconv).resolve()
    if not exe.is_file():
        raise FileNotFoundError(exe)
    output.mkdir(parents=True, exist_ok=True)
    codec = Texconv(str(exe), backend="cpu")
    env = environment()
    env.update({"texconv_sha256": sha256(exe), "backend":"CPU -nogpu", "size":size,
                "seed":seed, "research_status":("synthetic-only feasibility pilot" if synthetic else "training-only texture crop engineering pilot"),
                "os":platform.platform()})
    (output / "environment.json").write_text(json.dumps(env, indent=2), encoding="utf-8")
    if provenance is not None:
        (output / "input_provenance.json").write_text(json.dumps(provenance, indent=2), encoding="utf-8")
    (output / "protocol.json").write_text(json.dumps({
        "candidate_order":CANDIDATES,"unit":"4x4 BC7 blocks",
        "preprocessor":"vectorized 1-level Haar shrink",
        "features":"2-level Haar 4x4 energy","routed_thresholds":[0.02,0.15],
        "primary_metric":"uint8 RGB SSE against ORIGINAL, block-additive",
        "limitations":["single time run","whole-image encoder for every candidate",
                       "no GPU benchmark","no independent test","not patent-verified"]},indent=2),
        encoding="utf-8")
    rows = []
    for name, rgb in cases.items():
        folder=output/name
        folder.mkdir()
        original=folder/"original.png"
        Image.fromarray(rgb, "RGB").save(original)
        feats=haar_block_features(rgb)
        decoded=[];dds_files=[];encode_times=[];preprocess_times=[];decode_times=[]
        for candidate in CANDIDATES:
            start=time.perf_counter()
            pre=make_candidate(rgb,candidate,feats)
            preprocess_ms=(time.perf_counter()-start)*1000
            png=folder/(candidate+".png")
            Image.fromarray(pre,"RGB").save(png)
            dds=folder/(candidate+".dds")
            start=time.perf_counter();codec.encode(png,dds)
            encode_ms=(time.perf_counter()-start)*1000
            dec=folder/(candidate+"_decoded.png")
            start=time.perf_counter();codec.decode(dds,dec)
            decode_ms=(time.perf_counter()-start)*1000
            with Image.open(dec) as im: pix=np.asarray(im.convert("RGB"),dtype=np.uint8)
            decoded.append(pix);dds_files.append(dds)
            encode_times.append(encode_ms);preprocess_times.append(preprocess_ms);decode_times.append(decode_ms)
            rows.append({"pattern":name,"method":candidate,"sse":float(block_sse(rgb,pix).sum()),
                         **measure(rgb,pix),"encode_ms":encode_ms,"preprocess_ms":preprocess_ms,
                         "decode_ms":decode_ms,"selection_ms":0.0,"assembly_ms":0.0,
                         "candidate_encode_total_ms":encode_ms,"dds_bytes":dds.stat().st_size,
                         "chosen_blocks":0,"is_synthetic":synthetic})
        baseline_sse=block_sse(rgb,decoded[0]).sum()
        for mode in ("routed","exhaustive"):
            start=time.perf_counter()
            indices, errors=choose_blocks(rgb,decoded,feats,mode=mode)
            select_ms=(time.perf_counter()-start)*1000
            start=time.perf_counter()
            dds=stitch_bc7(dds_files,indices,folder/(mode+".dds"))
            assembly_ms=(time.perf_counter()-start)*1000
            dec=folder/(mode+"_decoded.png")
            start=time.perf_counter();codec.decode(dds,dec)
            actual_decode_ms=(time.perf_counter()-start)*1000
            with Image.open(dec) as im: pix=np.asarray(im.convert("RGB"),dtype=np.uint8)
            predicted=assemble_expected(decoded,indices)
            if not np.array_equal(predicted,pix):
                raise AssertionError(f"Independent BC7 block decode mismatch: {name}/{mode}")
            actual_sse=float(block_sse(rgb,pix).sum())
            if actual_sse>baseline_sse+0.001:
                raise AssertionError(f"MSE safeguard violated for {name}/{mode}")
            counts=Counter(CANDIDATES[int(i)] for i in indices.flat)
            (folder/(mode+"_choice_counts.json")).write_text(json.dumps(counts,indent=2),encoding="utf-8")
            rows.append({"pattern":name,"method":"awg_"+mode,"sse":actual_sse,**measure(rgb,pix),
                         "encode_ms":sum(encode_times),"preprocess_ms":sum(preprocess_times),
                         "decode_ms":sum(decode_times)+actual_decode_ms,"selection_ms":select_ms,
                         "assembly_ms":assembly_ms,"candidate_encode_total_ms":sum(encode_times),
                         "dds_bytes":dds.stat().st_size,"chosen_blocks":int(np.count_nonzero(indices)),
                         "is_synthetic":synthetic})
        print(f"PASS synthetic {name}: BC7 baseline SSE={baseline_sse:.0f} and exact/routed <= baseline")
    with (output/"raw_results.csv").open("w",newline="",encoding="utf-8") as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    by_pattern={name:{r["method"]:r for r in rows if r["pattern"]==name} for name in cases}
    lines=["# AWG-BC7 v0 — " + ("synthetic-only pilot" if synthetic else "training-only texture-crop engineering pilot"), "",
       "**Not a scientific validation or patent novelty result.** "+str(len(cases))+(" synthetic patterns" if synthetic else " training-set texture crops")+", size "+str(size)+"×"+str(size)+", one Windows runner and one timing sample.","",
       "## Exact decoded-image SSE (sum of squared RGB errors; lower is better)", "",
       "| Pattern | BC7 baseline | Wavelet-routed | Exhaustive candidates |", "|---|---:|---:|---:|"]
    for name, cases in by_pattern.items():
        lines.append(f"| {name} | {cases['baseline']['sse']:.0f} | {cases['awg_routed']['sse']:.0f} | {cases['awg_exhaustive']['sse']:.0f} |")
    lines += ["", "All methods produce native BC7 DDS at identical payload size; no storage/VRAM gain claimed.",
        "Encode times in raw CSV are **not comparable as optimized encoder speeds**: every AWG mode pays for all four full-image candidate encodes, plus feature extraction, decoding, selection and assembly. No speed improvement is demonstrated.",
        "The lower-or-equal SSE property is a consequence of baseline inclusion and exact per-block minimization; it is not evidence of invention novelty or an algorithm being superior to other BC7 encoders.",
        "Do not use these patterns to select parameters and then report them as an independent held-out dataset.",""]
    (output/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    paths=[p for p in output.rglob("*") if p.is_file()]
    manifest={str(p.relative_to(output)).replace("\\","/"):sha256(p) for p in paths}
    (output/"sha256_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("WROTE",output/"raw_results.csv")
    print("\n".join(lines))
    return output


def main():
    p=argparse.ArgumentParser(description="AWG v0 proof-of-feasibility with synthetic textures")
    p.add_argument("--output-dir",required=True)
    p.add_argument("--texconv",default="tools/texconv.exe")
    p.add_argument("--size",type=int,default=64)
    p.add_argument("--seed",type=int,default=20261205)
    a=p.parse_args()
    run(a.output_dir,a.texconv,a.size,a.seed)


if __name__=="__main__":main()
