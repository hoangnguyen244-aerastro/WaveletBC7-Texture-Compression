"""Verify and aggregate six material-stratified 1024x1024 AWG v1 CI batches.

Descriptive CPU measurements only. No inference of patent novelty, GPU speed, or
an independent image-family-disjoint generalization from the existing 120 PNGs.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
import shutil
import statistics
from collections import Counter, defaultdict
from pathlib import Path

MATERIALS = ("brick","fabric","metal","organic","stone","wood")
METHODS = ("baseline","fast_plain","wavelet_fast","routed_exact")
SPLITS = ("train","validation","test","all")
EXPECTED = {"train":72,"validation":24,"test":24}
UPSTREAM = "b9438627eef73a1157e84201b6fa6eb2ffd6d9f0"

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def fmt(n,d=4):
    return "N/A" if not math.isfinite(n) else f"{n:.{d}f}"

def mean(items):
    a=[float(x) for x in items if math.isfinite(float(x))]
    return statistics.mean(a) if a else float("nan")

def validate_and_summarize(indir,outdir,root):
    indir=Path(indir).resolve()
    root=Path(root).resolve()
    outdir=Path(outdir).resolve()
    if outdir.exists():
        raise FileExistsError(outdir)
    outdir.mkdir(parents=True)
    records=[]; metadata=[]; per_material={}
    for group in MATERIALS:
        folder=indir/("awg-v1-1024-"+group)
        with (folder/"raw_results.csv").open(newline="",encoding="utf-8-sig") as file:
            table=list(csv.DictReader(file))
        if len(table)!=20*len(METHODS):
            raise AssertionError(f"{group}: wanted 80 rows, got {len(table)}")
        env=json.loads((folder/"environment.json").read_text(encoding="utf-8"))
        proto=json.loads((folder/"protocol.json").read_text(encoding="utf-8"))
        inputs=json.loads((folder/"input_sha256.json").read_text(encoding="utf-8"))
        if proto["material"]!=group or proto["split"]!="all" or proto["count"]!=20:
            raise AssertionError("Unexpected protocol: "+group)
        if env["upstream_bc7enc_commit"]!=UPSTREAM or not env["encoder_binary_sha256"]:
            raise AssertionError("Unpinned encoder: "+group)
        if proto.get("warmup",0)<1 or proto.get("repeats",0)<2:
            raise AssertionError("Inadequate repetitions: "+group)
        if set(proto["modes"])!=set(METHODS):
            raise AssertionError("Unexpected methods: "+group)
        lookup={r["image_id"]:r for r in inputs}
        if len(lookup)!=20:
            raise AssertionError("Missing or repeated source PNGs: "+group)
        for id_, entry in lookup.items():
            src=(root/entry["path"]).resolve()
            if not src.is_relative_to(root) or not src.is_file():
                raise AssertionError(f"Bad source: {src}")
            if sha256(src)!=entry["source_sha256"]:
                raise AssertionError(f"PNG source changed: {id_}")
        per_material[group]={"head":env["git_commit"],
                             "encoder_sha256":env["encoder_binary_sha256"],
                             "original_images":20}
        for row in table:
            if row["image_id"] not in lookup or row["material"]!=group:
                raise AssertionError("Unexpected result source")
            if row["split"]!=lookup[row["image_id"]]["split"]:
                raise AssertionError("Split mismatch")
            if row["source_sha256"]!=lookup[row["image_id"]]["source_sha256"]:
                raise AssertionError("Source hash mismatch")
            if int(row["dds_payload_bytes"])!=1048576 or int(row["dds_file_bytes"])!=1048724:
                raise AssertionError("BC7 8-bpp payload invalid")
            if int(row["warmup"])<1 or int(row["repeats"])<2:
                raise AssertionError("Insufficient independent repeated encodes")
            sse=int(row["sse"])
            mse=sse/(1024*1024*3)
            if abs(float(row["mse"])-mse)>1e-8:
                raise AssertionError("MSE/SSE inconsistency")
            if sse>0 and abs(float(row["psnr_db"])-10*math.log10(65025/mse))>1e-5:
                raise AssertionError("PSNR/SSE inconsistent")
            if float(row["encode_ms_median"])<=0:
                raise AssertionError("Nonpositive encoding time")
            if int(row["candidate_calls"])!=(65536*(2 if row["mode"]=="routed_exact" else 1)):
                raise AssertionError("Wrong per-block encoder call count")
            records.append(row)
        for name in ("environment.json","protocol.json","input_sha256.json","REPORT.md"):
            target=outdir/group
            target.mkdir(exist_ok=True)
            shutil.copyfile(folder/name,target/name)
        metadata.append(env)
    ids=defaultdict(dict)
    for r in records:
        if r["mode"] in ids[r["image_id"]]:
            raise AssertionError("Duplicate method/image: "+r["image_id"])
        ids[r["image_id"]][r["mode"]]=r
    if len(ids)!=120:
        raise AssertionError(f"Missing textures: got {len(ids)}")
    if len({v["git_commit"] for v in metadata})!=1:
        raise AssertionError("Batches were built from different commits")
    paired=[]
    for image_id,methods in sorted(ids.items()):
        if set(methods)!=set(METHODS):
            raise AssertionError("Missing method for image "+image_id)
        baseline=methods["baseline"]
        for mode in METHODS[1:]:
            r=methods[mode]
            if mode=="routed_exact" and int(r["sse"])>int(baseline["sse"]):
                raise AssertionError("Exact baseline safeguard violated")
            paired.append({
                "image_id":image_id,"material":r["material"],"split":r["split"],
                "method":mode,"delta_psnr_db":float(r["psnr_db"])-float(baseline["psnr_db"]),
                "delta_ssim":float(r["ssim"])-float(baseline["ssim"]),
                "delta_mse":float(r["mse"])-float(baseline["mse"]),
                "encode_speedup_baseline_over_method":float(baseline["encode_ms_median"])/float(r["encode_ms_median"]),
                "baseline_encode_ms":float(baseline["encode_ms_median"]),
                "method_encode_ms":float(r["encode_ms_median"]),
                "baseline_sse":int(baseline["sse"]),"method_sse":int(r["sse"])})
    splits=Counter(methods["baseline"]["split"] for methods in ids.values())
    if dict(splits)!=EXPECTED:
        raise AssertionError(f"Expected split 72/24/24 but got {splits}")
    for grp in MATERIALS:
        cnt=Counter(methods["baseline"]["split"] for methods in ids.values()
                    if methods["baseline"]["material"]==grp)
        if cnt!={"train":12,"validation":4,"test":4}:
            raise AssertionError(f"Wrong split by material: {grp} {cnt}")
    with (outdir/"raw_results_120.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(records[0]));w.writeheader()
        w.writerows(sorted(records,key=lambda r:(r["image_id"],METHODS.index(r["mode"]))))
    with (outdir/"paired_results.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(paired[0]));w.writeheader();w.writerows(paired)
    rows=[]
    for split in SPLITS:
        for mode in METHODS:
            rr=[r for r in records if r["mode"]==mode and (split=="all" or r["split"]==split)]
            pr=[r for r in paired if r["method"]==mode and (split=="all" or r["split"]==split)]
            n=len(rr)
            r={"split":split,"mode":mode,"n_images":n,
               "mean_psnr_db":mean(x["psnr_db"] for x in rr),
               "mean_ssim":mean(x["ssim"] for x in rr),
               "mean_mse":mean(x["mse"] for x in rr),
               "mean_encode_ms":mean(x["encode_ms_median"] for x in rr),
               "mean_delta_psnr_db":mean(x["delta_psnr_db"] for x in pr) if pr else 0,
               "mean_delta_ssim":mean(x["delta_ssim"] for x in pr) if pr else 0,
               "median_image_speedup":statistics.median(x["encode_speedup_baseline_over_method"] for x in pr) if pr else 1}
            rows.append(r)
    with (outdir/"summary.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    lines=["# AWG-BC7 v1: full-resolution study on the existing 120-texture set","",
        "**Status:** Fixed algorithm checked across 120 input images, CPU-only, pinned MIT bc7enc modes 1/6. Descriptive measurements, not independently sourced textures and not user-PC/GPU benchmark.",
        "",
        "Input dimensions: 1024×1024, 6×20 categories, preserved V3 split 72 development / 24 validation / 24 previously held-out.",
        "All code paths output 128-bit/4×4 BC7 blocks. No 100× VRAM or disk reduction.",
        "Timing from GitHub hosted Ubuntu CPU, within each material job, native block encode (Wavelet & exact candidate decode included); it excludes PNG file I/O and GPU sampling.",
        "Warmup 1 and two measured native encoding repeats per image/mode; use the median of those two repetitions.",
        "",
        "| Split | Mode | n | Mean PSNR, dB | Mean ΔPSNR, dB | Mean encoding time, ms | Median per-image speed ratio vs baseline |",
        "|---|---|---:|---:|---:|---:|---:|"]
    for row in rows:
        lines.append("| "+str(row["split"])+" | "+str(row["mode"])+" | "+str(row["n_images"])+" | "+fmt(row["mean_psnr_db"])+" | "+fmt(row["mean_delta_psnr_db"])+" | "+fmt(row["mean_encode_ms"],1)+" | "+fmt(row["median_image_speedup"],3)+"× |")
    lines += ["","## Critical interpretation",
      "- Compare wavelet_fast against fast_plain as a **combined-policy** contrast, NOT a clean Wavelet ablation: wavelet_fast changes both pixel preprocessing and the decision to use full versus fast BC7 settings for high-detail blocks. To isolate preprocessing, add a wavelet_routing_without_preprocess arm with exactly matching per-block encoder settings.",
      "- routed_exact compares the baseline against one additional Wavelet-modified candidate, uses **two** full BC7 block encodes, and is not expected to beat baseline encoding time.",
      "- Numeric improvements from exact selection follow from baseline inclusion; they do not prove a novel codec or perceptual superiority.",
      "- Do not treat 120 samples as independent origins without evidence of source-family independence; bootstrap or p-values would need cluster-aware provenance.",
      "- The held-out 24 images are now part of this evaluation; future algorithm tuning cannot call subsequent evaluations on them independent.",
      "- External codec competition, GPU FPS, custom PC timing, compression-rate savings, patent clearance and 100× claims remain untested.",
      "", "## Evidence",
      "- raw_results_120.csv: 480 source/method observations",
      "- paired_results.csv: 360 paired differences against the same source baseline",
      "- summary.csv: 16 descriptive summary rows",
      "- group folders: version metadata, input source SHA256, exact method settings and individual reports",
      "", "## Reproducibility",
      "Source commit: "+metadata[0]["git_commit"],
      "Upstream bc7enc commit: "+UPSTREAM]
    (outdir/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (outdir/"VALIDATION.json").write_text(json.dumps({
        "aggregator_revision":"preprocessing/profile confounding explicitly acknowledged",
        "verified":True,"images":len(ids),"rows":len(records),"paired_rows":len(paired),
        "split_counts":dict(splits),"methods":METHODS,"material_counts":{g:20 for g in MATERIALS},
        "upstream_commit":UPSTREAM,"source_commit":metadata[0]["git_commit"],
        "scope":"CPU-only descriptive study, images not independently sourced"
    },indent=2),encoding="utf-8")
    content={str(f.relative_to(outdir)):sha256(f) for f in outdir.rglob("*") if f.is_file()}
    (outdir/"SHA256_MANIFEST.json").write_text(json.dumps(content,indent=2),encoding="utf-8")
    print("\n".join(lines),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--root",default="resources/textures/train/albedo")
    a=p.parse_args()
    validate_and_summarize(a.input,a.output,a.root)
