#!/usr/bin/env python3
# Ensamblador 6502 del banco (misma sintaxis de etiquetas, directivas y expresiones que z80asm.py).
# Modos: #n  #<n  #>n  zp/abs  zp,x  abs,y  (zp),y  (zp,x)  (abs)  a
# Uso: asm6502.py fuente.asm salida.bin [salida.sym]   (salida = bytes de 'img_start' a 'img_end')
import sys, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from z80asm import Asm, AsmError, split_ops

# opcode por modo: imp acc imm zp zpx zpy abs absx absy ind indx indy rel
M = {}
def op(mn, **kw):
    M[mn] = kw
for mn, base in (('ora',0x00),('and',0x20),('eor',0x40),('adc',0x60),('sta',0x80),('lda',0xA0),('cmp',0xC0),('sbc',0xE0)):
    d = dict(indx=base+1, zp=base+5, imm=base+9, abs=base+13, indy=base+17, zpx=base+21, absy=base+25, absx=base+29)
    if mn == 'sta': del d['imm']
    op(mn, **d)
for mn, base in (('asl',0x00),('rol',0x20),('lsr',0x40),('ror',0x60)):
    op(mn, zp=base+6, acc=base+10, abs=base+14, zpx=base+22, absx=base+30)
op('inc', zp=0xE6, abs=0xEE, zpx=0xF6, absx=0xFE)
op('dec', zp=0xC6, abs=0xCE, zpx=0xD6, absx=0xDE)
op('bit', zp=0x24, abs=0x2C)
op('ldx', imm=0xA2, zp=0xA6, abs=0xAE, zpy=0xB6, absy=0xBE)
op('ldy', imm=0xA0, zp=0xA4, abs=0xAC, zpx=0xB4, absx=0xBC)
op('stx', zp=0x86, abs=0x8E, zpy=0x96)
op('sty', zp=0x84, abs=0x8C, zpx=0x94)
op('cpx', imm=0xE0, zp=0xE4, abs=0xEC)
op('cpy', imm=0xC0, zp=0xC4, abs=0xCC)
op('jmp', abs=0x4C, ind=0x6C)
op('jsr', abs=0x20)
for mn, o in (('bpl',0x10),('bmi',0x30),('bvc',0x50),('bvs',0x70),('bcc',0x90),('bcs',0xB0),('bne',0xD0),('beq',0xF0)):
    op(mn, rel=o)
for mn, o in (('brk',0x00),('php',0x08),('clc',0x18),('plp',0x28),('sec',0x38),('rti',0x40),('pha',0x48),('cli',0x58),
              ('rts',0x60),('pla',0x68),('sei',0x78),('dey',0x88),('txa',0x8A),('tya',0x98),('txs',0x9A),('tay',0xA8),
              ('tax',0xAA),('clv',0xB8),('tsx',0xBA),('iny',0xC8),('dex',0xCA),('cld',0xD8),('inx',0xE8),('nop',0xEA),('sed',0xF8)):
    op(mn, imp=o)
JLONG = {'beq': ('beq', 'bne'), 'bne': ('bne', 'beq'), 'bcs': ('bcs', 'bcc'), 'bcc': ('bcc', 'bcs'),
         'bmi': ('bmi', 'bpl'), 'bpl': ('bpl', 'bmi'), 'bvs': ('bvs', 'bvc'), 'bvc': ('bvc', 'bvs'),
         'jeq': ('beq', 'bne'), 'jne': ('bne', 'beq'), 'jcs': ('bcs', 'bcc'), 'jcc': ('bcc', 'bcs'),
         'jmi': ('bmi', 'bpl'), 'jpl': ('bpl', 'bmi'), 'jvs': ('bvs', 'bvc'), 'jvc': ('bvc', 'bvs')}
SIZE = dict(imp=1, acc=1, imm=2, zp=2, zpx=2, zpy=2, rel=2, indx=2, indy=2, abs=3, absx=3, absy=3, ind=3)


