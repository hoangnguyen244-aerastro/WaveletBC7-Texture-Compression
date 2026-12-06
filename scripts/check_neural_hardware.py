"""AWG Neural v3 reproducibility probe, safe on CPUs and GTX 16 GPUs.

No model is installed or trained. The result is a *hardware capability* report,
not a compression benchmark. Run from repository root with Python 3.11+.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    if output.exists():
        raise FileExistsError(f"Refusing overwrite: {output}")
    report = {
        "stage": "AWG v3 neural hardware feasibility (NOT compression benchmark)",
        "python": sys.version,
        "operating_system": platform.platform(),
        "processor": platform.processor(),
        "torch_installed": False,
        "cuda_usable": False,
        "notes": [
            "GTX 16-series has CUDA cores but no Tensor Cores",
            "The NVIDIA RTXNTC SDK compressor formally requires an RTX 2000-series or newer; this script does not invoke that SDK",
            "A small custom PyTorch model may run on CUDA if the installed binary supports this GPU compute capability",
        ],
    }
    if shutil.which("nvidia-smi"):
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader,nounits"],
            text=True, capture_output=True, timeout=15, check=False,
        )
        report["nvidia_smi"] = {
            "returncode": result.returncode,
            "gpu_info": result.stdout.strip(),
            "stderr": result.stderr.strip()[:500],
        }
    try:
        import torch
        report["torch_installed"] = True
        report["torch_version"] = torch.__version__
        report["torch_cuda_runtime"] = torch.version.cuda
        report["cuda_usable"] = bool(torch.cuda.is_available())
        if report["cuda_usable"]:
            d = torch.cuda.current_device()
            report["cuda_device_name"] = torch.cuda.get_device_name(d)
            report["cuda_compute_capability"] = list(torch.cuda.get_device_capability(d))
            report["cuda_memory_total_bytes"] = int(
                torch.cuda.get_device_properties(d).total_memory
            )
            # A real minimal CUDA compute check, not just device enumeration.
            x = torch.arange(64, dtype=torch.float32, device="cuda")
            y = (x * x).sum()
            torch.cuda.synchronize()
            report["cuda_compute_smoke_result"] = float(y.cpu().item())
    except ImportError:
        report["torch_import_note"] = "Not installed; CPU Python can still run"
    except Exception as exc:
        report["cuda_usable"] = False
        report["torch_probe_error"] = f"{type(exc).__name__}: {exc}"

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
