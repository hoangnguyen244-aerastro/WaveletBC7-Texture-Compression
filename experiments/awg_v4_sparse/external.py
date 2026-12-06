"""Deterministic Poly Haven CC0 RGB albedo cohort. No quality metrics used in selection."""
import argparse,csv,hashlib,io,json,pathlib,re,urllib.request
import numpy as np
from PIL import Image
P=pathlib.Path
UA='WaveletBC7-Thesis-Research/1.0 (academic benchmark; Powered by Poly Haven)'
GROUPS={'brick':r'\bbrick[s]?\b','fabric':r'\b(fabric|cloth|textile|carpet|leather)\b','metal':r'\b(metal|steel|iron|copper|aluminium|aluminum)\b','organic':r'\b(grass|leaves|foliage|moss|forest|mud|soil|ground)\b','stone':r'\b(stone|rock|gravel|granite|marble|slate|concrete)\b','wood':r'\b(wood|wooden|plank[s]?|timber|parquet)\b'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60) as r:return r.read()
def sha(b):return hashlib.sha256(b).hexdigest()
def signature(im):
    x=np.asarray(im.convert('L').resize((9,8),Image.Resampling.LANCZOS));return (x[:,1:]>x[:,:-1]).reshape(-1)
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--old-root',default='resources/textures/train/albedo');a=p.parse_args()
    out=P(a.output);out.mkdir(parents=True,exist_ok=False);assets=json.loads(get('https://api.polyhaven.com/assets?t=textures'));(out/'api_assets.json').write_text(json.dumps(assets,indent=2))
    old=list(P(a.old_root).glob('*.png'));assert len(old)==120
    hashes=set();signatures=[]
    for f in old:
        with Image.open(f) as im: hashes.add(sha(im.convert('RGB').tobytes()));signatures.append(signature(im))
    rows=[];used=set();rejected=[]
    for group,pattern in GROUPS.items():
        candidates=[(k,v) for k,v in assets.items() if isinstance(v,dict) and v.get('type',1)==1 and re.search(pattern,' '.join([k.replace('_',' '),str(v.get('name','')),str(v.get('category','')),str(v.get('categories','')),str(v.get('tags',''))]).lower())]
        candidates.sort(key=lambda kv:sha(('AWG4-20261207:'+kv[0]).encode()))
        count=0
        for k,v in candidates:
            if k in used:continue
            files=json.loads(get('https://api.polyhaven.com/files/'+k));diff=next((files[x] for x in ('diff','diffuse','albedo','basecolor','base_color','color') if x in files),{});formats=diff.get('1k',{})
            info=next((formats[x] for x in ('png','jpg','jpeg') if x in formats),None)
            if not info or not info.get('url'):continue
            b=get(info['url'])
            if info.get('md5') and hashlib.md5(b).hexdigest()!=info['md5']:raise ValueError('download checksum mismatch: '+k)
            with Image.open(io.BytesIO(b)) as im:
                im=im.convert('RGB')
                if im.size!=(1024,1024):rejected.append([k,'shape']);continue
                rgb=np.asarray(im);rgbsha=sha(rgb.tobytes());sig=signature(im)
                if rgbsha in hashes or any(np.count_nonzero(sig!=s)<=6 for s in signatures):rejected.append([k,'exact/dHash screening']);continue
                if np.all(rgb[:,:,0]==rgb[:,:,1]) and np.all(rgb[:,:,1]==rgb[:,:,2]):rejected.append([k,'grayscale']);continue
                target=out/(group+'_'+k+'.png');im.save(target)
            hashes.add(rgbsha);signatures.append(sig);used.add(k);count+=1
            rows.append(dict(split='test',image_id='ph_'+k,material=group,path=target.name,source_family='PolyHaven:'+k,source_url=info['url'],asset_page='https://polyhaven.com/a/'+k,license='CC0',download_sha256=sha(b),rgb_sha256=rgbsha,source_sha256=sha(target.read_bytes()),authors=json.dumps(v.get('authors',{}))))
            if count==8:break
        if count!=8:raise ValueError(f'{group}: only {count} eligible assets; no silent substitution')
    assert len(rows)==48
    with (out/'manifest.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'screening.json').write_text(json.dumps(dict(old_images=120,external_images=len(rows),rejected=rejected,policy='exact RGB SHA256 and 64-bit luminance dHash Hamming <=6 screened; not proof of no shared source families',credit='Powered by Poly Haven; assets CC0'),indent=2))
if __name__=='__main__':main()
