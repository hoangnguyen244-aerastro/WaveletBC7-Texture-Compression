"""Deterministic Poly Haven CC0 RGB albedo cohort. No quality metrics used in selection."""
import argparse,csv,hashlib,io,json,pathlib,re,urllib.request,urllib.error,time,urllib.parse,zipfile
import numpy as np
from PIL import Image
P=pathlib.Path
UA='WaveletBC7-Thesis-Research/1.0 (academic benchmark; Powered by Poly Haven)'
GROUPS={'brick':r'\bbrick[s]?\b','fabric':r'\b(fabric|cloth|textile|carpet|leather)\b','metal':r'\b(metal|steel|iron|copper|aluminium|aluminum)\b','organic':r'\b(grass|leaves|foliage|moss|forest|mud|soil|ground)\b','stone':r'\b(stone|rock|gravel|granite|marble|slate|concrete)\b','wood':r'\b(wood|wooden|plank[s]?|timber|parquet)\b'}
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'*/*'}),timeout=60) as r:return r.read()
        except (urllib.error.URLError,TimeoutError):
            if attempt==2:raise
            time.sleep(2**attempt)
def sha(b):return hashlib.sha256(b).hexdigest()
def signature(im):
    x=np.asarray(im.convert('L').resize((9,8),Image.Resampling.LANCZOS));return (x[:,1:]>x[:,:-1]).reshape(-1)
def ambient_candidates(group):
    # Second CC0 source used only when the Poly Haven metadata/geometry gate
    # cannot supply eight assets. No quality or compression metric is consulted.
    query={'brick':'brick','fabric':'fabric','metal':'metal','organic':'ground','stone':'stone','wood':'wood'}[group]
    url='https://ambientcg.com/api/v2/full_json?'+urllib.parse.urlencode(dict(type='Material',q=query,limit=250,sort='Alphabet',include='downloadData,displayData,tagData'))
    response=json.loads(get(url));assets=response.get('foundAssets',response.get('assets',[]))
    if isinstance(assets,dict):assets=list(assets.values())
    assets=[v for v in assets if isinstance(v,dict) and v.get('assetId')]
    assets.sort(key=lambda v:sha(('AWG4-20261207:ambientCG:'+v['assetId']).encode()))
    # Require explicit material identity in asset name or id, not incidental tags.
    for v in assets:
        k=v['assetId'];name=re.sub(r'([a-z])([A-Z])',r'\1 \2',k);name=re.sub(r'([A-Za-z])([0-9])',r'\1 \2',name)
        if re.search(GROUPS[group],' '.join((name,str(v.get('displayName','')))).lower()):yield k,v
