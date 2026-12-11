#!/usr/bin/env python3
"""Traductor de Z80 a 6502 del banco (para llevar el núcleo común a C64 y otras máquinas 6502).

Los registros del Z80 viven en página cero (_c/_b, _e/_d, _l/_h, _ixl/_ixh, _iyl/_iyh: cada par es un
puntero válido para (zp),y); A es el acumulador del 6502. X e Y son del traductor.

Banderas: Z y S van en Z y N del 6502. El acarreo va en C con su sentido registrado en cada punto:
'n' (igual que en el Z80), 'i' (invertido: tras cp/sub/sbc, el 6502 deja C = no préstamo),
'0'/'1' (conocido). Un análisis de vida (A, Z, S, C) sobre el grafo de control decide cuándo hay que
guardar A o las banderas que una traducción pisa y el Z80 no; y cuándo hay que poner C en su sentido
normal (antes de un salto a una etiqueta, de un ret o de un push af).

Uso: z80to6502.py salida.s65 defs.inc,... fuente.asm [fuente2.asm ...]
     (defs: ficheros con 'equ' para evaluar los if/else/endif del fuente)
Rutinas a mano: una línea ';@mano nombre' en un fichero de sustituciones (--mano f.s65) quita la
rutina 'nombre' (hasta la siguiente etiqueta global) de la traducción.
"""
import re, sys, os

REG8 = {'b': '_b', 'c': '_c', 'd': '_d', 'e': '_e', 'h': '_h', 'l': '_l',
        'ixh': '_ixh', 'ixl': '_ixl', 'iyh': '_iyh', 'iyl': '_iyl'}
PAIR = {'bc': ('_c', '_b'), 'de': ('_e', '_d'), 'hl': ('_l', '_h'), 'ix': ('_ixl', '_ixh'), 'iy': ('_iyl', '_iyh')}
COND = {'z', 'nz', 'c', 'nc', 'm', 'p'}
FLAGS = {'Z', 'S', 'C'}
ALL = {'A', 'Z', 'S', 'C'}


class TErr(Exception):
    pass


def strip_comment(l):
    q = None
    for i, ch in enumerate(l):
        if q:
            if ch == q: q = None
            continue
        if ch in '"\'':
            if ch == "'" and l[i + 1:].find("'") < 0: continue
            q = ch; continue
        if ch == ';': return l[:i], l[i:]
    return l, ''


def split_ops(s):
    out = []; cur = ''; depth = 0; q = None
    for ch in s:
        if q:
            cur += ch
            if ch == q: q = None
            continue
        if ch in '"\'': q = ch; cur += ch; continue
        if ch == '(': depth += 1
        if ch == ')': depth -= 1
        if ch == ',' and depth == 0: out.append(cur.strip()); cur = ''; continue
        cur += ch
    if cur.strip(): out.append(cur.strip())
    return out


# ------------------------------------------------------------------ operandos
def opclass(o):
    lo = o.lower().replace(' ', '')
    if lo == 'a': return ('a',)
    if lo in REG8: return ('r', REG8[lo])
    if lo in PAIR: return ('rr', lo)
    if lo in ('(hl)', '(de)', '(bc)'): return ('ind', PAIR[lo[1:3]][0])
    m = re.match(r'^\((ix|iy)([+-].*)?\)$', o.strip(), re.I)
    if m:
        d = m.group(2) or '+0'
        if d.startswith('-'): raise TErr('desplazamiento negativo')
        return ('idx', PAIR[m.group(1).lower()][0], d[1:].strip())
    if o.strip().startswith('(') and o.strip().endswith(')') and o.strip().count('(') == 1:
        return ('mem', o.strip()[1:-1].strip())
    if lo in ('af', 'sp'): return ('rr', lo)
    return ('imm', o.strip())


class Ins:
    def __init__(self, idx, mn, ops, src, glob):
        self.i = idx; self.mn = mn; self.ops = ops; self.src = src; self.glob = glob
        self.succ = []; self.live_out = set(); self.live_in = set()
        self.kind = 'ins'


