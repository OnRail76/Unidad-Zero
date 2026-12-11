#!/usr/bin/env python3
"""Banco CPC: genera datos, ensambla Unidad Zero CPC (corrigiendo 'jr' lejanos) y crea SNA y DSK."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
os.chdir(ROOT)
sys.path.insert(0, HERE)
os.makedirs('build', exist_ok=True)
for g in ('tools/uz_data.py', 'tools/uz_music.py', 'tools/uz_data_cpc.py'):
    r = subprocess.run([sys.executable, g], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
from z80asm import Asm, AsmError
ORACLE = int(os.environ.get('UZ_ORACLE', '0'))
open('src/cpc_cfg.inc', 'w').write('ORACLE equ %d\n' % ORACLE)


def assemble():
    for _ in range(300):
        try:
            a = Asm(); a.run('src/cpc/cpc_main.asm')
            return a
        except SystemExit as e:
            m = re.search(r'^(\S+):(\d+): salto relativo lejos', str(e), re.M)
            if not m:
                raise
            path, ln = m.group(1), int(m.group(2))
            lines = open(path, encoding='utf-8').read().split('\n')
            l = lines[ln - 1]
            if re.search(r'\bjr\b', l):
                lines[ln - 1] = re.sub(r'\bjr\b', 'jp', l, count=1)
            else:
                m2 = re.match(r'^(\s*)(\S+:)?(\s*)djnz\s+(\S+)', l)
                ind = '        '
                lab = (m2.group(2) or '')
                lines[ln - 1] = (lab + ind[len(lab):] if lab else ind) + 'dec b\n' + ind + 'jp nz,' + m2.group(4)
            open(path, 'w', encoding='utf-8').write('\n'.join(lines))
            print(f'jr -> jp en {path}:{ln}')
    raise SystemExit('demasiadas correcciones')


def sna(mem, pc, path, ext=b''):
    h = bytearray(256)
    h[0:8] = b'MV - SNA'
    h[0x10] = 1
    h[0x23] = pc & 255; h[0x24] = pc >> 8
    h[0x21] = 0xF0; h[0x22] = 0xBF
    h[0x25] = 1
    crtc = [63, 40, 46, 0x8E, 38, 0, 25, 30, 0, 7, 0, 0, 0x30, 0, 0, 0, 0, 0]
    h[0x43:0x43 + 18] = bytes(crtc)
    h[0x40] = 0x8C | 1
    h[0x41] = 0xC4
    h[0x6B] = 128 if ext else 64
    open(path, 'wb').write(bytes(h) + bytes(mem) + bytes(ext))


if __name__ == '__main__':
    a = assemble()
    S = a.sym
    lo, hi = 0x40, S['code_end']
    mem = bytearray(65536)
    for ad, v in a.out.items():
        mem[ad] = v
    with open('build/uzcpc.sym', 'w') as f:
        for k, v in sorted(S.items(), key=lambda kv: kv[1]):
            f.write('%04X %s\n' % (v & 0xffff, k))
    # banco 5: música
    b5 = Asm(); b5.run('src/cpc_bank5.asm')
    bank = {4: bytearray(16384), 5: bytearray(16384), 6: bytearray(16384), 7: bytearray(16384)}
    for ad, v in b5.out.items():
        bank[5][ad - 0x4000] = v
    for k in (6, 7):
        d = open(f'build/cpc_b{k}.bin', 'rb').read()
        bank[k][:len(d)] = d
    # el ensamblado pone el banco 4 en 4000h-7FFFh de la imagen: va al banco 4
    bank[4][:] = mem[0x4000:0x8000]
    base = bytearray(mem)
    base[0x4000:0x8000] = bytes(16384)
    ext = bytes(bank[4] + bank[5] + bank[6] + bank[7])
    open('build/uzcpc.bin', 'wb').write(bytes(mem[lo:hi]))
    if ORACLE:
        sna(base, S['entry'], 'build/oracle%d.sna' % ORACLE, ext)
        open('src/cpc_cfg.inc', 'w').write('ORACLE equ 0\n')
        sys.exit(0)
    sna(base, S['entry'], 'build/UNIDADZERO_CPC.sna', ext)
    from mkdsk import make_dsk
    files = [('UZ', 'BIN', bytes(mem[lo:hi]), lo, S['loader'])]
    for k in (4, 5, 6, 7):
        used = {4: S['bank4_data_end'] - 0x4000, 5: max(b5.out) - 0x3FFF, 6: len(open('build/cpc_b6.bin','rb').read()), 7: len(open('build/cpc_b7.bin','rb').read())}[k]
        files.append(('UZBK', str(k), bytes(bank[k][:max(1, used)]), 0x4000, 0))
    make_dsk(files, 'build/UNIDADZERO_CPC.dsk')
    print('CPC 6128: código %04X-%04X (%d bytes, libre hasta 3E00h: %d); banco 4: datos %04X-%04X, RAM %04X-%04X, WORK %04X (libre: %d); música %d bytes' % (
        lo, hi, hi - lo, 0x3E00 - hi, 0x4000, S['bank4_data_end'], S['ram_start'], S['cpc_ram_end'], S['work'], S['work'] - S['cpc_ram_end'], max(b5.out) - 0x3FFF))