def ambient_diffuse(k,v):
    # Direct zip URLs are derived from published download records, not guessed assets.
    folders=v.get('downloadFolders',{})
    downloads=[]
    for folder in folders.values():
        for category in folder.get('downloadFiletypeCategories',{}).values():
            downloads.extend(category.get('downloads',[]))
    for res in ('1K','2K','4K'):
        matches=[]
        for d in downloads:
            name=str(d.get('fileName',d.get('filename','')))
            url=d.get('downloadLink',d.get('rawLink',''))
            if url and (res+'-JPG') in (name+' '+url).upper() and '.zip' in (name+' '+url).lower():matches.append((name,url))
        # The API documents the id and downloadable zip convention. Try canonical
        # download endpoint only for a catalogued asset when records omit filename.
        if not matches:matches=[('', 'https://ambientcg.com/get?file='+urllib.parse.quote(k+'_'+res+'-JPG.zip'))]
        try:b=get(matches[0][1])
        except (urllib.error.URLError,TimeoutError):continue
        try:
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                options=sorted(x for x in z.namelist() if re.search(r'_(color|albedo|diffuse|basecolor)\.(jpg|jpeg|png)
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--old-root',default='resources/textures/train/albedo');a=p.parse_args()
    out=P(a.output);out.mkdir(parents=True,exist_ok=False);assets=json.loads(get('https://api.polyhaven.com/assets?t=textures'));(out/'api_assets.json').write_text(json.dumps(assets,indent=2))
    assets=assets.get('assets',assets);print('catalog entries',len(assets),flush=True)
    old=list(P(a.old_root).glob('*.png'));assert len(old)==120
    hashes=set();signatures=[]
    for f in old:
        with Image.open(f) as im: hashes.add(sha(im.convert('RGB').tobytes()));signatures.append(signature(im))
    rows=[];used=set();rejected=[]
    for group,pattern in GROUPS.items():
        candidates=[(k,v) for k,v in assets.items() if isinstance(v,dict) and str(v.get('type',1)).lower() in ('1','texture','textures') and re.search(pattern,' '.join([k.replace('_',' '),str(v.get('name','')),str(v.get('category','')),str(v.get('categories',''))]).lower())]
        candidates.sort(key=lambda kv:sha(('AWG4-20261207:'+kv[0]).encode()));print(group,'candidate count',len(candidates),flush=True)
        count=0
        for k,v in candidates:
            if k in used:continue
            files=json.loads(get('https://api.polyhaven.com/files/'+k))
            files=files.get('files',files)
            maps={re.sub(r'[^a-z0-9]','',key.lower()):value for key,value in files.items()}
            diff=next((maps[x] for x in ('diff','diffuse','albedo','basecolor','color','col') if x in maps and isinstance(maps[x],dict)),{})
            # Rectangular diffuse textures are common. Use a central 1024-square
            # crop without resizing, preferring the smallest sufficiently large source.
            # No test quality measurements have been made before this loader correction.
            info=None;im=None
            for resolution in ('1k','2k','4k'):
                formats=next((value for key,value in diff.items() if key.lower()==resolution and isinstance(value,dict)),{})
                formats={key.lower():value for key,value in formats.items()}
                candidate=next((formats[x] for x in ('png','jpg','jpeg') if x in formats),None)
                if not candidate or not candidate.get('url'):continue
                b=get(candidate['url'])
                if candidate.get('md5') and hashlib.md5(b).hexdigest()!=candidate['md5']:raise ValueError('download checksum mismatch: '+k)
                with Image.open(io.BytesIO(b)) as source:
                    w,h=source.size
                    if min(w,h)<1024:continue
                    l=(w-1024)//2;t=(h-1024)//2
                    im=source.convert('RGB').crop((l,t,l+1024,t+1024));info=candidate
                break
            if info is None:
                rejected.append([k,'no sufficiently large diffuse png/jpeg',list(files.keys())]);continue
            if im is not None:
                rgb=np.asarray(im);rgbsha=sha(rgb.tobytes());sig=signature(im)
                if rgbsha in hashes or any(np.count_nonzero(sig!=s)<=6 for s in signatures):rejected.append([k,'exact/dHash screening']);continue
                if np.all(rgb[:,:,0]==rgb[:,:,1]) and np.all(rgb[:,:,1]==rgb[:,:,2]):rejected.append([k,'grayscale']);continue
                target=out/(group+'_'+k+'.png');im.save(target)
            hashes.add(rgbsha);signatures.append(sig);used.add(k);count+=1
            rows.append(dict(split='test',image_id='ph_'+k,material=group,path=target.name,source_family='PolyHaven:'+k,source_url=info['url'],asset_page='https://polyhaven.com/a/'+k,license='CC0',download_sha256=sha(b),rgb_sha256=rgbsha,source_sha256=sha(target.read_bytes()),authors=json.dumps(v.get('authors',{})),source_width=w,source_height=h,crop_left=l,crop_top=t,source_resolution=resolution))
            print('accepted',group,k,w,h,'center crop',l,t,flush=True)
            if count==8:break
        if count<8:
            print('ambientCG fallback',group,'missing',8-count,flush=True)
            for k,v in ambient_candidates(group):
                key='ambientCG:'+k
                if key in used:continue
                value=ambient_diffuse(k,v)
                if value is None:rejected.append([key,'no suitable diffuse zip']);continue
                im,b,url,w,h,l,t,resolution=value;rgb=np.asarray(im);rgbsha=sha(rgb.tobytes());sig=signature(im)
                if rgbsha in hashes or any(np.count_nonzero(sig!=s)<=6 for s in signatures):rejected.append([key,'exact/dHash screening']);continue
                if np.all(rgb[:,:,0]==rgb[:,:,1]) and np.all(rgb[:,:,1]==rgb[:,:,2]):rejected.append([key,'grayscale']);continue
                target=out/(group+'_acg_'+k+'.png');im.save(target)
                hashes.add(rgbsha);signatures.append(sig);used.add(key);count+=1
                rows.append(dict(split='test',image_id='acg_'+k,material=group,path=target.name,source_family=key,source_url=url,asset_page='https://ambientcg.com/a/'+k,license='CC0',download_sha256=sha(b),rgb_sha256=rgbsha,source_sha256=sha(target.read_bytes()),authors='ambientCG catalog',source_width=w,source_height=h,crop_left=l,crop_top=t,source_resolution=resolution))
                print('accepted ambientCG',group,k,w,h,'center crop',l,t,flush=True)
                if count==8:break
        if count!=8:
            (out/'rejected.json').write_text(json.dumps(rejected,indent=2));print(json.dumps(rejected[-30:]),flush=True)
            raise ValueError(f'{group}: only {count} eligible assets; no silent substitution')
    assert len(rows)==48
    with (out/'manifest.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'screening.json').write_text(json.dumps(dict(old_images=120,external_images=len(rows),rejected=rejected,policy='center crop 1024x1024 without resizing; select smallest sufficient 1k/2k/4k diffuse map; exact RGB SHA256 and 64-bit luminance dHash Hamming <=6 screened; not proof of no shared source families',credit='Powered by Poly Haven; ambientCG.com; assets CC0'),indent=2))
if __name__=='__main__':main()
,x,re.I))
                if not options:continue
                with Image.open(io.BytesIO(z.read(options[0]))) as src:
                    w,h=src.size
                    if min(w,h)<1024:continue
                    l=(w-1024)//2;t=(h-1024)//2
                    return src.convert('RGB').crop((l,t,l+1024,t+1024)),b,matches[0][1],w,h,l,t,res
        except (zipfile.BadZipFile,OSError):continue
    return None
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--old-root',default='resources/textures/train/albedo');a=p.parse_args()
    out=P(a.output);out.mkdir(parents=True,exist_ok=False);assets=json.loads(get('https://api.polyhaven.com/assets?t=textures'));(out/'api_assets.json').write_text(json.dumps(assets,indent=2))
    assets=assets.get('assets',assets);print('catalog entries',len(assets),flush=True)
    old=list(P(a.old_root).glob('*.png'));assert len(old)==120
    hashes=set();signatures=[]
    for f in old:
        with Image.open(f) as im: hashes.add(sha(im.convert('RGB').tobytes()));signatures.append(signature(im))
    rows=[];used=set();rejected=[]
    for group,pattern in GROUPS.items():
        candidates=[(k,v) for k,v in assets.items() if isinstance(v,dict) and str(v.get('type',1)).lower() in ('1','texture','textures') and re.search(pattern,' '.join([k.replace('_',' '),str(v.get('name','')),str(v.get('category','')),str(v.get('categories','')),str(v.get('tags',''))]).lower())]
        candidates.sort(key=lambda kv:sha(('AWG4-20261207:'+kv[0]).encode()));print(group,'candidate count',len(candidates),flush=True)
        count=0
        for k,v in candidates:
            if k in used:continue
            files=json.loads(get('https://api.polyhaven.com/files/'+k))
            files=files.get('files',files)
            maps={re.sub(r'[^a-z0-9]','',key.lower()):value for key,value in files.items()}
            diff=next((maps[x] for x in ('diff','diffuse','albedo','basecolor','color','col') if x in maps and isinstance(maps[x],dict)),{})
            # Rectangular diffuse textures are common. Use a central 1024-square
            # crop without resizing, preferring the smallest sufficiently large source.
            # No test quality measurements have been made before this loader correction.
            info=None;im=None
            for resolution in ('1k','2k','4k'):
                formats=next((value for key,value in diff.items() if key.lower()==resolution and isinstance(value,dict)),{})
                formats={key.lower():value for key,value in formats.items()}
                candidate=next((formats[x] for x in ('png','jpg','jpeg') if x in formats),None)
                if not candidate or not candidate.get('url'):continue
                b=get(candidate['url'])
                if candidate.get('md5') and hashlib.md5(b).hexdigest()!=candidate['md5']:raise ValueError('download checksum mismatch: '+k)
                with Image.open(io.BytesIO(b)) as source:
                    w,h=source.size
                    if min(w,h)<1024:continue
                    l=(w-1024)//2;t=(h-1024)//2
                    im=source.convert('RGB').crop((l,t,l+1024,t+1024));info=candidate
                break
            if info is None:
                rejected.append([k,'no sufficiently large diffuse png/jpeg',list(files.keys())]);continue
            if im is not None:
                rgb=np.asarray(im);rgbsha=sha(rgb.tobytes());sig=signature(im)
                if rgbsha in hashes or any(np.count_nonzero(sig!=s)<=6 for s in signatures):rejected.append([k,'exact/dHash screening']);continue
                if np.all(rgb[:,:,0]==rgb[:,:,1]) and np.all(rgb[:,:,1]==rgb[:,:,2]):rejected.append([k,'grayscale']);continue
                target=out/(group+'_'+k+'.png');im.save(target)
            hashes.add(rgbsha);signatures.append(sig);used.add(k);count+=1
            rows.append(dict(split='test',image_id='ph_'+k,material=group,path=target.name,source_family='PolyHaven:'+k,source_url=info['url'],asset_page='https://polyhaven.com/a/'+k,license='CC0',download_sha256=sha(b),rgb_sha256=rgbsha,source_sha256=sha(target.read_bytes()),authors=json.dumps(v.get('authors',{})),source_width=w,source_height=h,crop_left=l,crop_top=t,source_resolution=resolution))
            print('accepted',group,k,w,h,'center crop',l,t,flush=True)
            if count==8:break
        if count!=8:
            (out/'rejected.json').write_text(json.dumps(rejected,indent=2));print(json.dumps(rejected[-30:]),flush=True)
            raise ValueError(f'{group}: only {count} eligible assets; no silent substitution')
    assert len(rows)==48
    with (out/'manifest.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (out/'screening.json').write_text(json.dumps(dict(old_images=120,external_images=len(rows),rejected=rejected,policy='center crop 1024x1024 without resizing; select smallest sufficient 1k/2k/4k diffuse map; exact RGB SHA256 and 64-bit luminance dHash Hamming <=6 screened; not proof of no shared source families',credit='Powered by Poly Haven; assets CC0'),indent=2))
if __name__=='__main__':main()