class Asm6502(Asm):
    def __init__(self):
        super().__init__()
        self.zpdec = {}      # línea -> ¿página cero? (decidido en la pasada 1)
        self.cur = None
        self.longb = set(); self.newfar = False

    def ev(self, e):
        e = e.strip()
        if e.startswith('<'): return super().ev(e[1:]) & 255
        if e.startswith('>'): return (super().ev(e[1:]) >> 8) & 255
        return super().ev(e)

    def known(self, e):
        # ¿se puede evaluar ya sin símbolos pendientes?
        sv = self.pass_
        try:
            self.pass_ = 2
            self.ev(e)
            return True
        except AsmError:
            return False
        finally:
            self.pass_ = sv

    def ins(self, mn, ops):
        if mn not in M and mn not in JLONG:
            raise AsmError('instrucción desconocida: ' + mn)
        modes = M.get(mn, {})
        if not ops:
            if 'imp' in modes: return self.emit(modes['imp'])
            if 'acc' in modes: return self.emit(modes['acc'])
            raise AsmError('falta operando')
        o = ops[0]
        if len(ops) == 1 and o.lower() == 'a' and 'acc' in modes:
            return self.emit(modes['acc'])
        if mn in JLONG:
            # salto condicional que el ensamblador alarga si no llega: b!cc +3; jmp destino
            t = self.ev(o); d = t - (self.pc + 2)
            if self.cur in self.longb:
                self.emit(M[JLONG[mn][1]]['rel'], 3)
                return self.emit(0x4C, t & 255, (t >> 8) & 255)
            if self.pass_ == 2 and not -128 <= d <= 127:
                self.longb.add(self.cur); self.newfar = True
            return self.emit(M[JLONG[mn][0]]['rel'], d & 255)
        if 'rel' in modes:
            t = self.ev(o); d = t - (self.pc + 2)
            if self.pass_ == 2 and not -128 <= d <= 127:
                raise AsmError('salto relativo lejos (%d)' % d)
            return self.emit(modes['rel'], d & 255)
        if o.startswith('#'):
            return self.emit(modes['imm'], self.ev(o[1:]) & 255)
        if len(ops) == 2 and ops[1].lower() == 'y' and o.startswith('(') and o.endswith(')'):
            v = self.ev(o[1:-1])
            if self.pass_ == 2 and v > 255: raise AsmError('(zp),y fuera de página cero')
            return self.emit(modes['indy'], v & 255)
        m = re.match(r'^\((.*),\s*x\)$', o, re.I)
        if m and len(ops) == 1:
            return self.emit(modes['indx'], self.ev(m.group(1)) & 255)
        if mn == 'jmp' and o.startswith('(') and o.endswith(')') and len(ops) == 1:
            v = self.ev(o[1:-1]); return self.emit(modes['ind'], v & 255, (v >> 8) & 255)
        ix = ops[1].lower() if len(ops) == 2 else ''
        key = self.cur
        if self.pass_ == 1:
            zp = self.known(o) and 0 <= self.ev(o) <= 255
            self.zpdec[key] = zp
        zp = self.zpdec.get(key, False)
        z, a = {'': ('zp', 'abs'), 'x': ('zpx', 'absx'), 'y': ('zpy', 'absy')}[ix]
        v = self.ev(o)
        if zp and z in modes:
            if self.pass_ == 2 and not 0 <= v <= 255: raise AsmError('página cero')
            return self.emit(modes[z], v)
        if a not in modes: raise AsmError('modo no válido para ' + mn)
        return self.emit(modes[a], v & 255, (v >> 8) & 255)

    def run(self, path):
        lines = self.load(path)
        p = 1
        while True:
            self.pass_ = p; self.pc = 0; self.glob = ''; self.cond = []; self.out = {}; self.newfar = False
            for i, (f, ln, l) in enumerate(lines):
                self.cur = i
                try:
                    w = l.strip().split(None, 1)
                    kw = w[0].lower() if w else ''
                    if kw == 'if':
                        self.cond.append(all(self.cond) and bool(self.ev(w[1]))); continue
                    if kw == 'else':
                        self.cond[-1] = (not self.cond[-1]) and all(self.cond[:-1]); continue
                    if kw == 'endif':
                        self.cond.pop(); continue
                    if not all(self.cond): continue
                    self.line(l)
                except AsmError as e:
                    if self.newfar and 'assert' in str(e): continue
                    raise SystemExit('%s:%d: %s\n  %s' % (f, ln, e, l))
                except Exception as e:
                    raise SystemExit('%s:%d: %r\n  %s' % (f, ln, e, l))
            if p == 1: p = 2; prev = dict(self.sym); continue
            if not self.newfar and self.sym == prev: break
            prev = dict(self.sym)


def assemble(src):
    a = Asm6502(); a.run(src); return a


if __name__ == '__main__':
    a = assemble(sys.argv[1])
    lo = a.sym['img_start']; hi = a.sym['img_end']
    img = bytearray(hi - lo)
    for ad, v in a.out.items():
        if lo <= ad < hi: img[ad - lo] = v
    open(sys.argv[2], 'wb').write(img)
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'w') as f:
            for k, v in sorted(a.sym.items(), key=lambda kv: kv[1]): f.write('%04X %s\n' % (v & 0xffff, k))
