# 배포물 검사: 모든 2NBF 팩이 헤더의 정렬 단위를 지키는지, 원본과 항목 구성이 같은지 확인
#  python -X utf8 tools/verify_align.py <원본> <한글> ...  (.3ds / 복호화 .cia / .ncch 쌍)
import sys,os,struct,hashlib
sys.path.insert(0,os.path.dirname(__file__))
from multiprocessing import Pool
import build,nbf
from lz11 import comp_dec
A=lambda x:(x+63)//64*64
def ncchs(p):
    f=open(p,'rb');h=f.read(0x200)
    if h[0x100:0x104]==b'NCCH': return [0]
    if h[0x100:0x104]==b'NCSD': return [struct.unpack_from('<I',h,0x120)[0]*0x200]
    hs,_,_,cs,ts,tm=struct.unpack_from('<IHHIII',h);ot=A(A(A(hs)+cs)+ts);o=A(ot+tm);f.seek(ot);t=f.read(tm);r=[]
    for i in range(struct.unpack_from('>H',t,0x1de)[0]):
        s=struct.unpack_from('>Q',t,0xb04+0x30*i+8)[0];r.append(o);o+=s
    return r
def files(p,off):
    f=open(p,'rb');f.seek(off);h=f.read(0x200);ro=struct.unpack_from('<I',h,0x1b0)[0]*0x200
    if not ro: return {}
    iv,l3,v,meta=build.read_romfs_layout(f,off+ro);dp=build.dir_paths(meta,v)
    return {(dp[pa]+'/'+n).lstrip('/'):(p,off+ro+l3+v[9]+do,sz) for eo,pa,n,do,sz in build.iter_files(meta,v)}
def rd(t):
    f=open(t[0],'rb');f.seek(t[1]);return f.read(t[2])
def job(a):
    k,o,n=a;x,y=rd(o),rd(n)
    if x==y: return k,0,0,''
    if y[:4]!=b'COMP': return k,1,0,''
    r=comp_dec(y)
    if r[:4]!=b'2NBF': return k,1,0,''
    c,ho,al=struct.unpack_from('<III',r,4);e,h=nbf.parse(r);e0,h0=nbf.parse(comp_dec(x));err=''
    if h[:16]!=h0[:16] or [(i[0],i[2]) for i in e]!=[(i[0],i[2]) for i in e0]: err='항목 구성 다름'
    bad=sum((ho+struct.unpack_from('<I',r,16+i*0x8c+0x80)[0])%al!=0 for i in range(c))
    for i,j in zip(e,e0):
        if i[1]!=j[1] and not i[0].endswith(('.mbb','.tpc')): err+=' 예상 밖 변경 '+i[0]
        if i[0].endswith('.tpc') and len(i[1])!=len(j[1]): err+=' 텍스처 크기 변경 '+i[0]
    return k,1,bad,err
if __name__=='__main__':
    for o,n in zip(sys.argv[1::2],sys.argv[2::2]):
        co,cn=ncchs(o),ncchs(n);assert len(co)==len(cn) or len(co)==1,(co,cn)
        J=[]
        for a,b in zip(co,cn):
            x,y=files(o,a),files(n,b);assert x.keys()==y.keys();J+=[(k,x[k],y[k]) for k in x]
        with Pool(4) as p: R=p.map(job,J,16)
        print(os.path.basename(n),'파일',len(R),'변경',sum(r[1] for r in R),'어긋난 팩',sum(r[2]>0 for r in R),'오류',[r for r in R if r[3]][:5])
