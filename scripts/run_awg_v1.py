"""AWG-BC7 v1 full-resolution benchmark, using the immutable 120-PNG collection.

Exactly the same source texture and bc7enc codec are used per method. 
Image families are taken from the preexisting deterministic V3 split, but 
AWG v1 tuning has NOT been performed on validation or held-out test.
The experiment is exploratory unless explicitly frozen before test.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity
from src.wavelet_bc7.dds import inspect_bc7_dds

MATERIALS = ("brick", "fabric", "metal", "organic", "stone", "wood")
SPLIT_SEED = "wavelet-bc7-v3-independent-2026-11-18"
UPSTREAM_COMMIT = "b9438627eef73a1157e84201b6fa6eb2ffd6d9f0"
MODES = ("baseline", "fast_plain", "wavelet_routing_plain", "wavelet_fast", "routed_exact")
FLAGS = 0x81007

def digest(p):
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def manifest(root):
    root = Path(root).resolve()
    data=[]
    for group in MATERIALS:
        files=list(root.glob(group.capitalize()+"_*.png"))
        expected={f"{group}_{i:02d}" for i in range(1,21)}
        if {p.stem.lower() for p in files} != expected:
            raise ValueError(f"{group}: expected 20 distinct original textures, got {len(files)}")
        files.sort(key=lambda p: hashlib.sha256((SPLIT_SEED+":"+p.stem.lower()).encode()).hexdigest())
        for i,p in enumerate(files):
            split="train" if i<12 else "validation" if i<16 else "test"
            data.append({"image_id":p.stem.lower(),"material":group,"split":split,
                         "path":str(p.relative_to(root))})
    assert len(data)==120
    return data

def make_dds(rawblocks, path, width, height):
    import struct
    expected=(width//4)*(height//4)*16
    if len(rawblocks)!=expected:
        raise ValueError("Invalid 128-bit block count")
    h=bytearray(148)
    h[:4]=b"DDS "
    struct.pack_into("<I",h,4,124)
    struct.pack_into("<I",h,8,FLAGS)
    struct.pack_into("<I",h,12,height)
    struct.pack_into("<I",h,16,width)
    struct.pack_into("<I",h,20,expected)
    struct.pack_into("<I",h,28,1)
    struct.pack_into("<I",h,76,32)
    struct.pack_into("<I",h,80,4)
    h[84:88]=b"DX10"
    struct.pack_into("<I",h,108,0x1000)
    struct.pack_into("<5I",h,128,99,3,0,1,0) # BC7_UNORM_SRGB
    Path(path).write_bytes(h+rawblocks)
    info=inspect_bc7_dds(path)
    if info.payload_bytes!=expected or info.file_bytes!=expected+148:
        raise AssertionError("Invalid written DDS BC7")
    return info

def read_image(path):
    with Image.open(path) as im:
        if im.size!=(1024,1024) or im.mode not in {"RGB","RGBA"}:
            raise ValueError(f"Bad texture: {path} {im.mode} {im.size}")
        return np.asarray(im.convert("RGB"),dtype=np.uint8).copy()

def run_one(exe, img, source, out, *, modes, warmup, repeats, save_samples):
    height,width,_=img.shape
    full=[]
    with tempfile.TemporaryDirectory(prefix="awg_v1_") as folder:
        folder=Path(folder)
        rgb=folder/"original.rgb"
        img.tofile(rgb)
        for mode in modes:
            bc7=folder/(mode+".blocks")
            decoded_path=folder/(mode+".decoded.rgb")
            st=folder/(mode+".json")
            argv=[str(exe),str(rgb),str(width),str(height),mode,
                  str(bc7),str(decoded_path),str(st),str(warmup),str(repeats)]
            z=subprocess.run(argv,capture_output=True,text=True,check=True)
            data=json.loads(st.read_text(encoding="utf-8"))
            decoded=np.fromfile(decoded_path,dtype=np.uint8).reshape(img.shape)
            error=img.astype(np.int32)-decoded.astype(np.int32)
            sse=int(np.sum(error.astype(np.int64)**2))
            if sse!=int(data["sse"]):
                raise AssertionError(f"Python vs native SSE mismatch: {source['image_id']} {mode}")
            mse=sse/(height*width*3)
            psnr=float("inf") if mse==0 else 10*math.log10(255*255/mse)
            ss=float(structural_similarity(img,decoded,channel_axis=2,data_range=255))
            mae=float(np.abs(error).mean())
            row={**source,"source_sha256":digest(source["source_path"]),
                 "mode":mode,"psnr_db":psnr,"ssim":ss,"mae":mae,
                 "mse":mse,"sse":sse,"dds_payload_bytes":bc7.stat().st_size,
                 "dds_file_bytes":bc7.stat().st_size+148,
                 "candidate_calls":data["candidate_calls"],
                 "selected_nonbaseline_blocks":data["selected_nonbaseline_blocks"],
                 "refined_blocks":int(data.get("refined_blocks",0)),
                 "first_pass_ms":float(data.get("fast_pass_ms",0)),
                 "ranking_ms":float(data.get("ranking_ms",0)),
                 "refine_ms":float(data.get("refine_ms",0)),
                 "encode_ms_median":data["median_encode_ms"],
                 "encode_ms_min":data["min_encode_ms"],
                 "encode_ms_max":data["max_encode_ms"],
                 "encode_ms_mean":data["mean_encode_ms"],
                 "warmup":warmup,"repeats":repeats}
            full.append(row)
            if save_samples:
                target=out/"samples"/source["image_id"]
                target.mkdir(parents=True,exist_ok=True)
                name=target/(mode+".dds")
                make_dds(bc7.read_bytes(),name,width,height)
                Image.fromarray(decoded,"RGB").save(target/(mode+".png"))
                if mode=="baseline":
                    Image.fromarray(img,"RGB").save(target/"original.png")
        b=full[0]
        if b["mode"]!="baseline":
            raise ValueError("First output must be baseline")
        for r in full[1:]:
            if r["mode"] in ("routed_exact","exhaustive_exact") and r["sse"]>b["sse"]:
                raise AssertionError("Baseline safeguard broken: "+source["image_id"])
    return full

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",default="resources/textures/train/albedo")
    p.add_argument("--material",required=True,choices=MATERIALS)
    p.add_argument("--split",choices=("train","validation","test","all"),default="train")
    p.add_argument("--exe",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--limit",type=int,default=0)
    p.add_argument("--warmup",type=int,default=0)
    p.add_argument("--repeats",type=int,default=1)
    p.add_argument("--exhaustive",action="store_true")
    p.add_argument("--modes",default=None,help="Explicit comma-separated mode list, baseline first; for v2 or other ablations")
    args=p.parse_args()
    root=Path(args.root).resolve()
    exe=Path(args.exe).resolve()
    out=Path(args.output).resolve()
    if not exe.is_file():
        raise FileNotFoundError(exe)
    if out.exists() and any(out.iterdir()):
        raise FileExistsError("Refusing to overwrite experiment "+str(out))
    data=manifest(root)
    entries=[r for r in data if r["material"]==args.material and
             (args.split=="all" or r["split"]==args.split)]
    if args.limit>0:
        entries=entries[:args.limit]
    if not entries:
        raise ValueError("No matching images")
    modes=tuple(args.modes.split(",")) if args.modes else (MODES+("exhaustive_exact",) if args.exhaustive else MODES)
    if len(modes)!=len(set(modes)) or not modes or modes[0]!="baseline":
        raise ValueError("Methods must be unique and start with baseline")
    out.mkdir(parents=True,exist_ok=True)
    version=subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True,check=True).stdout.strip()
    system={"platform":platform.platform(),"python":sys.version,"cpu":platform.processor(),
        "machine":platform.machine(),"git_commit":version,
        "encoder_binary_sha256":digest(exe),"upstream_bc7enc_commit":UPSTREAM_COMMIT,
        "numpy":np.__version__,"split_seed":SPLIT_SEED,
        "benchmark_scope":"CPU-only, pinned bc7enc block encoder, 1024x1024 textures",
        "alpha_policy":"original RGB only, discard alpha, no compositing",
        "time_scope":"native in-process candidate encoding+Wavelet+required block decode; excludes PNG I/O",
        "limitations":"one material batch per GitHub hosted runner; not independent PC hardware; split inherits V3 source families"}
    (out/"environment.json").write_text(json.dumps(system,ensure_ascii=False,indent=2),encoding="utf-8")
    (out/"protocol.json").write_text(json.dumps({"material":args.material,"split":args.split,
        "count":len(entries),"modes":modes,"repeats":args.repeats,"warmup":args.warmup,
        "seed":SPLIT_SEED,"selection_frozen":"heuristic thresholds 0.02/0.15 unchanged from v0 pilot",
        "upstream_sha":UPSTREAM_COMMIT,"test_policy":"do not tune algorithm with heldout measurements"},
        indent=2),encoding="utf-8")
    sources=[]
    rows=[]
    for i,entry in enumerate(entries):
        source=root/entry["path"]
        image=read_image(source)
        md={**entry,"source_path":str(source)}
        sources.append({**entry,"source_sha256":digest(source)})
        save=i==0
        result=run_one(exe,image,md,out,modes=modes,warmup=args.warmup,
                       repeats=args.repeats,save_samples=save)
        rows.extend(result)
        print(f"PASS {entry['image_id']} {entry['split']} "+
              " | ".join(f"{r['mode']}: {r['psnr_db']:.3f}dB {r['encode_ms_median']:.1f}ms"
              for r in result),flush=True)
    with (out/"raw_results.csv").open("w",newline="",encoding="utf-8") as file:
        fieldnames=[k for k in rows[0] if k!="source_path"]
        w=csv.DictWriter(file,fieldnames=fieldnames)
        w.writeheader()
        w.writerows([{k:v for k,v in r.items() if k!="source_path"} for r in rows])
    (out/"input_sha256.json").write_text(json.dumps(sources,indent=2),encoding="utf-8")
    v2=any(mode.startswith("upgrade_") for mode in modes)
    report=["# AWG-BC7 v2 — block-budget study" if v2 else "# AWG-BC7 v1 — batch research measurements","",
        f"Material: {args.material}; split: {args.split}; images: {len(entries)}; dimensions: 1024×1024.",
        f"Methods: {', '.join(modes)}; each method repeated {args.repeats} times after {args.warmup} warmups.",
        "**CPU-only / same bc7enc upstream; no GPU or VRAM improvement claim.**",
        "Timing excludes PNG reading and result DDS I/O, and includes Wavelet and necessary selection decode.",
        "All inputs come from existing V3 120-image collection; split assignment is deterministic.",
        "",
        "| Method | Mean PSNR, dB | Mean encoding median, ms | Mean SSIM | Mean MSE |",
        "|---|---:|---:|---:|---:|"]
    for mode in modes:
        rr=[r for r in rows if r["mode"]==mode]
        report.append(f"| {mode} | {np.mean([r['psnr_db'] for r in rr]):.4f} | "+
                      f"{np.mean([r['encode_ms_median'] for r in rr]):.2f} | "+
                      f"{np.mean([r['ssim'] for r in rr]):.6f} | "+
                      f"{np.mean([r['mse'] for r in rr]):.3f} |")
    if v2:
        report += ["", "**Training-only, no novel-patent or GPU/compression-ratio claim.** Every upgrade policy keeps original RGB and compares fast BC7 against a selectively re-encoded full-BC7 block by decoded RGB SSE.",
            "Do not ascribe any gain to Wavelet before comparing against error-only, random and variance selectors at the same exact block budget.",
            "All 120 original textures were already inspected in v1, so only TRAIN is suitable for the next design iteration; external textures are needed for confirmation.", ""]
    else:
        report += ["","**Not evidence of novelty or universal advantage.** Wavelet_fast uses a single BC7 call per block and may reduce quality; routed_exact uses two calls and cannot be called faster than baseline by construction.",
         "A full, quality-matched comparison requires multiple encoder quality profiles, independent datasets and a fixed PC.",""]
    (out/"REPORT.md").write_text("\n".join(report),encoding="utf-8")
    files=list(out.rglob("*"))
    manifest_hash={str(f.relative_to(out)).replace(os.sep,"/"):digest(f) for f in files if f.is_file()}
    (out/"sha256_manifest.json").write_text(json.dumps(manifest_hash,indent=2),encoding="utf-8")
    print("\n".join(report),flush=True)

if __name__=="__main__":
    main()
