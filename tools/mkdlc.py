# DLC 한글화: dlc/dlc.N.ncch(복호화, 원래 ID) 의 RomFS mbb/팩을 번역 → 새 NCCH → makerom 으로 CIA
#  python -X utf8 tools/mkdlc.py [출력.cia]
import sys, os, json, glob, struct, hashlib, io, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import mkpatch, mkupdate, build, mbb2, export, nbf
from lz11 import comp_dec
B = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = B + '/dlc'
def al(x, a): return (x + a - 1) // a * a

def load():
    tr = mkpatch.load_tr()
    ins = {}
    for f in glob.glob(D + '/tr/in/d*.json'):
        for e in json.load(open(f, encoding='utf-8')): ins[str(e['i'])] = e['jp']
    for f in sorted(glob.glob(D + '/tr/out/d*.json')):
        for k, v in json.load(open(f, encoding='utf-8')).items(): tr[ins[k]] = v
    fx = D + '/tr/fix.json'
    if os.path.exists(fx): tr.update(json.load(open(fx, encoding='utf-8')))
    cmap = json.load(open(B + '/charmap.json', encoding='utf-8'))
    return tr, cmap

TM = None; stat = [0]
def patch_files(n, tr, cmap, miss):
    root = D + '/c%d/' % n; repl = {}; raws = {}
    def tm(b):
        t = mbb2.parse(b); ch = False
        for tb in t:
            x = mbb2.strings(tb)
            for i, s in enumerate(x):
                if s and not isinstance(s, tuple) and not all(v == 1 for v in s):
                    j = export.tok(s)
                    if j in tr:
                        try: x[i] = mkpatch.encode(tr[j], cmap); ch = True
                        except KeyError as e: miss.add(str(e))
                    else: miss.add(j)
        return mbb2.build(t) if ch else b
    for f in glob.glob(root + '**/*', recursive=True):
        if not os.path.isfile(f): continue
        rel = f[len(root):].replace('\\', '/'); d = open(f, 'rb').read()
        if rel.endswith('.mbb'):
            nb = tm(d)
            if nb != d: repl[rel] = nb
        elif rel.endswith('.cmp'):
            try: raw = comp_dec(d); ents, hdr = nbf.parse(raw)
            except Exception: continue
            c = 0
            for e in ents:
                if e[0].endswith('.tpc'):
                    nb, k = mkupdate.patch_tpc(e[1], TM); e[1] = nb; c += k; stat[0] += k
                if e[0].endswith('.mbb'):
                    nb = tm(e[1])
                    if nb != e[1]: e[1] = nb; c += 1
            if c: raws[rel] = nbf.build(ents, hdr)
    if raws: repl.update(mkpatch.batch_comp(raws))
    return repl

def rebuild(n, repl, outp):
    src = D + '/dlc.%d.ncch' % n; f = open(src, 'rb'); h = bytearray(f.read(0x200))
    rfo = struct.unpack_from('<I', h, 0x1b0)[0] * 0x200
    f.seek(0); pre = bytearray(f.read(rfo)); tmp = io.BytesIO()
    class W:
        def write(self, b): tmp.write(b)
    build.build_romfs(f, rfo, repl, W()); romfs = tmp.getvalue()
    struct.pack_into('<I', pre, 0x1b4, al(len(romfs), 0x200) // 0x200)
    pre[0x1e0:0x200] = hashlib.sha256(romfs[:0x200]).digest()
    total = al(rfo + len(romfs), 0x200); struct.pack_into('<I', pre, 0x104, total // 0x200)
    open(outp, 'wb').write(bytes(pre) + romfs + b'\0' * (total - rfo - len(romfs)))

def main(out):
    global TM
    tr, cmap = load(); miss = set(); args = []; TM = mkupdate.texmap()
    T = D + '/build'; os.makedirs(T, exist_ok=True)
    for n in range(7):
        p = T + '/dlc.%d.ncch' % n
        repl = patch_files(n, tr, cmap, miss) if n else {}
        print('content', n, 'files', len(repl))
        rebuild(n, repl, p); args += ['-i', '%s:%d:%d' % (p, n, n)]
    print('untranslated/unencodable', len(miss), 'textures', stat[0])
    json.dump(sorted(miss), open(D + '/miss2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    mk = B + '/ext_tools/bcd/bin/makerom.exe'
    subprocess.run([mk, '-f', 'cia', '-dlc', '-ignoresign', '-target', 'p', '-ver', '32', '-o', out] + args, check=True)
    import shutil; shutil.rmtree(T); print('built', out, os.path.getsize(out))

if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else D + '/dlc_ko.cia')
