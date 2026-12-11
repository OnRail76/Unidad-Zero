#!/usr/bin/env python3
"""Reparte el tiempo medido por zxemu (profsave) entre las rutinas del archivo de símbolos."""
import sys, struct, bisect
prof = struct.unpack('<65536Q', open(sys.argv[1], 'rb').read())
syms = []
for l in open(sys.argv[2]):
    a, n = l.split()
    if '.' in n or n.isupper():
        continue
    syms.append((int(a, 16), n))
syms.sort()
addrs = [a for a, n in syms]
acc = {}
tot = sum(prof)
for pc, c in enumerate(prof):
    if c:
        i = bisect.bisect_right(addrs, pc) - 1
        n = syms[i][1] if i >= 0 else '?'
        acc[n] = acc.get(n, 0) + c
frames = float(sys.argv[3]) if len(sys.argv) > 3 else 1
for n, c in sorted(acc.items(), key=lambda x: -x[1])[:30]:
    print('%-18s %6.1f%%  %8.0f T/cuadro' % (n, 100 * c / tot, c / frames))
