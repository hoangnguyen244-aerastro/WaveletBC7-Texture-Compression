"""Verify Windows MSVC AWG smoke and archive only essential small numeric evidence.

This is single-image, single-run, non-independent smoke, not a PC performance
comparison with the Ubuntu benchmark or an external data set.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import shutil
import math

MODES={"baseline","fast_plain","wavelet_routing_plain","wavelet_fast","routed_exact"}

def sha256(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for buf in iter(lambda: f.read(1024*1024),b""):
            h.update(buf)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    base=Path(a.input).resolve()
    found=list(base.rglob("raw_results.csv"))
    if len(found)!=1:
        raise ValueError(f"Expected exactly one Windows CSV; found {len(found)}")
    src=found[0].parent
    with found[0].open(newline="",encoding="utf-8-sig") as f:
        records=list(csv.DictReader(f))
    if len(records)!=5 or {r["mode"] for r in records}!=MODES:
        raise ValueError("Expected five AWG v1b methods")
    inputs=json.loads((src/"input_sha256.json").read_text(encoding="utf-8"))
    env=json.loads((src/"environment.json").read_text(encoding="utf-8"))
    protocol=json.loads((src/"protocol.json").read_text(encoding="utf-8"))
    if len(inputs)!=1 or inputs[0]["split"]!="train" or inputs[0]["material"]!="brick":
        raise ValueError("Unexpected original provenance")
    original=(Path.cwd()/"resources/textures/train/albedo"/inputs[0]["path"]).resolve()
    if not original.is_file() or sha256(original)!=inputs[0]["source_sha256"]:
        raise ValueError("Original PNG was modified or missing")
    if protocol["split"]!="train" or protocol["count"]!=1:
        raise ValueError("Unexpected split")
    if "windows" not in env["platform"].lower():
        raise ValueError("Not a Windows-run artifact")
    if env.get("upstream_bc7enc_commit")!="b9438627eef73a1157e84201b6fa6eb2ffd6d9f0":
        raise ValueError("Unexpected upstream codec commit")
    for r in records:
        if r["image_id"] != inputs[0]["image_id"]:
            raise ValueError("Unexpected image")
        if int(r["dds_payload_bytes"])!=1048576:
            raise ValueError("Expected full-resolution 8-bpp BC7")
        mse=int(r["sse"])/(3*1024*1024)
        if abs(mse-float(r["mse"]))>1e-8:
            raise ValueError("Incorrect MSE")
        if int(r["candidate_calls"])!=(131072 if r["mode"]=="routed_exact" else 65536):
            raise ValueError("Wrong block encode calls")
    d={r["mode"]:r for r in records}
    if int(d["routed_exact"]["sse"])>int(d["baseline"]["sse"]):
        raise ValueError("Exact selection broke baseline condition")
    out=Path(a.out).resolve()
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    for name in ("raw_results.csv","environment.json","protocol.json","input_sha256.json","REPORT.md"):
        shutil.copyfile(src/name,out/name)
    audit={
        "checked":True,"scope":"single TRAIN image MSVC/Windows smoke; not independent scientific benchmark",
        "image_id":inputs[0]["image_id"],"methods":sorted(MODES),"rows":5,
        "original_png_sha256":inputs[0]["source_sha256"],
        "encoder_binary_sha256":env["encoder_binary_sha256"],
        "source_commit":env["git_commit"],
        "note":"One repetition, no warmup: time values only demonstration; compare on same Windows PC in future"}
    (out/"AUDIT.json").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
    (out/"SHA256_MANIFEST.json").write_text(json.dumps({f.name:sha256(f) for f in out.iterdir() if f.is_file()},indent=2)+"\n",encoding="utf-8")
    print(json.dumps(audit,indent=2))
if __name__=="__main__":
    main()
