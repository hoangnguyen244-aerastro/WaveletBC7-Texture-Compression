"""Native BC7 full/fast, same Zstd control, AWG1 wavelet/spatial ablation.
Run from repo root: python -m experiments.awg_v4_sparse.benchmark ...
"""
import argparse,csv,hashlib,json,pathlib,platform,sys,time,subprocess,tempfile
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity
import skimage
from . import codec as c
from scripts.run_awg_v1 import manifest
P=pathlib.Path
Q=(4,8,16,32);R=(1,2,4)
def sha(b):return hashlib.sha256(b).hexdigest()
def writecsv(p,rows):
    with p.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    p=argparse.ArgumentParser();p.add_argument('--native',required=True);p.add_argument('--output',required=True);p.add_argument('--material',required=True);p.add_argument('--root',default='resources/textures/train/albedo');p.add_argument('--external-manifest');p.add_argument('--lock');p.add_argument('--limit',type=int);a=p.parse_args()
    out=P(a.output);out.mkdir(parents=True,exist_ok=False);rows=[];sources=[]
    if a.external_manifest:
        if not a.lock:raise ValueError('external test requires locked training selection')
        mp=P(a.external_manifest);entries=[dict(r,path=str((mp.parent/r['path']).resolve())) for r in csv.DictReader(mp.open()) if r['material']==a.material];assert len(entries)==8
        selected=json.loads(P(a.lock).read_text());split='test'
    else:
        entries=[dict(r,path=str(P(a.root)/r['path'])) for r in manifest(a.root) if r['material']==a.material and r['split']=='train'];assert len(entries)==12;selected=None;split='train'
    if a.limit:entries=entries[:a.limit]
    for i,entry in enumerate(entries):
        source=P(entry['path']);im=np.array(Image.open(source).convert('RGB'));h,w,_=im.shape
        assert h==w==1024
        name=entry['image_id'];srcsha=sha(source.read_bytes());rgbsha=sha(im.tobytes())
        sources.append(dict(split=split,image_id=name,material=a.material,width=w,height=h,source_sha256=srcsha,rgb_sha256=rgbsha,source_family=entry.get('source_family','unknown'),source_url=entry.get('source_url','')))
        folder=out/'samples'/name
        if i==0:folder.mkdir(parents=True);Image.fromarray(im).save(folder/'original.png')
        def record(method,blob,dt,decode,ext,q=0,ratio=0,counts=(0,0,0)):
            with tempfile.TemporaryDirectory() as d:
                path=P(d)/('stream'+ext);t=time.perf_counter();path.write_bytes(blob);enc=dt+(time.perf_counter()-t);actual=path.stat().st_size;t=time.perf_counter();buf=path.read_bytes();rec=decode(buf);dec=time.perf_counter()-t
                assert len(buf)==actual and sha(buf)==sha(blob)
                error=c.sse(im,rec);mse=error/im.size
                if i==0:(folder/(method+ext)).write_bytes(buf);Image.fromarray(rec).save(folder/(method+'.png'))
                rows.append(dict(split=split,image_id=name,material=a.material,method=method,q=q,ratio=ratio,bytes=actual,bpp=actual*8/(w*h),psnr_db=10*np.log10(255**2/mse) if mse else float('inf'),ssim=structural_similarity(im,rec,channel_axis=2,data_range=255),encode_ms=enc*1000,decode_ms=dec*1000,sse=error,bc7_tiles=counts[0],residual_tiles=counts[1],copy_tiles=counts[2],file_sha256=sha(buf),source_sha256=srcsha,rgb_sha256=rgbsha))
                return rec
        for mode,label in [('fast_plain','BC7_Fast'),('baseline','BC7_Full')]:
            t=time.perf_counter();bc=c.native_encode(im,a.native,mode);d=c.dds(bc,w,h);dt=time.perf_counter()-t;rec=record(label,d,dt,lambda b:c.bcdecode(b[148:],w,h),'.dds')
            if mode=='baseline':base=bc;basetime=dt;basedds=d;baserec=rec
        baseerr=c.sse(im,baserec)
        t=time.perf_counter();packed=c.zpack(basedds);dt=time.perf_counter()-t
        rec=record('BC7_Full_Zstd',packed,basetime+dt,lambda b:c.bcdecode(c.zunpack(b,len(basedds))[148:],w,h),'.zst');assert np.array_equal(rec,baserec)
        for wave in (False,True):
            for ratio in R:
                for q in ([selected[f'{wave}_{ratio}']] if selected else Q):
                    label=f'{"Wavelet" if wave else "Spatial"}_r{ratio}_q{q}';t=time.perf_counter();blob,counts=c.encode_hybrid(im,base,q=q,wave=wave,ratio=ratio);dt=time.perf_counter()-t;rec=record(label,blob,basetime+dt,c.decode,'.awg',q,ratio,counts)
                    assert c.sse(im,rec)<=baseerr*ratio and sum(counts)==1024
        print(split,name,'completed',flush=True)
        writecsv(out/'raw_metrics.csv',rows);writecsv(out/'dataset_manifest.csv',sources)
    (out/'environment.json').write_text(json.dumps(dict(platform=platform.platform(),cpu=platform.processor(),python=sys.version,numpy=np.__version__,skimage=skimage.__version__,native_sha256=sha(P(a.native).read_bytes()),git_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),codec_sha256=sha(P(c.__file__).read_bytes()),timing='one trial CPU wall time; includes native subprocess and native/Pillow cross-check, temporary serialization/write/read; excludes metric computation and output PNG; full baseline encode counted in hybrid and Zstd; not native-only timing',q_grid=Q,sse_ratios=R,threads='one process; external numerical library threads set in workflow',split=split),indent=2))
if __name__=='__main__':main()
