#!/usr/bin/env python3
"""Genera datos, ensambla y corrige automáticamente los 'jr' fuera de alcance (los cambia por 'jp')."""
import os, re, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
os.chdir(ROOT)
for g in ('tools/uz_data.py', 'tools/uz_music.py'):
    r = subprocess.run([sys.executable, g], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
for _ in range(200):
    r = subprocess.run([sys.executable, 'tools/z80asm.py', 'src/main.asm', 'build/UNIDADZERO.ROM', 'build/uz.sym'],
                       capture_output=True, text=True)
    out = r.stdout + r.stderr
    m = re.search(r'^(\S+):(\d+): salto relativo lejos', out, re.M)
    if not m:
        print(out.strip())
        sys.exit(r.returncode)
    path, ln = m.group(1), int(m.group(2))
    lines = open(path, encoding='utf-8').read().split('\n')
    l = lines[ln - 1]
    if re.search(r'\bjr\b', l):
        lines[ln - 1] = re.sub(r'\bjr\b', 'jp', l, count=1)
    elif re.search(r'\bdjnz\b', l):
        m2 = re.match(r'^(\s*)(\S+:)?(\s*)djnz\s+(\S+)', l)
        ind = '        '
        lab = (m2.group(2) or '')
        lines[ln - 1] = (lab + ind[len(lab):] if lab else ind) + 'dec b\n' + ind + 'jp nz,' + m2.group(4)
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    print(f'jr -> jp en {path}:{ln}')
