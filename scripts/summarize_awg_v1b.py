"""AWG v1b ablation: 72 existing TRAIN textures only, full 1024x1024.

No held-out claims. Distinguishes Wavelet-guided mode selection from Wavelet
pixel preprocessing by matching the *same* fast/full BC7 profile per block.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math
import shutil
import statistics

GROUPS=("brick","fabric","metal","organic","stone","wood")
METHODS=("baseline","fast_plain","wavelet_routing_plain","wavelet_fast","routed_exact")
UPSTREAM="b9438627eef73a1157e84201b6fa6eb2ffd6d9f0"

def sha256(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as file:
        for chunk in iter(lambda: file.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()

def mean(vals):
    items=[float(v) for v in vals if math.isfinite(float(v))]
    return statistics.mean(items) if items else float("nan")

def run(inp,out,source):
    inp=Path(inp).resolve();out=Path(out).resolve();source=Path(source).resolve()
    if out.exists():
        raise FileExistsError(out)
    out.mkdir(parents=True)
    records=[];heads=[]
    for group in GROUPS:
        folder=inp/("awg-v1b-train-"+group)
        with (folder/"raw_results.csv").open(newline="",encoding="utf-8-sig") as file:
            rs=list(csv.DictReader(file))
        if len(rs)!=12*len(METHODS):
            raise AssertionError(f"{group}: {len(rs)} rows !=60")
        prot=json.loads((folder/"protocol.json").read_text(encoding="utf-8"))
        env=json.loads((folder/"environment.json").read_text(encoding="utf-8"))
        ips=json.loads((folder/"input_sha256.json").read_text(encoding="utf-8"))
        if prot["split"]!="train" or prot["count"]!=12 or set(prot["modes"])!=set(METHODS):
            raise AssertionError("Wrong method/size/split")
        if env["upstream_bc7enc_commit"]!=UPSTREAM:
            raise AssertionError("Wrong upstream")
        if prot["warmup"]<1 or prot["repeats"]<2:
            raise AssertionError("Not repeated")
        if len({r["image_id"] for r in ips})!=12:
            raise AssertionError("Duplicate images")
        for img in ips:
            file=(source/img["path"]).resolve()
            if not file.is_relative_to(source) or not file.is_file() or sha256(file)!=img["source_sha256"]:
                raise AssertionError("Source PNG checksum mismatch: "+img["image_id"])
        shas={r["image_id"]:r["source_sha256"] for r in ips}
        for r in rs:
            if r["image_id"] not in shas or r["source_sha256"]!=shas[r["image_id"]]:
                raise AssertionError("Wrong source provenance")
            if r["split"]!="train" or r["material"]!=group:
                raise AssertionError("Test leakage")
            if int(r["dds_payload_bytes"])!=1048576 or int(r["dds_file_bytes"])!=1048724:
                raise AssertionError("Wrong BC7 bytes")
            if int(r["candidate_calls"])!=(131072 if r["mode"]=="routed_exact" else 65536):
                raise AssertionError("Wrong encoder call count")
            if abs(int(r["sse"])/(1024*1024*3)-float(r["mse"]))>1e-8:
                raise AssertionError("MSE formula")
            if float(r["encode_ms_median"])<=0:
                raise AssertionError("Bad elapsed time")
            records.append(r)
        heads.append(env["git_commit"])
        dest=out/"per_material"/group;dest.mkdir(parents=True)
        for file in ("environment.json","protocol.json","input_sha256.json","REPORT.md"):
            shutil.copyfile(folder/file,dest/file)
    if len(set(heads))!=1:
        raise AssertionError("Mixed source commits")
    byimage={}
    for r in records:
        x=byimage.setdefault(r["image_id"],{})
        if r["mode"] in x:raise AssertionError("Duplicate method")
        x[r["mode"]]=r
    if len(byimage)!=72:
        raise AssertionError("Wrong original train image count")
    pairs=[]
    for ident,cases in sorted(byimage.items()):
        if set(cases)!=set(METHODS):
            raise AssertionError("Missing method")
        if int(cases["routed_exact"]["sse"])>int(cases["baseline"]["sse"]):
            raise AssertionError("Exact baseline safety failure")
        for mode in METHODS[1:]:
            b=cases["baseline"];r=cases[mode];ref=cases["wavelet_routing_plain"]
            pairs.append({"image_id":ident,"material":r["material"],"method":mode,
                          "delta_psnr_db_vs_baseline":float(r["psnr_db"])-float(b["psnr_db"]),
                          "delta_psnr_db_vs_routing_plain":float(r["psnr_db"])-float(ref["psnr_db"]),
                          "speedup_vs_baseline":float(b["encode_ms_median"])/float(r["encode_ms_median"])})
    with (out/"raw_results_train72.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(records[0]));w.writeheader()
        w.writerows(sorted(records,key=lambda r:(r["image_id"],METHODS.index(r["mode"]))))
    with (out/"paired_train72.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(pairs[0]));w.writeheader();w.writerows(pairs)
    lines=["# AWG v1b 72-TRAIN 1024×1024 ablation","",
        "**Exploratory development experiment, NOT independent validation. No validation/test PNGs were read.**",
        "This study runs after examining all 120 AWG v1 results, so it must NOT reuse the former V3 test split as fresh confirmation.",
        "",
        "| Mode | n | Mean PSNR, dB | Mean encoding time, ms | ΔPSNR vs baseline, dB |",
        "|---|---:|---:|---:|---:|"]
    summary=[]
    for mode in METHODS:
        rr=[r for r in records if r["mode"]==mode]
        ps=mean(r["psnr_db"] for r in rr)
        tm=mean(r["encode_ms_median"] for r in rr)
        delta=mean(p["delta_psnr_db_vs_baseline"] for p in pairs if p["method"]==mode) if mode!="baseline" else 0
        summary.append({"mode":mode,"n":len(rr),"mean_psnr_db":ps,
                        "mean_encode_ms":tm,"delta_vs_baseline_db":delta})
        lines.append(f"| {mode} | {len(rr)} | {ps:.4f} | {tm:.2f} | {delta:+.4f} |")
    difference=mean(float(c["wavelet_fast"]["psnr_db"])-float(c["wavelet_routing_plain"]["psnr_db"]) for c in byimage.values())
    lines+=["",f"**Preprocessing-only paired comparison:** wavelet_fast vs wavelet_routing_plain ΔPSNR = {difference:+.4f} dB on 72 TRAIN images.",
        "The two arms use exactly the same per-block fast/full BC7 routing rule; the distinction is soft-thresholding of source pixels.",
        "Caution: conditional on the pinned original dataset, no new independent test; does not establish patent novelty or generalization.",
        "BC7 payload remains 8 bpp. An improvement in encoding time is not automatically an improvement in visual quality.",
        "","Source commit: "+heads[0],"Upstream bc7enc SHA: "+UPSTREAM]
    (out/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"VALIDATION.json").write_text(json.dumps({
        "verified":True,"scope":"TRAIN-only exploratory ablation","images":72,"rows":len(records),
        "paired":len(pairs),"methods":METHODS,"source_commit":heads[0],"upstream":UPSTREAM,
        "wavelet_preprocessing_delta_psnr_db":difference},indent=2),encoding="utf-8")
    with (out/"summary_train72.csv").open("w",newline="",encoding="utf-8") as file:
        w=csv.DictWriter(file,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
    checks={str(p.relative_to(out)):sha256(p) for p in out.rglob("*") if p.is_file()}
    (out/"SHA256_MANIFEST.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
    print("\n".join(lines),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--root",default="resources/textures/train/albedo")
    a=p.parse_args()
    run(a.input,a.output,a.root)