class Translator:
    def __init__(self, defs):
        self.defs = dict(defs)
        self.items = []          # ('lab', name) | ('ins', Ins) | ('raw', text)
        self.labels = {}         # nombre completo -> índice en items
        self.uid = 0
        self.far = set()         # saltos que necesitan forma larga (por número de instrucción)
        self.routine_overrides = set()

    # ---------------------------------------------------------------- lectura
    def evdef(self, e):
        e = e.strip()
        e = re.sub(r'\b([0-9][0-9a-fA-F]*)[hH]\b', lambda m: str(int(m.group(1), 16)), e)
        def rep(m):
            n = m.group(0)
            if n[0].isdigit(): return n
            if n.lower() in self.defs: return str(self.defs[n.lower()])
            raise TErr('símbolo sin valor en if: ' + n)
        e = re.sub(r'[A-Za-z_][A-Za-z0-9_]*|\d+', rep, e)
        return int(eval(e.replace('/', '//'), {'__builtins__': {}}))

    def load_defs(self, path):
        for l in open(path, encoding='utf-8'):
            code, _ = strip_comment(l.rstrip('\n'))
            m = re.match(r'^\s*([A-Za-z_]\w*)\s+equ\s+(.*)$', code, re.I)
            if m:
                try: self.defs[m.group(1).lower()] = self.evdef(m.group(2))
                except Exception: pass

    def read(self, path, only=None):
        cond = []
        glob = ''
        skip_routine = only is not None
        for l in open(path, encoding='utf-8'):
            l = l.rstrip('\n')
            code, com = strip_comment(l)
            w = code.strip().split(None, 1)
            kw = w[0].lower() if w else ''
            if kw == 'if': cond.append(all(cond) and bool(self.evdef(w[1]))); continue
            if kw == 'else': cond[-1] = (not cond[-1]) and all(cond[:-1]); continue
            if kw == 'endif': cond.pop(); continue
            if not all(cond): continue
            if not code.strip():
                if com and not skip_routine: self.items.append(('raw', com))
                continue
            m = re.match(r'^([A-Za-z_\.][A-Za-z0-9_\.]*)\s*(:|\s+equ\s|\s*=)', code, re.I)
            rest = code
            if m and (m.group(2) == ':' or code[0] not in ' \t'):
                name = m.group(1)
                if m.group(2).strip().lower() in ('equ', '='):
                    self.items.append(('raw', code.strip() + ('  ' + com if com else '')))
                    try: self.defs[name.lower()] = self.evdef(code[m.end():])
                    except Exception: pass
                    continue
                if not name.startswith('.'):
                    glob = name.lower()
                    skip_routine = glob in self.routine_overrides or (only is not None and glob not in only)
                full = (glob + name.lower()) if name.startswith('.') else name.lower()
                if not skip_routine:
                    self.labels[full] = len(self.items)
                    self.items.append(('lab', name, full))
                rest = code[m.end():]
            if skip_routine: continue
            if not rest.strip(): continue
            parts = rest.strip().split(None, 1)
            mn = parts[0].lower(); ops = split_ops(parts[1]) if len(parts) > 1 else []
            if mn in ('db', 'dw', 'ds', 'defb', 'defw', 'defs', 'align', 'assert', 'incbin', 'org'):
                self.items.append(('raw', '        ' + rest.strip() + ('  ' + com if com else '')))
                continue
            ins = Ins(len(self.items), mn, ops, rest.strip(), glob)
            self.items.append(('ins', ins))

    # ---------------------------------------------------------------- grafo
    def target(self, ins, name):
        name = name.strip().lower()
        full = (ins.glob + name) if name.startswith('.') else name
        return full

    def lab_index(self, full):
        return self.labels.get(full)

    def next_ins(self, k):
        # índice de la siguiente instrucción (saltando etiquetas y comentarios); None si datos o fin
        k += 1
        while k < len(self.items):
            t = self.items[k][0]
            if t == 'ins': return k
            if t == 'raw' and self.items[k][1].strip().split(None, 1)[:1] and \
                    self.items[k][1].strip().split(None, 1)[0].lower() in ('db', 'dw', 'ds', 'defb', 'defw', 'defs'):
                return None
            k += 1
        return None

    def ins_at_label(self, full):
        k = self.lab_index(full)
        if k is None: return None
        while k < len(self.items) and self.items[k][0] != 'ins':
            if self.items[k][0] == 'raw' and self.items[k][1].strip()[:2].lower() in ('db', 'dw', 'ds'): return None
            k += 1
        return k if k < len(self.items) else None

    def build_cfg(self):
        self.ins = [it[1] for it in self.items if it[0] == 'ins']
        self.by_idx = {i.i: i for i in self.ins}
        self.call_sites = {}     # rutina -> [instrucciones call]
        for ins in self.ins:
            mn, ops = ins.mn, ins.ops
            nxt = self.next_ins(ins.i)
            succ = []
            ins.ext = None
            if mn in ('jp', 'jr', 'djnz'):
                if mn == 'jp' and ops and ops[0].lower() in ('(hl)', '(ix)', '(iy)'):
                    ins.indirect = True
                else:
                    t = ops[-1]
                    full = self.target(ins, t)
                    k = self.ins_at_label(full)
                    if k is None: ins.ext = full
                    else: succ.append(k)
                    ins.tfull = full
                    if len(ops) == 2 or mn == 'djnz':
                        if nxt is not None: succ.append(nxt)
            elif mn == 'ret':
                if ops and nxt is not None: succ.append(nxt)
            elif mn == 'call':
                full = self.target(ins, ops[-1])
                ins.tfull = full
                self.call_sites.setdefault(full, []).append(ins)
                if nxt is not None: succ.append(nxt)
            else:
                if nxt is not None: succ.append(nxt)
            ins.succ = succ
        self.preds = {}
        for ins in self.ins:
            for s in ins.succ: self.preds.setdefault(s, []).append(ins.i)

    # ---------------------------------------------------------------- uso y definición
    def usedef(self, ins):
        """(usa, define) sobre {A,Z,S,C}, semántica Z80."""
        mn, ops = ins.mn, ins.ops
        o = [opclass(x) for x in ops] if mn not in ('jp', 'jr', 'call', 'djnz', 'ret') else []
        U, D = set(), set()
        if mn == 'ld':
            if o[0][0] == 'a': D |= {'A'}
            if o[1][0] == 'a': U |= {'A'}
            return U, D
        if mn in ('add', 'adc', 'sub', 'sbc', 'and', 'or', 'xor', 'cp'):
            if len(o) == 2 and o[0][0] == 'rr':      # 16 bits
                if mn == 'add': return set(), {'C'}
                if mn in ('sbc', 'adc'): return {'C'}, {'Z', 'S', 'C'}
            src = o[-1]
            U |= {'A'}
            if src[0] == 'a': pass
            if mn in ('adc', 'sbc'): U |= {'C'}
            D |= {'Z', 'S', 'C'}
            if mn != 'cp': D |= {'A'}
            return U, D
        if mn in ('inc', 'dec'):
            if o[0][0] == 'rr': return set(), set()
            if o[0][0] == 'a': return {'A'}, {'A', 'Z', 'S'}
            return set(), {'Z', 'S'}
        if mn in ('jp', 'jr'):
            if ins.ops and ins.ops[0].lower() in ('z', 'nz'): return {'Z'}, set()
            if ins.ops and ins.ops[0].lower() in ('c', 'nc'): return {'C'}, set()
            if ins.ops and ins.ops[0].lower() in ('m', 'p'): return {'S'}, set()
            return set(), set()
        if mn == 'djnz': return set(), set()
        if mn == 'call':
            u = {'A'}
            if len(ins.ops) == 2:
                c = ins.ops[0].lower()
                u |= {'Z'} if c in ('z', 'nz') else {'C'} if c in ('c', 'nc') else {'S'}
            return u, set()   # lo que define la rutina se añade aparte (ret_live)
        if mn == 'ret':
            u = set()
            if ins.ops:
                c = ins.ops[0].lower()
                u |= {'Z'} if c in ('z', 'nz') else {'C'} if c in ('c', 'nc') else {'S'}
            return u, set()
        if mn == 'push':
            if ops[0].lower() == 'af': return {'A'}, set()
            return set(), set()
        if mn == 'pop':
            if ops[0].lower() == 'af': return set(), {'A', 'Z', 'S', 'C'}
            return set(), set()
        if mn == 'bit': return ({'A'} if o[1][0] == 'a' else set()), {'Z', 'S'}
        if mn in ('set', 'res'): return ({'A'} if o[1][0] == 'a' else set()), ({'A'} if o[1][0] == 'a' else set())
        if mn in ('srl', 'sla', 'sra', 'rl', 'rr', 'rlc', 'rrc'):
            u = {'C'} if mn in ('rl', 'rr') else set()
            if o[0][0] == 'a': return u | {'A'}, {'A', 'Z', 'S', 'C'}
            return u, {'Z', 'S', 'C'}
        if mn in ('rrca', 'rlca'): return {'A'}, {'A', 'C'}
        if mn in ('rra', 'rla'): return {'A', 'C'}, {'A', 'C'}
        if mn == 'cpl': return {'A'}, {'A'}
        if mn == 'neg': return {'A'}, {'A', 'Z', 'S', 'C'}
        if mn == 'scf': return set(), {'C'}
        if mn == 'ccf': return {'C'}, {'C'}
        if mn in ('ldir', 'ex', 'nop', 'di', 'ei', 'halt'): return set(), set()
        if mn == 'daa': return {'A', 'C'}, {'A', 'Z', 'S', 'C'}
        raise TErr('instrucción no soportada: ' + ins.src)

    def liveness(self):
        for ins in self.ins:
            ins.ud = self.usedef(ins)
        # vida a la salida de cada ret: lo que necesitan los llamadores tras la llamada
        self.ret_live = {}
        changed = True
        while changed:
            changed = False
            # rets -> rutinas que los alcanzan
            for ins in reversed(self.ins):
                out = set()
                for s in ins.succ: out |= self.by_idx[s].live_in
                if ins.mn == 'ret' or (ins.mn in ('jp', 'jr') and (getattr(ins, 'indirect', False) or ins.ext)):
                    out |= self.ret_out(ins)
                if ins.mn == 'call':
                    # lo que la rutina define no pasa: se supone que la rutina pone las banderas
                    pass
                u, d = ins.ud
                if ins.mn == 'call' or (ins.mn in ('jp', 'jr') and ins.ext):
                    k = self.ins_at_label(ins.tfull)
                    cu = self.by_idx[k].live_in if k is not None else {'A'}
                    u = (u - {'A'}) | cu
                if ins.mn in ('jp', 'jr') and getattr(ins, 'indirect', False):
                    u = u | {'A'}
                if ins.mn in ('or', 'and', 'xor', 'sub') and len(ins.ops) == 1 and ins.ops[0].lower() == 'a':
                    if ins.mn in ('xor', 'sub') or not ({'Z', 'S'} & out): u = set()
                lin = (out - d) | u
                if ins.mn == 'call':
                    lin = (out - {'Z', 'S', 'C'}) | u
                    if ins.tfull in TRANSPARENT: lin = out | (u - FLAGS) | (ins.ud[0] & FLAGS)
                if out != ins.live_out or lin != ins.live_in:
                    ins.live_out, ins.live_in = out, lin
                    changed = True

    def ret_out(self, ins):
        """Vida tras un ret (o salto a fuera): lo que usan los llamadores de las rutinas que lo contienen."""
        rs = self.routines_of(ins)
        if not rs: return set(ALL)
        out = set()
        for r in rs:
            sites = self.call_sites.get(r)
            if not sites or r in EXTERNAL: return set(ALL)
            for c in sites: out |= c.live_out
        return out

    def routines_of(self, ins):
        if not hasattr(self, '_rof'):
            self._rof = {}
            for name in list(self.call_sites) + list(EXTERNAL):
                k = self.ins_at_label(name)
                if k is None: continue
                seen = set(); st = [k]
                while st:
                    x = st.pop()
                    if x in seen: continue
                    seen.add(x)
                    st.extend(self.by_idx[x].succ)
                for x in seen: self._rof.setdefault(x, set()).add(name)
        return self._rof.get(ins.i, set())

    # ---------------------------------------------------------------- emisión
    def lab(self):
        self.uid += 1
        return '.t%d' % self.uid

    def translate(self):
        self.build_cfg()
        self.liveness()
        out = []
        self.out = out
        self.errors = []
        cstate = 'n'          # sentido del acarreo a la entrada de la instrucción actual
        yv = None             # valor conocido de Y
        prev_flow = True
        for it in self.items:
            if it[0] == 'raw':
                out.append(it[1]); continue
            if it[0] == 'lab':
                name, full = it[1], it[2]
                # llegada por caída: normalizar C si vive aquí
                k = self.ins_at_label(full)
                if prev_flow and k is not None and 'C' in self.by_idx[k].live_in and cstate != 'n':
                    out.extend(self.fixc(cstate))
                cstate = 'n'; yv = None
                out.append(name + ':')
                continue
            ins = it[1]
            out.append('        ; ' + ins.src)
            try:
                code, cstate, yv, prev_flow = self.emit(ins, cstate, yv)
            except TErr as e:
                self.errors.append('%s: %s  [%s]' % (ins.glob, e, ins.src))
                code, cstate, yv, prev_flow = ['; ERROR'], '?', None, True
            out.extend('        ' + c if not c.endswith(':') else c for c in code)
        return out

    def fixc(self, st):
        """Código que deja C en sentido normal (Z80) partiendo de 'st'. No toca A ni Z/N."""
        if st == 'n' or st == '?': return []
        if st == '0': return ['clc']
        if st == '1': return ['sec']
        if st == 'i':
            l1, l2 = self.lab(), self.lab()
            return ['bcs %s' % l1, 'sec', 'bcs %s' % l2, l1 + ':', 'clc', l2 + ':']
        raise TErr('estado de C ' + st)

    def src8(self, o, yv):
        """Carga el operando en A. Devuelve (código, yv)."""
        k = o[0]
        if k == 'a': return [], yv
        if k == 'r': return ['lda ' + o[1]], yv
        if k == 'imm': return ['lda #' + o[1]], yv
        if k == 'mem': return ['lda ' + o[1]], yv
        if k == 'ind':
            c = [] if yv == '0' else ['ldy #0']
            return c + ['lda (%s),y' % o[1]], '0'
        if k == 'idx':
            c = [] if yv == o[2] else ['ldy #' + o[2]]
            return c + ['lda (%s),y' % o[1]], o[2]
        raise TErr('operando')

    def aluop(self, o, yv):
        """Operando para una instrucción de ALU del 6502 (adc x). Devuelve (prefijo, operando, yv)."""
        k = o[0]
        if k == 'r': return [], o[1], yv
        if k == 'imm': return [], '#' + o[1], yv
        if k == 'mem': return [], o[1], yv
        if k == 'ind': return ([] if yv == '0' else ['ldy #0']), '(%s),y' % o[1], '0'
        if k == 'idx': return ([] if yv == o[2] else ['ldy #' + o[2]]), '(%s),y' % o[1], o[2]
        raise TErr('operando de ALU')

    def dst8(self, o, yv):
        """Guarda A en el operando."""
        k = o[0]
        if k == 'r': return ['sta ' + o[1]], yv
        if k == 'mem': return ['sta ' + o[1]], yv
        if k == 'ind': return ([] if yv == '0' else ['ldy #0']) + ['sta (%s),y' % o[1]], '0'
        if k == 'idx': return ([] if yv == o[2] else ['ldy #' + o[2]]) + ['sta (%s),y' % o[1]], o[2]
        raise TErr('destino')

    def wrap(self, ins, body, clobA, clobNZ, clobC=False, stack=False):
        """Protege A y las banderas que el cuerpo pisa y el Z80 no."""
        L = ins.live_out
        u, d = ins.ud
        keepA = clobA and 'A' not in d and 'A' in L
        keepNZ = clobNZ and bool(({'Z', 'S'} & L) - d)
        keepC = clobC and 'C' in L and 'C' not in d
        pre, post = [], []
        if stack and (keepNZ or keepC):
            # el cuerpo usa la pila: las banderas, aparte (en _tp)
            pre = (['sta _ta'] if keepA else []) + ['php', 'pla', 'sta _tp']
            post = ['lda _tp', 'pha'] + (['lda _ta'] if keepA else []) + ['plp']
            return pre + body + post
        if keepNZ or keepC:
            if d & FLAGS:
                raise TErr('banderas mezcladas (definidas y conservadas) vivas tras ' + ins.src)
            pre.append('php'); post.insert(0, 'plp')
        if keepA:
            pre.append('sta _ta')
            if ({'Z', 'S'} & L) and not (keepNZ or keepC):
                post = ['php', 'lda _ta', 'plp'] + post
            else:
                post = ['lda _ta'] + post
        return pre + body + post

    def emit(self, ins, cs, yv):
        mn, ops = ins.mn, ins.ops
        L = ins.live_out
        O = [opclass(x) for x in ops] if mn not in ('jp', 'jr', 'call', 'djnz', 'ret') else []
        flow = True

        def cond_branch(c, target, cs):
            """Rama condicional al destino (en el estado de C 'cs'). Devuelve código."""
            neg = {'z': 'bne', 'nz': 'beq', 'm': 'bpl', 'p': 'bmi'}
            pos = {'z': 'beq', 'nz': 'bne', 'm': 'bmi', 'p': 'bpl'}
            if c in ('c', 'nc'):
                want = (c == 'c')
                if cs in ('0', '1'):
                    val = (cs == '1')
                    return (['jmp ' + target] if val == want else [])
                b = {('n', True): 'bcs', ('n', False): 'bcc', ('i', True): 'bcc', ('i', False): 'bcs'}[(cs, want)]
                nb = {'bcs': 'bcc', 'bcc': 'bcs'}[b]
                return [b, nb]
            return [pos[c], neg[c]]

        # ---------------------------------------------------------- saltos
        if mn in ('jp', 'jr'):
            if getattr(ins, 'indirect', False):
                return self.fixc(cs) + ['jmp (%s)' % PAIR[ops[0].lower()[1:3]][0]], cs, None, False
            tgt = ops[-1]
            tl = self.target(ins, tgt)
            tk = self.ins_at_label(tl)
            tlive = self.by_idx[tk].live_in if tk is not None else ALL
            needfix = 'C' in tlive and cs != 'n'
            if len(ops) == 1:
                return (self.fixc(cs) if needfix else []) + ['jmp ' + tgt], cs, yv, False
            c = ops[0].lower()
            if c in ('c', 'nc') and cs in ('0', '1'):
                take = (cs == '1') == (c == 'c')
                if take: return (self.fixc(cs) if needfix else []) + ['jmp ' + tgt], cs, yv, False
                return [], cs, yv, True
            pos, negb = cond_branch(c, tgt, cs)
            if needfix:
                # en el camino del salto, normalizar
                if c in ('c', 'nc'):
                    fix = ['sec' if c == 'c' else 'clc']
                else:
                    fix = self.fixc(cs)
                sk = self.lab()
                return [negb + ' ' + sk] + fix + ['jmp ' + tgt, sk + ':'], cs, yv, True
            return ['j' + pos[1:] + ' ' + tgt], cs, yv, True
        if mn == 'djnz':
            tgt = ops[0]
            tl = self.target(ins, tgt); tk = self.ins_at_label(tl)
            if tk is not None and 'C' in self.by_idx[tk].live_in and cs != 'n':
                raise TErr('djnz con C invertido vivo')
            if {'Z', 'S'} & L:
                sk = self.lab()
                return ['php', 'dec _b', 'beq ' + sk, 'plp', 'jmp ' + tgt, sk + ':', 'plp'], cs, yv, True
            body = ['dec _b']
            return body + ['jne ' + tgt], cs, yv, True
        if mn == 'call':
            tgt = ops[-1]
            pre = []
            if len(ops) == 2:
                c = ops[0].lower()
                if c in ('c', 'nc') and cs in ('0', '1'):
                    if (cs == '1') == (c == 'c'): return ['jsr ' + tgt], 'n', None, True
                    return [], cs, yv, True
                pos, negb = cond_branch(c, tgt, cs)
                sk = self.lab()
                return [negb + ' ' + sk, 'jsr ' + tgt, sk + ':'], ('n' if c not in ('c', 'nc') and cs == 'n' else '?'), None, True
            if self.target(ins, tgt) in TRANSPARENT: return ['jsr ' + tgt], cs, None, True
            return ['jsr ' + tgt], 'n', None, True
        if mn == 'ret':
            retL = self.ret_out(ins)
            if not ops:
                return (self.fixc(cs) if 'C' in retL else []) + ['rts'], cs, yv, False
            c = ops[0].lower()
            if c in ('c', 'nc'):
                if cs in ('0', '1'):
                    if (cs == '1') == (c == 'c'): return ['rts'], cs, yv, False
                    return [], cs, yv, True
                pos, negb = cond_branch(c, '', cs)
                sk = self.lab()
                fix = (['sec' if c == 'c' else 'clc'] if (cs != 'n' and 'C' in retL) else [])
                return [negb + ' ' + sk] + fix + ['rts', sk + ':'], cs, yv, True
            pos, negb = cond_branch(c, '', cs)
            sk = self.lab()
            fix = self.fixc(cs) if 'C' in retL else []
            return [negb + ' ' + sk] + fix + ['rts', sk + ':'], cs, yv, True

        # ---------------------------------------------------------- cargas
        if mn == 'ld':
            d, s = O
            if d[0] == 'rr' or s[0] == 'rr':
                if d[0] == 'rr' and s[0] == 'imm':
                    lo, hi = PAIR[d[1]]
                    body = ['ldx #<(%s)' % s[1], 'stx ' + lo, 'ldx #>(%s)' % s[1], 'stx ' + hi]
                    return self.wrap(ins, body, False, True), cs, yv, flow
                if d[0] == 'rr' and s[0] == 'mem':
                    lo, hi = PAIR[d[1]]
                    body = ['ldx ' + s[1], 'stx ' + lo, 'ldx %s+1' % s[1], 'stx ' + hi]
                    return self.wrap(ins, body, False, True), cs, yv, flow
                if d[0] == 'mem' and s[0] == 'rr':
                    lo, hi = PAIR[s[1]]
                    body = ['ldx ' + lo, 'stx ' + d[1], 'ldx ' + hi, 'stx %s+1' % d[1]]
                    return self.wrap(ins, body, False, True), cs, yv, flow
                raise TErr('ld de 16 bits no soportado')
            if d[0] == 'a':
                c, yv = self.src8(s, yv)
                return self.wrap(ins, c, False, bool(c)), cs, yv, flow
            if s[0] == 'a':
                c, yv = self.dst8(d, yv)
                return c, cs, yv, flow
            # destino en página cero o memoria desde registro/inmediato/memoria: por X
            if d[0] in ('r', 'mem') and s[0] in ('r', 'imm', 'mem'):
                src = ('#' + s[1]) if s[0] == 'imm' else s[1]
                body = ['ldx ' + src, 'stx ' + d[1]]
                return self.wrap(ins, body, False, True), cs, yv, flow
            c1, yv = self.src8(s, yv)
            c2, yv = self.dst8(d, yv)
            return self.wrap(ins, c1 + c2, True, True), cs, yv, flow

        # ---------------------------------------------------------- ALU de 8 bits
        if mn in ('add', 'adc', 'sub', 'sbc', 'and', 'or', 'xor', 'cp') and not (len(O) == 2 and O[0][0] == 'rr'):
            src = O[-1]
            if src[0] == 'a':
                if mn == 'add': return ['asl a'], 'n', yv, flow
                if mn == 'adc': return self.fixc(cs) + ['rol a'], 'n', yv, flow
                if mn in ('or', 'and'):
                    if not ({'Z', 'S'} & L): return [], '0', yv, flow
                    return ['cmp #0'], 'i', yv, flow
                if mn == 'xor': return ['lda #0'], '0', yv, flow
                if mn == 'sub': return ['lda #0'], '0', yv, flow
                raise TErr('ALU con A')
            pre, opnd, yv = self.aluop(src, yv)
            if mn == 'add': return pre + ['clc', 'adc ' + opnd], 'n', yv, flow
            if mn == 'adc': return self.fixc(cs) + pre + ['adc ' + opnd], 'n', yv, flow
            if mn == 'sub': return pre + ['sec', 'sbc ' + opnd], 'i', yv, flow
            if mn == 'sbc':
                fx = {'i': [], 'n': None, '0': ['sec'], '1': ['clc']}[cs]
                if fx is None:
                    l1, l2 = self.lab(), self.lab()
                    fx = ['bcs %s' % l1, 'sec', 'bcs %s' % l2, l1 + ':', 'clc', l2 + ':']
                return fx + pre + ['sbc ' + opnd], 'i', yv, flow
            if mn == 'and': return pre + ['and ' + opnd], '0', yv, flow
            if mn == 'or': return pre + ['ora ' + opnd], '0', yv, flow
            if mn == 'xor': return pre + ['eor ' + opnd], '0', yv, flow
            if mn == 'cp': return pre + ['cmp ' + opnd], 'i', yv, flow

        # ---------------------------------------------------------- 16 bits
        if mn in ('add', 'adc', 'sbc') and O[0][0] == 'rr':
            d = PAIR[O[0][1]]; s = PAIR[O[1][1]]
            if mn == 'add':
                if O[0][1] == O[1][1]:
                    body = ['asl ' + d[0], 'rol ' + d[1]]
                    if ({'Z', 'S'} & L): raise TErr('Z/S vivas tras add hl,hl')
                    return body, 'n', yv, flow
                body = ['clc', 'lda ' + d[0], 'adc ' + s[0], 'sta ' + d[0], 'lda ' + d[1], 'adc ' + s[1], 'sta ' + d[1]]
                if ({'Z', 'S'} & L):
                    # Z/S de antes y C nuevo
                    if 'C' in L:
                        body = ['php'] + body + ['lda #0', 'rol a', 'sta _tf', 'pla', 'and #0FEh', 'ora _tf', 'pha', 'plp']
                    else:
                        body = ['php'] + body + ['plp']
                return self.wrap(ins, body, True, False), 'n', yv, flow
            if mn == 'sbc':
                fx = {'i': [], 'n': None, '0': ['sec'], '1': ['clc']}[cs]
                if fx is None:
                    l1, l2 = self.lab(), self.lab()
                    fx = ['bcs %s' % l1, 'sec', 'bcs %s' % l2, l1 + ':', 'clc', l2 + ':']
                body = fx + ['lda ' + d[0], 'sbc ' + s[0], 'sta ' + d[0], 'lda ' + d[1], 'sbc ' + s[1], 'sta ' + d[1]]
                if 'S' in L: raise TErr('S viva tras sbc de 16 bits')
                if 'Z' in L: body += ['ora ' + d[0]]
                return self.wrap(ins, body, True, False), 'i', yv, flow
            raise TErr('adc de 16 bits')

        # ---------------------------------------------------------- inc / dec
        if mn in ('inc', 'dec'):
            o = O[0]
            if o[0] == 'rr':
                lo, hi = PAIR[o[1]]
                sk = self.lab()
                if mn == 'inc': body = ['inc ' + lo, 'bne ' + sk, 'inc ' + hi, sk + ':']
                else: body = ['ldx ' + lo, 'bne ' + sk, 'dec ' + hi, sk + ':', 'dec ' + lo]
                return self.wrap(ins, body, False, True), cs, yv, flow
            if o[0] in ('r', 'mem'):
                return [mn + ' ' + o[1]], cs, yv, flow
            if o[0] == 'a':
                if 'C' in L: return ['tax', 'inx' if mn == 'inc' else 'dex', 'txa'], cs, yv, flow
                return (['clc', 'adc #1'] if mn == 'inc' else ['sec', 'sbc #1']), '?', yv, flow
            c1, yv = self.src8(o, yv)
            if 'C' in L: mid = ['tax', 'inx' if mn == 'inc' else 'dex', 'txa']; ncs = cs
            else: mid = ['clc', 'adc #1'] if mn == 'inc' else ['sec', 'sbc #1']; ncs = '?'
            c2, yv = self.dst8(o, yv)
            return self.wrap(ins, c1 + mid + c2, True, False), ncs, yv, flow

        # ---------------------------------------------------------- bits y rotaciones
        if mn == 'bit':
            n = ops[0]; o = O[1]
            if o[0] == 'a': return ['bit _bits+(%s)' % n], cs, yv, flow
            c1, yv = self.src8(o, yv)
            return self.wrap(ins, c1 + ['and #1<<(%s)' % n], True, False), cs, yv, flow
        if mn in ('set', 'res'):
            n = ops[0]; o = O[1]
            op = ('ora #1<<(%s)' if mn == 'set' else 'and #255-(1<<(%s))') % n
            if o[0] == 'a': return self.wrap(ins, [op], False, True), cs, yv, flow
            c1, yv = self.src8(o, yv); c2, yv = self.dst8(o, yv)
            return self.wrap(ins, c1 + [op] + c2, True, True), cs, yv, flow
        if mn in ('srl', 'sla', 'rl', 'rr', 'sra', 'rlc', 'rrc'):
            o = O[0]
            m6 = {'srl': 'lsr', 'sla': 'asl', 'rl': 'rol', 'rr': 'ror'}.get(mn)
            if m6 is None: raise TErr(mn + ' no soportada')
            fx = self.fixc(cs) if mn in ('rl', 'rr') else []
            if o[0] == 'a': return fx + [m6 + ' a'], 'n', yv, flow
            if o[0] in ('r', 'mem'): return fx + [m6 + ' ' + o[1]], 'n', yv, flow
            c1, yv = self.src8(o, yv); c2, yv = self.dst8(o, yv)
            return self.wrap(ins, fx + c1 + [m6 + ' a'] + c2, True, False), 'n', yv, flow
        if mn == 'rrca':
            if {'Z', 'S'} & L: raise TErr('Z/S vivas tras rrca')
            sk = self.lab()
            return ['lsr a', 'bcc ' + sk, 'ora #80h', sk + ':'], 'n', yv, flow
        if mn == 'rlca':
            if {'Z', 'S'} & L: raise TErr('Z/S vivas tras rlca')
            return ['cmp #80h', 'rol a'], 'n', yv, flow
        if mn == 'rra':
            if {'Z', 'S'} & L: raise TErr('Z/S vivas tras rra')
            return self.fixc(cs) + ['ror a'], 'n', yv, flow
        if mn == 'rla':
            if {'Z', 'S'} & L: raise TErr('Z/S vivas tras rla')
            return self.fixc(cs) + ['rol a'], 'n', yv, flow
        if mn == 'cpl':
            if {'Z', 'S'} & L: raise TErr('Z/S vivas tras cpl')
            return ['eor #0FFh'], cs, yv, flow
        if mn == 'neg':
            return ['eor #0FFh', 'clc', 'adc #1'], 'i', yv, flow
        if mn == 'scf': return [], '1', yv, flow
        if mn == 'ccf':
            return [], {'n': 'i', 'i': 'n', '0': '1', '1': '0', '?': '?'}[cs], yv, flow

        # ---------------------------------------------------------- pila
        if mn in ('push', 'pop'):
            r = ops[0].lower()
            if r == 'af':
                if mn == 'push': return self.fixc(cs) + ['php', 'pha'], cs if cs == 'n' else 'n', yv, flow
                return ['pla', 'plp'], 'n', yv, flow
            lo, hi = PAIR[r]
            if mn == 'push': body = ['lda ' + lo, 'pha', 'lda ' + hi, 'pha']
            else: body = ['pla', 'sta ' + hi, 'pla', 'sta ' + lo]
            return self.wrap(ins, body, True, True, stack=True), cs, yv, flow

        # ---------------------------------------------------------- bloques
        if mn == 'ldir':
            body = ['jsr _ldir']
            return self.wrap(ins, body, False, True, True), cs, '?', flow
        if mn == 'ex':
            a, b = [x.lower() for x in ops]
            if {a, b} != {'de', 'hl'}: raise TErr('ex ' + ','.join(ops))
            body = ['ldx _l', 'ldy _e', 'stx _e', 'sty _l', 'ldx _h', 'ldy _d', 'stx _d', 'sty _h']
            return self.wrap(ins, body, False, True), cs, None, flow
        if mn in ('nop', 'di', 'ei'):
            return {'nop': ['nop'], 'di': ['sei'], 'ei': ['cli']}[mn], cs, yv, flow
        if mn == 'daa': raise TErr('daa: escribir la rutina a mano (;@mano)')
        raise TErr('sin traducción: ' + ins.src)


