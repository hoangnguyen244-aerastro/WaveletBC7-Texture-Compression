"""AWG1 pilot-compatible sparse hybrid codec; native BC7 input/output.
No GPU-memory reduction claim. Python 3.11+, NumPy, Pillow, libzstd.
"""
import ctypes as C, ctypes.util, io, struct, zlib, pathlib, subprocess, tempfile
import numpy as np
from PIL import Image
Z=C.CDLL(ctypes.util.find_library('zstd') or 'libzstd.so.1')
for name,types,ret in [('ZSTD_compressBound',[C.c_size_t],C.c_size_t),('ZSTD_compress',[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_int],C.c_size_t),('ZSTD_decompress',[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t],C.c_size_t),('ZSTD_isError',[C.c_size_t],C.c_uint)]:
    f=getattr(Z,name);f.argtypes=types;f.restype=ret
def zpack(b):
    dst=C.create_string_buffer(Z.ZSTD_compressBound(len(b)));n=Z.ZSTD_compress(dst,len(dst),b,len(b),3)
    if Z.ZSTD_isError(n):raise ValueError('zstd encode')
    return dst.raw[:n]
def zunpack(b,n):
    dst=C.create_string_buffer(n);k=Z.ZSTD_decompress(dst,n,b,len(b))
    if Z.ZSTD_isError(k) or k!=n:raise ValueError('zstd length or data error')
    return dst.raw
def dds(payload,w,h):
    if w%4 or h%4 or len(payload)!=w*h:raise ValueError('BC7 length')
    b=bytearray(148);b[:4]=b'DDS ';struct.pack_into('<7I',b,4,124,0x81007,h,w,len(payload),0,1);struct.pack_into('<3I',b,76,32,4,0x30315844);struct.pack_into('<I',b,108,0x1000);struct.pack_into('<5I',b,128,98,3,0,1,0)
    return bytes(b)+payload
def bcdecode(payload,w,h):
    with Image.open(io.BytesIO(dds(payload,w,h))) as im:return np.array(im.convert('RGB'))
def native_encode(img,exe,mode):
    h,w,_=img.shape
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d);img.tofile(p/'in.rgb')
        subprocess.run([str(pathlib.Path(exe).resolve()),str(p/'in.rgb'),str(w),str(h),mode,str(p/'out.blocks'),str(p/'out.rgb'),str(p/'stats.json'),'0','1'],check=True,capture_output=True)
        b=(p/'out.blocks').read_bytes();expected=np.fromfile(p/'out.rgb',dtype=np.uint8).reshape(img.shape)
        if not np.array_equal(bcdecode(b,w,h),expected):raise ValueError('native/Pillow disagreement')
    return b
def haar(a,inverse=False,levels=2):
    a=a.astype(np.int32).copy();n=a.shape[0];sizes=[n//2**i for i in range(levels)]
    for m in (sizes[::-1] if inverse else sizes):
        s=a[:m,:m,:].copy()
        if not inverse:
            x=s[:,::2,:];d=s[:,1::2,:]-x;s=np.concatenate([x+d//2,d],axis=1);x=s[::2,:,:];d=s[1::2,:,:]-x;s=np.concatenate([x+d//2,d],axis=0)
        else:
            x=s[:m//2,:,:]-s[m//2:,:,:]//2;u=np.empty_like(s);u[::2,:,:]=x;u[1::2,:,:]=x+s[m//2:,:,:];x=u[:,:m//2,:]-u[:,m//2:,:]//2;s[:,::2,:]=x;s[:,1::2,:]=x+u[:,m//2:,:]
        a[:m,:m,:]=s
    return a
H=struct.Struct('<4sHHBBBI');REC=struct.Struct('<BI')
def sse(a,b):return int(np.square(a.astype(np.int32)-b.astype(np.int32)).sum(dtype=np.int64))
def encode_hybrid(img,bc,tile=32,q=8,wave=True,ratio=1.0):
    h,w,_=img.shape
    if h%tile or w%tile or tile not in (16,32,64) or not 1<=q<=255 or ratio<1 or h*w>16777216:raise ValueError('dimensions/tile/q/ratio')
    blocks=np.frombuffer(bc,dtype=np.uint8).reshape(h//4,w//4,16);base=bcdecode(bc,w,h);out=np.empty_like(img);rec=[];counts=[0,0,0]
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            target=img[y:y+tile,x:x+tile];ref=out[y:y+tile,x-tile:x] if x else np.full_like(target,128);b=blocks[y//4:(y+tile)//4,x//4:(x+tile)//4].tobytes();recon=base[y:y+tile,x:x+tile];bound=sse(target,recon)*ratio;mode=0
            res=target.astype(np.int32)-ref.astype(np.int32);c=haar(res) if wave else res;quant=np.rint(c/q).astype('<i2');restored=haar(quant.astype(np.int32)*q,True) if wave else quant.astype(np.int32)*q;alt=np.clip(ref.astype(np.int32)+restored,0,255).astype(np.uint8);payload=zpack(quant.tobytes())
            if len(payload)<len(b) and sse(target,alt)<=bound:mode=1;b=payload;recon=alt
            if sse(target,ref)<=bound:mode=2;b=b'';recon=ref
            out[y:y+tile,x:x+tile]=recon;counts[mode]+=1;rec.append(REC.pack(mode,len(b))+b)
    return H.pack(b'AWG1',w,h,tile,q,int(wave),zlib.crc32(out.tobytes()))+b''.join(rec),counts
def decode(blob):
    magic,w,h,tile,q,wave,crc=H.unpack_from(blob);pos=H.size
    if magic!=b'AWG1' or tile not in (16,32,64) or not w or not h or w%tile or h%tile or w*h>16777216 or not q or wave not in (0,1):raise ValueError('bad header')
    out=np.empty((h,w,3),np.uint8)
    for y in range(0,h,tile):
        for x in range(0,w,tile):
            mode,n=REC.unpack_from(blob,pos);pos+=REC.size;b=blob[pos:pos+n];pos+=n
            if len(b)!=n:raise ValueError('truncated')
            ref=out[y:y+tile,x-tile:x] if x else np.full((tile,tile,3),128,np.uint8)
            if mode==0:recon=bcdecode(b,tile,tile)
            elif mode==1:
                c=np.frombuffer(zunpack(b,tile*tile*6),dtype='<i2').reshape(tile,tile,3).astype(np.int32)*q;r=haar(c,True) if wave else c;recon=np.clip(ref.astype(np.int32)+r,0,255).astype(np.uint8)
            elif mode==2 and n==0:recon=ref
            else:raise ValueError('bad mode')
            out[y:y+tile,x:x+tile]=recon
    if pos!=len(blob) or zlib.crc32(out.tobytes())!=crc:raise ValueError('length or reconstruction CRC mismatch')
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    e=sub.add_parser('encode');e.add_argument('input');e.add_argument('output');e.add_argument('--native',required=True);e.add_argument('--q',type=int,default=4);e.add_argument('--ratio',type=float,default=1);e.add_argument('--spatial',action='store_true')
    d=sub.add_parser('decode');d.add_argument('input');d.add_argument('output');a=p.parse_args()
    if a.cmd=='encode':
        im=np.array(Image.open(a.input).convert('RGB'));bc=native_encode(im,a.native,'baseline');b,counts=encode_hybrid(im,bc,q=a.q,wave=not a.spatial,ratio=a.ratio);pathlib.Path(a.output).write_bytes(b);print(len(b),counts)
    else:Image.fromarray(decode(pathlib.Path(a.input).read_bytes())).save(a.output)
