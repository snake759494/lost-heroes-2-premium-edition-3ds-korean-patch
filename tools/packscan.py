# 에뮬레이터 메모리(FCRAM)에 올라온 2NBF 팩과 항목 주소 정렬 검사: python tools/packscan.py
import sys,os,struct,ctypes,ctypes.wintypes as W
sys.path.insert(0,os.path.dirname(__file__));import myproc
k=ctypes.WinDLL('kernel32')
class MBI(ctypes.Structure): _fields_=[('b',ctypes.c_uint64),('ab',ctypes.c_uint64),('ap',W.DWORD),('pi',W.DWORD),('s',ctypes.c_uint64),('st',W.DWORD),('p',W.DWORD),('t',W.DWORD),('x',W.DWORD)]
k.OpenProcess.restype=ctypes.c_void_p
k.VirtualQueryEx.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_size_t]
k.ReadProcessMemory.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
h=k.OpenProcess(0x410,False,myproc.mypids()[0]);a=0;seen=set()
while True:
    m=MBI()
    if not k.VirtualQueryEx(h,a,ctypes.byref(m),ctypes.sizeof(m)): break
    if m.st==0x1000 and m.s>=0x1000000 and not m.p&0x101:
        b=ctypes.create_string_buffer(m.s);n=ctypes.c_size_t()
        if k.ReadProcessMemory(h,m.b,b,m.s,ctypes.byref(n)):
            d=b.raw;p=d.find(b'2NBF')
            while p>=0:
                c,ho,al=struct.unpack_from('<III',d,p+4)
                if 0<c<3000 and al in(16,128) and p+ho<len(d):
                    bad=tot=0;nm=d[p+16:p+144].split(b'\0')[0].decode('ascii','replace')
                    for i in range(c):
                        q=p+16+i*0x8c
                        tot+=1;bad+=(ho+struct.unpack_from('<I',d,q+0x80)[0])%al!=0   # 팩 시작은 게스트 메모리에서 128 정렬(호스트 주소는 +64)
                    key=(nm,c,bad)
                    if key not in seen: seen.add(key);print('region %x'%m.s,'pack@%%128=%d'%(p%128),'align',al,'items',c,'misaligned',bad,nm)
                p=d.find(b'2NBF',p+4)
    a=m.b+m.s
