"""Validate and preserve a complete AWG v0 CI artifact, including SHA256 checks.

This runs on a GitHub Actions downloaded synthetic artifact; it rejects
incomplete runs, score violations, inconsistent filenames, corrupt DDS/PNGs,
and any unexpected byte content. It does NOT certify independent benchmarks.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

PATTERNS = ("gradient", "checker", "stripes", "noise")
TRAIN_GROUPS = ("brick", "fabric", "metal", "organic", "stone", "wood")
METHODS = ("baseline", "soft_2", "soft_8", "adaptive_8", "awg_routed", "awg_exhaustive")


def check(source: Path, kind: str = "synthetic") -> dict:
    source = source.resolve()
    if kind not in {"synthetic", "train"}:
        raise ValueError(f"Unknown kind: {kind}")
    patterns = PATTERNS if kind == "synthetic" else tuple(g+"_traincrop" for g in TRAIN_GROUPS)
    manifest = json.loads((source / "sha256_manifest.json").read_text(encoding="utf-8"))
    for rel, expected in manifest.items():
        p = (source / rel).resolve()
        if not p.is_relative_to(source) or not p.is_file():
            raise ValueError(f"Missing/unsafe evidence file: {rel}")
        actual = hashlib.sha256(p.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"Hash mismatch: {rel}")
    files = [p for p in source.rglob("*") if p.is_file()]
    # The SHA manifest is generated after every other file.
    if len(files) != len(manifest) + 1:
        raise ValueError(f"Unexpected evidence files: {len(files)} != {len(manifest)+1}")
    env = json.loads((source / "environment.json").read_text(encoding="utf-8"))
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    if not env.get("git_commit") or not env.get("texconv_sha256"):
        raise ValueError("Missing versioned executable environment")
    if protocol.get("primary_metric") != "uint8 RGB SSE against ORIGINAL, block-additive":
        raise ValueError("Unknown metric protocol")
    if kind == "train":
        provenance = json.loads((source / "input_provenance.json").read_text(encoding="utf-8"))
        sources = provenance.get("selected_source_files", [])
        if len(sources) != 6 or {x.get("material") for x in sources} != set(TRAIN_GROUPS):
            raise ValueError("Missing or repeated source materials")
        for entry in sources:
            if entry.get("split") != "train" or entry.get("pattern") not in patterns:
                raise ValueError("Non-train image in engineering smoke")
            path = (Path.cwd() / entry["png_path"].replace(chr(92), "/")).resolve()
            if not path.is_relative_to(Path.cwd()) or not path.is_file():
                raise ValueError(f"Source outside repository: {path}")
            if hashlib.sha256(path.read_bytes()).hexdigest() != entry["png_sha256"]:
                raise ValueError(f"Original PNG provenance hash mismatch: {path}")
    with (source / "raw_results.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    counts = Counter((r["pattern"], r["method"]) for r in rows)
    if len(rows) != len(patterns)*len(METHODS):
        raise ValueError("Expected 4 patterns x 6 methods")
    if set(counts) != {(p, m) for p in patterns for m in METHODS}:
        raise ValueError("Unexpected/missing method-pattern pairs")
    if any(n != 1 for n in counts.values()):
        raise ValueError("Duplicate method-pattern pair")
    summaries = {}
    for pattern in patterns:
        records = {r["method"]:r for r in rows if r["pattern"] == pattern}
        baseline = float(records["baseline"]["sse"])
        routed = float(records["awg_routed"]["sse"])
        exhaustive = float(records["awg_exhaustive"]["sse"])
        if not 0 <= exhaustive <= routed + 0.001 or routed > baseline + 0.001:
            raise ValueError(f"BC7 block-select SSE condition failed: {pattern}")
        sizes = {int(r["dds_bytes"]) for r in records.values()}
        if len(sizes) != 1:
            raise ValueError(f"BC7 format bytes differ: {pattern}")
        if any(r["is_synthetic"].lower() != str(kind == "synthetic").lower() for r in records.values()):
            raise ValueError("Unexpected non-synthetic data")
        for method in METHODS:
            dds_stem = method.removeprefix("awg_")
            from src.wavelet_bc7.dds import inspect_bc7_dds
            info = inspect_bc7_dds(source / pattern / (dds_stem + ".dds"))
            if info.width != env["size"] or info.height != env["size"]:
                raise ValueError(f"Invalid DDS geometry for {pattern}/{method}")
        summaries[pattern] = {"baseline_sse":baseline,"routed_sse":routed,
                              "exhaustive_sse":exhaustive,"dds_bytes":sizes.pop()}
    return {"status":kind+"_engineering_verified","patterns":summaries,
            "source_commit":env["git_commit"],"codec_sha256":env["texconv_sha256"],
            "files":len(files),"scientific_limitations":"one 64x64 software smoke per input, single run, not an independent test"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact",required=True)
    parser.add_argument("--out",required=True)
    parser.add_argument("--kind",choices=["synthetic","train"],default="synthetic")
    a = parser.parse_args()
    source=Path(a.artifact).resolve()
    output=Path(a.out).resolve()
    if output.exists():
        raise FileExistsError(output)
    result=check(source, a.kind)
    output.parent.mkdir(parents=True,exist_ok=True)
    shutil.copytree(source,output)
    (output / "EVIDENCE_AUDIT.json").write_text(json.dumps(result, indent=2)+"\n",encoding="utf-8")
    print("PASSED",json.dumps(result,indent=2))


if __name__=="__main__":
    main()
