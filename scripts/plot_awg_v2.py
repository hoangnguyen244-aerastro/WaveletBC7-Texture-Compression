"""Static reproducible charts for AWG v2 TRAIN-only Pareto/quality-budget curves.

Each point is a mean over 72 existing TRAIN textures. Neither means nor
virtual-CI times represent an independent external benchmark.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def render(summary, output):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    data={s["mode"]:s for s in summary}
    fig,ax=plt.subplots(figsize=(13,8))
    groups={"BC7 refs":["baseline","fast_plain"],
            "random/variance":["upgrade_random_25","upgrade_variance_25"],
            "Wavelet":["upgrade_wavelet_10","upgrade_wavelet_25","upgrade_wavelet_50"],
            "Decode-error":["upgrade_error_10","upgrade_error_25","upgrade_error_50"],
            "Haar + error":["upgrade_fused_10","upgrade_fused_25","upgrade_fused_50"]}
    for name,modes in groups.items():
        xs=[data[k]["mean_native_encode_ms"] for k in modes]
        ys=[data[k]["mean_psnr_db"] for k in modes]
        ax.plot(xs,ys,"o-",label=name,markersize=7,linewidth=1.4)
    for k,item in data.items():
        label=k.replace("upgrade_","").replace("_"," ")
        ax.annotate(label,(item["mean_native_encode_ms"],item["mean_psnr_db"]),
                    textcoords="offset points",xytext=(5,4),fontsize=8)
    ax.set_xlabel("Mean native CPU encoding time per 1024x1024 image (ms)")
    ax.set_ylabel("Mean decoded RGB PSNR (dB)")
    ax.set_title("AWG-BC7 v2: quality-time tradeoff, 72 TRAIN images (not independent test)")
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right",fontsize=9)
    fig.tight_layout()
    fig.savefig(out/"pareto_quality_time.png",dpi=180)
    plt.close(fig)

    fig,ax=plt.subplots(figsize=(10,6))
    for family in ("wavelet","error","fused"):
        xs=[10,25,50]
        ys=[data[f"upgrade_{family}_{pct}"]["mean_psnr_delta_vs_fast"] for pct in xs]
        ax.plot(xs,ys,"o-",label=family,linewidth=2,markersize=7)
    ax.set_xlabel("Blocks offered a second full BC7 encode (%)")
    ax.set_ylabel("Mean PSNR gain over fast BC7 (dB)")
    ax.set_title("Fixed block-budget sensitivity — 72 TRAIN source textures")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out/"gain_vs_upgrade_budget.png",dpi=180)
    plt.close(fig)