TRANSPARENT = set()   # rutinas que conservan las banderas (push af ... pop af)
EXTERNAL = set()      # rutinas llamadas también desde fuera (ret con todo vivo)


def main():
    args = sys.argv[1:]
    mano = None
    if args and args[0] == '--mano':
        mano = args[1]; args = args[2:]
    out = args[0]; defs = args[1].split(','); srcs = args[2:]
    t = Translator({})
    for d in defs: t.load_defs(d)
    if mano:
        for l in open(mano, encoding='utf-8'):
            m = re.match(r'^;@mano\s+(\w+)', l)
            if m: t.routine_overrides.add(m.group(1).lower())
            m = re.match(r'^;@transparente\s+(\w+)', l)
            if m: TRANSPARENT.add(m.group(1).lower())
            m = re.match(r'^;@externa\s+(\w+)', l)
            if m: EXTERNAL.add(m.group(1).lower())
    for s in srcs:
        t.items.append(('raw', '; ---------------------------------------------------------------- ' + os.path.basename(s)))
        t.read(s)
    far_path = out + '.far'
    if os.path.exists(far_path):
        t.far = set(int(x) for x in open(far_path).read().split())
    try:
        lines = t.translate()
    except TErr as e:
        raise SystemExit('z80to6502: %s' % e)
    hdr = ['; Traducido automáticamente de Z80 a 6502 por tools/z80to6502.py: no editar a mano.']
    open(out, 'w', encoding='utf-8').write('\n'.join(hdr + lines) + '\n')
    # mapa línea de salida -> instrucción (para marcar saltos lejanos)
    return t


if __name__ == '__main__':
    main()
