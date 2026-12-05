"""Independent Microsoft DirectXTex texconv check for native AWG BC7 DDS output.

Requires a previously successful AWG v1 sample artifact and Windows.
No encoder-specific decoder shortcut: compares texconv decoded PNG against
the pixels returned by the independent bc7decomp decoder in native AWG.
"""
from pathlib import Path
import argparse
import json
import numpy as np
from PIL import Image
from src.wavelet_bc7.codec import Texconv
from src.wavelet_bc7.dds import inspect_bc7_dds

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--sample-root",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--texconv",default="tools/texconv.exe")
    args=parser.parse_args()
    base=Path(args.sample_root).resolve()
    out=Path(args.output).resolve()
    out.mkdir(parents=True,exist_ok=True)
    coder=Texconv(args.texconv,backend="cpu")
    matches=[]
    for dds in sorted(base.rglob("*.dds")):
        info=inspect_bc7_dds(dds)
        expected=dds.with_suffix(".png")
        if not expected.is_file():
            raise FileNotFoundError(expected)
        outpng=out/(dds.stem+"_microsoft_decoder.png")
        coder.decode(dds,outpng)
        with Image.open(expected) as img:
            reference=np.asarray(img.convert("RGB"),dtype=np.int16)
        with Image.open(outpng) as img:
            actual=np.asarray(img.convert("RGB"),dtype=np.int16)
        if reference.shape!=actual.shape or reference.shape[:2]!=(info.height,info.width):
            raise AssertionError(f"Geometry/size inconsistent for {dds.name}")
        differences=np.abs(reference-actual)
        mismatches=int(np.count_nonzero(differences))
        maximum=int(np.max(differences))
        matches.append({"dds":str(dds.relative_to(base)),"decoded_pixels_equal":mismatches==0,
                        "differing_rgb_values":mismatches,"max_abs_difference":maximum,
                        "payload_bytes":info.payload_bytes})
        print(dds.name,"mismatch_values",mismatches,"max_difference",maximum,flush=True)
    if not matches:
        raise ValueError("No BC7 DDS samples found")
    (out/"DECODER_CROSSCHECK.json").write_text(json.dumps({
        "reference":"native bc7decomp from pinned bc7enc_rdo",
        "independent":"Microsoft DirectXTex texconv.exe",
        "files":matches},indent=2),encoding="utf-8")
    if any(not m["decoded_pixels_equal"] for m in matches):
        raise AssertionError("Native vs Microsoft BC7 decoding mismatch: inspect decoder artifacts")
    print("PASSED",len(matches),"native DDS BC7 samples, byte-exact decoded RGB")

if __name__=="__main__":
    main()
