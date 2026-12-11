#!/usr/bin/env python3
"""Unidad Zero C64: datos, núcleo traducido, ensamblado; PRG y D64.
Salida: build/UNIDADZERO_C64.prg, build/UNIDADZERO_C64.d64, build/uzc64.sym."""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import asm6502
import c64core


def pf_rows():
    """Copia del área de juego fila a fila (pantalla y color), desenrollada por filas."""
    o = ['; generado por tools/c64make.py: área de juego entera (frame_buf -> pantalla y RAM de color)']
    for r in range(18):
        o += ['        ldx #31',
              f'.r{r}:   lda frame_buf+{r * 32},x',
              f'        sta PF_SCR+{r * 40},x',
              f'        beq .z{r}                ; cielo: el color no importa',
              '        tay',
              '        lda tcol,y',
              f'        sta PF_COL+{r * 40},x',
              f'.z{r}:   dex',
              f'        bpl .r{r}']
    open(os.path.join(ROOT, 'src/c64/pf_rows.inc'), 'w').write('\n'.join(o) + '\n')


def cfg(extra=''):
    open(os.path.join(ROOT, 'src/c64_cfg.inc'), 'w').write('; generado por tools/c64make.py\n' + extra)


def build(cfg_extra='', out='build/UNIDADZERO_C64.prg', sym='build/uzc64.sym', d64=True):
    subprocess.run([sys.executable, os.path.join(HERE, 'uz_data_c64.py')], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, os.path.join(HERE, 'uz_sid.py')], check=True, stdout=subprocess.DEVNULL)
    c64core.translate('build/c64core.s65', extra=True)
    pf_rows()
    cfg(cfg_extra)
    a = asm6502.assemble(os.path.join(ROOT, 'src/c64/c64_main.s65'))
    S = a.sym
    lo, hi = S['img_start'], S['img_end']
    img = bytearray(hi - lo)
    for ad, v in a.out.items():
        if lo <= ad < hi: img[ad - lo] = v
    open(os.path.join(ROOT, out), 'wb').write(img)
    with open(os.path.join(ROOT, sym), 'w') as f:
        for k, v in sorted(S.items(), key=lambda kv: kv[1]):
            f.write('%04X %s\n' % (v & 0xffff, k))
    if d64:
        import mkd64
        mkd64.make_d64([('UNIDAD ZERO', bytes(img))], os.path.join(ROOT, 'build/UNIDADZERO_C64.d64'), 'UNIDAD ZERO', 'TW 26')
    cfg()
    return S, len(img)


if __name__ == '__main__':
    S, n = build()
    print('C64: PRG %d bytes (0801-%04X), RAM %04X-%04X, núcleo y capa hasta %04X' %
          (n, S['img_end'], S['ram_start'], S['c64_ram_end'], S['code_end']))
