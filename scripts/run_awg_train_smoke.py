"""Engineering smoke on real 64x64 crops from TRAIN ONLY of the frozen V3 split.

Not a held-out scientific benchmark: samples are already in the V3 repository,
may have common source families, and are cropped. Never use them for new test claims.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.prepare_v3_validation import GROUPS, SEED, prepare
from scripts.run_awg_pilot import run


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output-dir",default="results/experiments/awg_v0/train_crop_smoke")
    p.add_argument("--root",default="resources/textures/train/albedo")
    p.add_argument("--size",type=int,default=64)
    p.add_argument("--texconv",default="tools/texconv.exe")
    args=p.parse_args()
    size=args.size
    if size<8 or size%4 or size>1024:
        raise ValueError("Crop must be 8..1024 and multiple of 4")
    root=Path(args.root).resolve()
    out=Path(args.output_dir).resolve()
    manifest_dir=out.parent/"_awg_train_manifest"
    if manifest_dir.exists() and any(manifest_dir.iterdir()):
        raise FileExistsError(f"Refusing overwrite of manifest: {manifest_dir}")
    # Reuse the PREEXISTING V3 split only for train-mode software regression.
    prepare(root,manifest_dir,material="brick")
    with (manifest_dir/"manifest_v3.csv").open(newline="",encoding="utf-8") as file:
        all_rows=list(csv.DictReader(file))
    cases={}
    sources=[]
    for group in GROUPS:
        eligible=sorted((r for r in all_rows if r["material_group"]==group and r["split"]=="train"),
                        key=lambda r:r["image_id"])
        if not eligible:
            raise ValueError(f"No training images for material {group}")
        row=eligible[0]
        path=(manifest_dir/row["path"]).resolve()
        if not path.is_file() or not path.is_relative_to(root):
            raise ValueError(f"Missing/unsafe source PNG: {path}")
        with Image.open(path) as image:
            if image.size!=(1024,1024) or image.mode not in ("RGB","RGBA"):
                raise ValueError(f"Unexpected source mode/resolution: {path}")
            left=(image.width-size)//2
            top=(image.height-size)//2
            # Explicit RGB-only: discard alpha; no alpha compositing.
            rgb=np.asarray(image.convert("RGB").crop((left,top,left+size,top+size)),dtype=np.uint8)
        name=group+"_traincrop"
        cases[name]=rgb
        sources.append({"pattern":name,"image_id":row["image_id"],"split":"train",
                        "material":group,"png_path":str(path.relative_to(Path.cwd())),
                        "png_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                        "crop":[left,top,size,size],"rgb_only":True})
    details={"description":"Six central 64x64 crops, one per V3 TRAIN material; software smoke only",
             "seed":SEED,"selected_source_files":sources,
             "test_usage":"No validation/test textures were read or tuned"}
    run(out,args.texconv,size,seed=20261205,images=cases,provenance=details)


if __name__=="__main__":
    main()
