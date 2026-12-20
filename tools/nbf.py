import struct
def parse(d):
    assert d[:4]==b'2NBF'
    n,ho,x=struct.unpack_from('<III',d,4)
    ents=[]
    for i in range(n):
        p=0x10+i*0x8c
        name=d[p:p+0x80].split(b'\0')[0].decode()
        a,b,c=struct.unpack_from('<III',d,p+0x80)
        ents.append([name,d[ho+a:ho+a+c],b])
    return ents,d[:ho]
def build(ents,hdr):
    # 헤더 0x0C = 항목 정렬 단위(16 또는 128). 128 팩을 16으로 맞추면 텍스처 주소가 어긋나 실기 GPU가 멈춤(에뮬레이터는 멀쩡함)
    h=bytearray(hdr);al=struct.unpack_from('<I',h,12)[0];body=bytearray()
    assert al in (16,128) and len(hdr)%al==0,(al,len(hdr))
    for i,(name,data,b) in enumerate(ents):
        p=0x10+i*0x8c
        struct.pack_into('<III',h,p+0x80,len(body),b,len(data))
        body+=data;body+=b'\0'*((-len(body))%al)
    return bytes(h)+bytes(body)
