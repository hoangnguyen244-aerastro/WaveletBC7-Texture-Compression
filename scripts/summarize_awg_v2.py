"""Audit and compare AWG-BC7 v2 exact-block-budget strategies on 72 TRAIN images.

Do not label v2 results an independent test: prior V1 evaluated all 120 images.
All ranking policies are evaluated with identical pinned BC7 encoder profiles.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import shutil
import statistics
from collections import defaultdict, Counter
from pathlib import Path

GROUPS=("brick","fabric","metal","organic","stone","wood")
BUDGETS=(10,25,50)
METHODS=("baseline","fast_plain","upgrade_random_25","upgrade_variance_25",
         "upgrade_wavelet_10","upgrade_wavelet_25","upgrade_wavelet_50",
         "upgrade_error_10","upgrade_error_25","upgrade_error_50",
         "upgrade_fused_10","upgrade_fused_25","upgrade_fused_50")
UPSTREAM="b9438627eef73a1157e84201b6fa6eb2ffd6d9f0"
WIDTH=HEIGHT=1024
BLOCKS=65536

def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def avg(items):
    items=list(items)
    return statistics.mean(items) if items else float("nan")

def validate(input_path, output_path, dataset):
    inp=Path(input_path).resolve()
    out=Path(output_path).resolve()
    root=Path(dataset).resolve()
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    records=[];heads=[];artifact_meta={}
    for group in GROUPS:
        folder=inp/("awg-v2-train-"+group)
        with (folder/"raw_results.csv").open(newline="",encoding="utf-8-sig") as file:
            rs=list(csv.DictReader(file))
        proto=json.loads((folder/"protocol.json").read_text(encoding="utf-8"))
        env=json.loads((folder/"environment.json").read_text(encoding="utf-8"))
        source_list=json.loads((folder/"input_sha256.json").read_text(encoding="utf-8"))
        if proto["material"]!=group or proto["split"]!="train" or proto["count"]!=12:
            raise AssertionError(f"Incorrect group/split {group}")
        if len(rs)!=12*len(METHODS) or set(proto["modes"])!=set(METHODS):
            raise AssertionError(f"Wrong method matrix: {group}, {len(rs)}")
        if proto["warmup"]<1 or proto["repeats"]<2:
            raise AssertionError("Insufficient repeated measurement")
        if env["upstream_bc7enc_commit"]!=UPSTREAM:
            raise AssertionError("Wrong pinned BC7 reference")
        ids={}
        for src in source_list:
            if src["split"]!="train" or src["material"]!=group:
                raise AssertionError("Test leakage in input provenance")
            path=(root/src["path"]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise AssertionError("Missing or escaping source")
            if digest(path)!=src["source_sha256"]:
                raise AssertionError(f"PNG original hash failed: {path}")
            if src["image_id"] in ids:
                raise AssertionError("Duplicate input")
            ids[src["image_id"]]=src
        if len(ids)!=12:
            raise AssertionError("Need twelve distinct originals per group")
        for r in rs:
            if r["image_id"] not in ids or r["source_sha256"]!=ids[r["image_id"]]["source_sha256"]:
                raise AssertionError("Source provenance mismatch")
            if r["split"]!="train" or r["material"]!=group or r["mode"] not in METHODS:
                raise AssertionError("Wrong input split/material/method")
            if int(r["dds_payload_bytes"])!=1048576 or int(r["dds_file_bytes"])!=1048724:
                raise AssertionError("BC7 8-bpp payload corrupted")
            if not 0<=float(r["ssim"])<=1.00001:
                raise AssertionError("Invalid SSIM")
            sse=int(r["sse"])
            mse=sse/(3*WIDTH*HEIGHT)
            if abs(mse-float(r["mse"]))>1e-8:
                raise AssertionError("MSE mismatch")
            if mse>0 and abs(10*math.log10(65025/mse)-float(r["psnr_db"]))>1e-5:
                raise AssertionError("PSNR mismatch")
            if float(r["encode_ms_median"])<=0:
                raise AssertionError("Nonpositive encoding time")
            if int(r["warmup"])<1 or int(r["repeats"])<2:
                raise AssertionError("Unexpected time protocol")
            calls=int(r["candidate_calls"])
            if r["mode"].startswith("upgrade_"):
                budget=int(r["mode"].rsplit("_",1)[1])
                expected=BLOCKS*budget//100
                if int(r["refined_blocks"])!=expected or calls!=BLOCKS+expected:
                    raise AssertionError("Budget not obeyed")
            elif calls!=BLOCKS:
                raise AssertionError("Wrong baseline calls")
            records.append(r)
        heads.append(env["git_commit"])
        artifact_meta[group]={"encoder_sha256":env["encoder_binary_sha256"],
                              "protocol":proto,"sources":len(ids)}
        dest=out/"per_material"/group
        dest.mkdir(parents=True)
        for f in ("environment.json","protocol.json","input_sha256.json","REPORT.md"):
            shutil.copyfile(folder/f,dest/f)
    if len(set(heads))!=1:
        raise AssertionError("Different source commits across matrix")
    images=defaultdict(dict)
    for r in records:
        if r["mode"] in images[r["image_id"]]:
            raise AssertionError("Duplicate image x method")
        images[r["image_id"]][r["mode"]]=r
    if len(images)!=72:
        raise AssertionError(f"Unexpected image count: {len(images)}")
    if Counter(next(iter(v.values()))["material"] for v in images.values())!={g:12 for g in GROUPS}:
        raise AssertionError("Material split imbalanced")
    diffs=[]
    for image_id,case in sorted(images.items()):
        if set(case)!=set(METHODS):
            raise AssertionError("Missing method on "+image_id)
        fast_sse=int(case["fast_plain"]["sse"])
        for method in METHODS[2:]:
            r=case[method]
            if int(r["sse"])>fast_sse:
                raise AssertionError(f"Fast-BC7 fallback broken {image_id}/{method}")
            diffs.append({"image_id":image_id,"material":r["material"],"mode":method,
                          "delta_psnr_vs_full":float(r["psnr_db"])-float(case["baseline"]["psnr_db"]),
                          "delta_psnr_vs_fast":float(r["psnr_db"])-float(case["fast_plain"]["psnr_db"]),
                          "delta_ssim_vs_fast":float(r["ssim"])-float(case["fast_plain"]["ssim"]),
                          "speedup_vs_full":float(case["baseline"]["encode_ms_median"])/float(r["encode_ms_median"])})
        for family in ("wavelet","error","fused"):
            errs=[int(case[f"upgrade_{family}_{pct}"]["sse"]) for pct in BUDGETS]
            if not (errs[2]<=errs[1]<=errs[0]<=fast_sse):
                raise AssertionError(f"Nested upgrade budget monotonicity failed: {image_id}/{family}")
    with (out/"raw_72x13.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(records[0]));w.writeheader()
        w.writerows(sorted(records,key=lambda r:(r["image_id"],METHODS.index(r["mode"]))))
    with (out/"paired_72x11.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(diffs[0]));w.writeheader();w.writerows(diffs)
    summary=[]
    for mode in METHODS:
        rows=[r for r in records if r["mode"]==mode]
        pairs=[d for d in diffs if d["mode"]==mode]
        if mode=="baseline":
            delta_full=0.0
            delta_fast=avg(float(v["baseline"]["psnr_db"])-float(v["fast_plain"]["psnr_db"]) for v in images.values())
            speed_ratio=1.0
        elif mode=="fast_plain":
            delta_full=avg(float(v["fast_plain"]["psnr_db"])-float(v["baseline"]["psnr_db"]) for v in images.values())
            delta_fast=0.0
            speed_ratio=statistics.median(float(v["baseline"]["encode_ms_median"])/float(v["fast_plain"]["encode_ms_median"]) for v in images.values())
        else:
            delta_full=avg(d["delta_psnr_vs_full"] for d in pairs)
            delta_fast=avg(d["delta_psnr_vs_fast"] for d in pairs)
            speed_ratio=statistics.median(d["speedup_vs_full"] for d in pairs)
        summary.append({
            "mode":mode,"images":len(rows),
            "mean_psnr_db":avg(float(r["psnr_db"]) for r in rows),
            "mean_ssim":avg(float(r["ssim"]) for r in rows),
            "mean_native_encode_ms":avg(float(r["encode_ms_median"]) for r in rows),
            "mean_psnr_delta_vs_full":delta_full,
            "mean_psnr_delta_vs_fast":delta_fast,
            "median_image_speedup_vs_full":speed_ratio,
            "mean_refined_block_fraction":avg(int(r["refined_blocks"])/BLOCKS for r in rows)
        })
    with (out/"summary_13_methods.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    candidates=[r for r in summary if not any(
        x["mode"]!=r["mode"] and
        x["mean_psnr_db"]>=r["mean_psnr_db"]-1e-9 and
        x["mean_native_encode_ms"]<=r["mean_native_encode_ms"]+1e-9 and
        (x["mean_psnr_db"]>r["mean_psnr_db"]+1e-9 or
        x["mean_native_encode_ms"]<r["mean_native_encode_ms"]-1e-9)
        for x in summary)]
    base=next(r for r in summary if r["mode"]=="baseline")
    def select(slack):
        qualifying=[r for r in summary if r["mean_psnr_db"]>=base["mean_psnr_db"]-slack]
        return min(qualifying,key=lambda r:r["mean_native_encode_ms"])
    selections={"within_0_1db":select(0.1)["mode"],
                "within_0_5db":select(0.5)["mode"],
                "within_1_0db":select(1.0)["mode"]}
    lines=["# AWG-BC7 v2 — controlled 72-TRAIN 1024x1024 selection experiment","",
       "**Exploratory training-only; all previous v1 images were already inspected. NOT a new independent test.**",
       "Methods share original RGB input, pinned MIT bc7enc modes 1/6 and identical quality evaluation.",
       "All upgrade methods: first fast mode6 pass, rank 65536 blocks, refine exact top K via full bc7enc, keep a candidate only if its decoded RGB SSE is smaller.",
       "No wavelet soft-threshold is used; block data are not changed before BC7 encoding.",
       "Timing includes the cheap pass, feature scoring, ranking and extra BC7 calls; excludes PNG I/O and offline quality metrics.",
       "Each original is processed once per mode with warmup and 2 timed repetitions (native median); hosted Ubuntu CPU.",
       "",
       "| Method | N | Mean PSNR, dB | Mean encoding, ms | ΔPSNR vs full, dB | ΔPSNR vs fast, dB |",
       "|---|---:|---:|---:|---:|---:|"]
    for r in summary:
        lines.append("| {} | {} | {:.4f} | {:.2f} | {:+.4f} | {:+.4f} |".format(
            r["mode"],r["images"],r["mean_psnr_db"],r["mean_native_encode_ms"],
            r["mean_psnr_delta_vs_full"],r["mean_psnr_delta_vs_fast"]))
    lines+=["","## Pareto frontier on THIS TRAIN dataset only",
       ", ".join(r["mode"] for r in candidates),"",
       "## Training-only illustrative quality constraints (not preset validation targets)",
       "- Allow <=0.1 dB mean PSNR deficit from full bc7enc: "+selections["within_0_1db"],
       "- Allow <=0.5 dB mean PSNR deficit: "+selections["within_0_5db"],
       "- Allow <=1.0 dB mean PSNR deficit: "+selections["within_1_0db"],"",
       "These are decisions fitted to this development dataset. External held-out data or genuinely independent texture families are required before claiming optimum.",
       "The top-ranking purely error-based and random/variance controls prevent misattributing a budgeted BC7 benefit to Wavelet features.",
       "No reduction in BC7 8bpp/VRAM, GPU sampling acceleration, independent patent novelty, or comparison with state-of-the-art encoders is demonstrated.",
       "",
       "Source commit: "+heads[0],
       "Pinned upstream bc7enc commit: "+UPSTREAM]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"VALIDATION.json").write_text(json.dumps({
        "verified":True,"scope":"TRAIN-only exploratory v2",
        "originals":72,"rows":len(records),"paired_rows":len(diffs),
        "methods":METHODS,"material_balance":{g:12 for g in GROUPS},
        "source_commit":heads[0],"upstream_sha":UPSTREAM,
        "pareto_modes_on_train":[r["mode"] for r in candidates],
        "training_selection_only":selections,
        "proof":"every upgraded image SSE <= same-source fast BC7; 10/25/50 nested exact-K budgets"
    },indent=2),encoding="utf-8")
    from scripts.plot_awg_v2 import render
    render(summary,out)
    files={str(f.relative_to(out)):digest(f) for f in out.rglob("*") if f.is_file()}
    (out/"SHA256_MANIFEST.json").write_text(json.dumps(files,indent=2),encoding="utf-8")
    print("\n".join(lines),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--root",default="resources/textures/train/albedo")
    a=p.parse_args()
    validate(a.input,a.output,a.root)
