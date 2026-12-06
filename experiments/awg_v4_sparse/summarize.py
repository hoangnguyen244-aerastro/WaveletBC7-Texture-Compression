"""Aggregate training folds and lock quantizers; or summarize external test. English tables/plots."""
import argparse,json,pathlib
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=pathlib.Path
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--output',required=True);p.add_argument('--split',choices=['train','test'],required=True);a=p.parse_args()
    out=P(a.output);out.mkdir(parents=True,exist_ok=False);paths=sorted(P(a.input).rglob('raw_metrics.csv'));assert len(paths)==6,paths
    t=pd.concat([pd.read_csv(x) for x in paths],ignore_index=True);n=72 if a.split=='train' else 48;m=27 if a.split=='train' else 9
    assert len(t)==n*m and t.image_id.nunique()==n and set(t.split)=={a.split}
    assert (t.groupby('image_id').size()==m).all() and not t.duplicated(['image_id','method']).any()
    assert t.groupby('material').image_id.nunique().eq(n//6).all()
    assert (t.bytes>0).all() and np.allclose(t.bpp,t.bytes*8/(1024**2)) and t.file_sha256.str.fullmatch('[0-9a-f]{64}').all()
    base=t[t.method=='BC7_Full'].set_index('image_id');z=t[t.method=='BC7_Full_Zstd'].set_index('image_id');assert (z.sse==base.sse).all()
    hybrid=t[t.ratio>0].copy();assert (hybrid.sse<=hybrid.image_id.map(base.sse)*hybrid.ratio).all()
    assert (hybrid[['bc7_tiles','residual_tiles','copy_tiles']].sum(axis=1)==1024).all()
    t.to_csv(out/'raw_metrics.csv',index=False)
    cols=['bytes','bpp','psnr_db','ssim','encode_ms','decode_ms','bc7_tiles','residual_tiles','copy_tiles']
    summary=t.groupby('method')[cols].mean();summary.to_csv(out/'summary.csv');t.groupby(['material','method'])[cols].mean().to_csv(out/'by_material.csv')
    if a.split=='train':
        lock={}
        for wave in (False,True):
            for ratio in (1,2,4):
                prefix='Wavelet' if wave else 'Spatial'
                lock[f'{wave}_{ratio}']=min((4,8,16,32),key=lambda q:(summary.loc[f'{prefix}_r{ratio}_q{q}','bytes'],q))
        (out/'locked_selection.json').write_text(json.dumps(lock,indent=2))
    else:
        rng=np.random.default_rng(20261207);comparisons=[]
        for method,g in t.groupby('method'):
            g=g.set_index('image_id').loc[base.index];d=(g.psnr_db-base.psnr_db).to_numpy();b=100*(1-g.bytes/base.bytes).to_numpy()
            draw=rng.integers(0,n,(5000,n));ci=np.quantile(b[draw].mean(axis=1),[.025,.975])
            comparisons.append(dict(method=method,n=n,mean_delta_psnr_db=d.mean(),mean_byte_saving_pct=b.mean(),saving_ci_low=ci[0],saving_ci_high=ci[1],images_smaller_than_bc7=int((g.bytes<base.bytes).sum()),images_smaller_than_zstd=int((g.bytes<z.bytes).sum())))
        pd.DataFrame(comparisons).to_csv(out/'paired_comparisons.csv',index=False)
        fig,ax=plt.subplots(figsize=(8,5));ax.scatter(summary.bpp,summary.psnr_db)
        for label,row in summary.iterrows():ax.annotate(label,(row.bpp,row.psnr_db),fontsize=7)
        ax.set(xlabel='Actual file bitrate (bpp)',ylabel='Mean PSNR (dB)',title='External RGB textures: rate–distortion');ax.grid(alpha=.2);fig.tight_layout();fig.savefig(out/'rate_distortion.png',dpi=180);plt.close(fig)
        g=t.groupby(['material','method']).bytes.mean().unstack()/1024;g.plot.bar(figsize=(11,6),ylabel='Mean file size (KiB)',title='Actual stored bytes by material');plt.legend(fontsize=7,ncol=2);plt.tight_layout();plt.savefig(out/'bytes_by_material.png',dpi=180);plt.close()
    (out/'audit.json').write_text(json.dumps(dict(split=a.split,images=n,methods=m,rows=len(t),passed=True,limitations='Single-trial CPU wall time; exact hashes and SSE checked by driver; bootstrap image-level, conditional on sample; source-family audit outstanding'),indent=2))
    report=['# AWG v4 '+a.split+' benchmark','',f'{n} RGB textures, {m} methods, {len(t)} real measurements.','', '| Method | Mean bpp | Mean PSNR (dB) | Mean SSIM | Encode (ms) | Decode (ms) |','|---|---:|---:|---:|---:|---:|']
    for label,row in summary.iterrows():report.append(f'| {label} | {row.bpp:.4f} | {row.psnr_db:.4f} | {row.ssim:.6f} | {row.encode_ms:.2f} | {row.decode_ms:.2f} |')
    report+=['','CPU single-trial wall time, not historical native-only timings. AWG1 is a custom storage format. No GPU-memory claim. Test source-family independence remains subject to provenance audit.']
    (out/'REPORT.md').write_text('\n'.join(report)+'\n');print('\n'.join(report))
if __name__=='__main__':main()
