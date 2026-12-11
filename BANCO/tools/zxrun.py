#!/usr/bin/env python3
"""Ejecuta zxemu con un guion que puede usar nombres de símbolos en 'poke' (poke 5 dbg_inv=1).
Uso: zxrun.py guion [wav] ; con --perf A B mide cuadros por vuelta entre A y B."""
import sys, subprocess, re, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sym = {l.split()[1]: int(l.split()[0], 16) for l in open(os.path.join(ROOT, 'build/uzzx.sym'))}
args = sys.argv[1:]
perf = None
if '--perf' in args:
    i = args.index('--perf'); perf = (int(args[i + 1]), int(args[i + 2])); del args[i:i + 3]
lines = []
for l in open(args[0]):
    m = re.match(r'poke\s+(\d+)\s+([A-Za-z_]\w*)(\+\d+)?=(\w+)', l)
    if m:
        a = sym[m.group(2).lower()] + (int(m.group(3)[1:]) if m.group(3) else 0)
        l = 'poke %s %x=%s\n' % (m.group(1), a, m.group(4))
    if perf and l.startswith('end'):
        continue
    lines.append(l)
if perf:
    lines += ['ram %d /tmp/zr_a.bin\n' % perf[0], 'ram %d /tmp/zr_b.bin\n' % perf[1], 'end %d\n' % perf[1]]
lines.sort(key=lambda l: int(l.split()[1]) if len(l.split()) > 1 and l.split()[1].isdigit() else 0)
open('/tmp/zr.txt', 'w').write(''.join(lines))
r = subprocess.run([os.path.join(ROOT, 'tools/zxemu'), os.path.join(ROOT, 'build/uzzx.sna'), '/tmp/zr.txt'] + args[1:],
                   capture_output=True, text=True)
if perf:
    def w(f, n):
        d = open(f, 'rb').read(); return d[sym[n]] + 256 * d[sym[n] + 1]
    t = w('/tmp/zr_b.bin', 'frame_cnt') - w('/tmp/zr_a.bin', 'frame_cnt')
    print('cuadros por vuelta: %.3f' % ((perf[1] - perf[0]) / (t / 2)))
else:
    print(r.stdout.strip())
