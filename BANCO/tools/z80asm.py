#!/usr/bin/env python3
# Ensamblador Z80 minimo para Pastelito (MSX1). Dos pasadas.
# Uso: z80asm.py fuente.asm salida.rom [salida.sym]
import sys, re, os

R8 = {'b':0,'c':1,'d':2,'e':3,'h':4,'l':5,'(hl)':6,'a':7}
RP = {'bc':0,'de':1,'hl':2,'sp':3}
RQ = {'bc':0,'de':1,'hl':2,'af':3}
CC = {'nz':0,'z':1,'nc':2,'c':3,'po':4,'pe':5,'p':6,'m':7}
ALU = {'add':0,'adc':1,'sub':2,'sbc':3,'and':4,'xor':5,'or':6,'cp':7}
ROT = {'rlc':0,'rrc':1,'rl':2,'rr':3,'sla':4,'sra':5,'sll':6,'srl':7}

class AsmError(Exception): pass

def split_ops(s):
    out=[];cur='';depth=0;q=None
    for ch in s:
        if q:
            cur+=ch
            if ch==q: q=None
            continue
        if ch in '"\'':
            q=ch;cur+=ch;continue
        if ch=='(':depth+=1
        if ch==')':depth-=1
        if ch==',' and depth==0:
            out.append(cur.strip());cur='';continue
        cur+=ch
    if cur.strip(): out.append(cur.strip())
    return out

def strip_comment(line):
    q=None
    for i,ch in enumerate(line):
        if q:
            if ch==q:q=None
            continue
        if ch in '"\'':
            # af' handled: only treat as quote if a closing quote exists
            if ch=="'" and line[i+1:].find("'")<0: continue
            q=ch;continue
        if ch==';': return line[:i]
    return line

class Asm:
    def __init__(self):
        self.sym={}; self.pc=0; self.out={}; self.pass_=1; self.glob=''
        self.lines=[]
    def load(self,path):
        res=[]
        base=os.path.dirname(path)
        for n,l in enumerate(open(path,encoding='utf-8')):
            l=strip_comment(l.rstrip('\n'))
            m=re.match(r'\s*include\s+"([^"]+)"',l,re.I)
            if m:
                res+=self.load(os.path.join(base,m.group(1)))
            else:
                res.append((path,n+1,l))
        return res
    def lab(self,name):
        name=name.lower()
        if name.startswith('.'): return self.glob+name
        return name
    def ev(self,e):
        e=e.strip()
        def chr_rep(m): return str(ord(m.group(1)))
        e=re.sub(r"'(.)'",chr_rep,e)
        e=re.sub(r'\$([0-9a-fA-F]+)',lambda m:str(int(m.group(1),16)),e)
        e=re.sub(r'\b([0-9][0-9a-fA-F]*)[hH]\b',lambda m:str(int(m.group(1),16)),e)
        e=re.sub(r'%([01]+)',lambda m:str(int(m.group(1),2)),e)
        e=e.replace('$',str(self.pc))
        def name_rep(m):
            nm=m.group(0)
            if re.match(r'0[xXbB]',nm) or nm[0].isdigit(): return nm
            if nm in('lo','hi'): return nm
            if nm.lower() in ('af','bc','de','hl','ix','iy','sp'): raise AsmError('registro en expresion: '+nm)
            full=self.lab(nm)
            if full in self.sym: return '(%d)'%self.sym[full]
            if self.pass_==1: return '0'
            raise AsmError('simbolo indefinido: '+nm)
        e=re.sub(r'\.?[A-Za-z_][A-Za-z0-9_\.]*|0[xX][0-9a-fA-F]+|0[bB][01]+|\d+',name_rep,e)
        e=e.replace('/','//')
        try:
            return int(eval(e,{'lo':lambda v:v&255,'hi':lambda v:(v>>8)&255,'__builtins__':{}}))
        except AsmError: raise
        except Exception as ex:
            raise AsmError('expresion: %s (%s)'%(e,ex))
    def emit(self,*bs):
        for b in bs:
            if self.pass_==2:
                if self.pc in self.out: raise AsmError('solape en %04x'%self.pc)
                self.out[self.pc]=b&255
            self.pc+=1
    def isind(self,o):
        return o.startswith('(') and o.endswith(')') and o.count('(')==1
    def idx(self,o):
        m=re.match(r'\((ix|iy)\s*([+-].*)?\)$',o)
        if not m: return None
        d=self.ev(m.group(2)) if m.group(2) else 0
        if self.pass_==2 and not -128<=d<=127: raise AsmError('desplazamiento')
        return (0xDD if m.group(1)=='ix' else 0xFD), d&255
    def n8(self,e):
        v=self.ev(e)
        if self.pass_==2 and not -128<=v<=255: raise AsmError('byte fuera de rango: %s=%d'%(e,v))
        return v&255
    def rel(self,e):
        t=self.ev(e); d=t-(self.pc+2)
        if self.pass_==2 and not -128<=d<=127: raise AsmError('salto relativo lejos')
        return d&255
    def ins(self,mn,ops):
        lo=[o.lower() for o in ops]
        E=self.emit
        n=len(ops)
        a=lo[0] if n>0 else None; b=lo[1] if n>1 else None
        simple={'nop':[0],'halt':[0x76],'di':[0xF3],'ei':[0xFB],'rlca':[7],'rrca':[0xF],'rla':[0x17],'rra':[0x1F],
            'daa':[0x27],'cpl':[0x2F],'scf':[0x37],'ccf':[0x3F],'exx':[0xD9],'neg':[0xED,0x44],'ldir':[0xED,0xB0],
            'lddr':[0xED,0xB8],'ldi':[0xED,0xA0],'ldd':[0xED,0xA8],'cpir':[0xED,0xB1],'otir':[0xED,0xB3],'outi':[0xED,0xA3],
            'inir':[0xED,0xB2],'ini':[0xED,0xA2],'reti':[0xED,0x4D],'retn':[0xED,0x45],'rld':[0xED,0x6F],'rrd':[0xED,0x67]}
        if mn in simple and n==0: return E(*simple[mn])
        if mn=='im': return E(0xED,{0:0x46,1:0x56,2:0x5E}[self.ev(a)])
        if mn=='ld': return self.ld(lo,ops)
        if mn=='push' or mn=='pop':
            base=0xC5 if mn=='push' else 0xC1
            if a in('ix','iy'): return E(0xDD if a=='ix' else 0xFD, base+0x20)
            return E(base+RQ[a]*16)
        if mn=='ex':
            if a=='de' and b=='hl': return E(0xEB)
            if a=='af': return E(0x08)
            if a=='(sp)' and b=='hl': return E(0xE3)
            if a=='(sp)' and b in('ix','iy'): return E(0xDD if b=='ix' else 0xFD,0xE3)
        if mn in ALU:
            if n==2:
                if a=='a': src,sops=b,ops[1]
                elif mn in('add','adc','sbc'): return self.ar16(mn,a,b)
                else: raise AsmError('alu')
            else: src,sops=a,ops[0]
            k=ALU[mn]
            if src in R8: return E(0x80+k*8+R8[src])
            ix=self.idx(src)
            if ix: return E(ix[0],0x86+k*8,ix[1])
            return E(0xC6+k*8,self.n8(sops))
        if mn in('inc','dec'):
            d=0 if mn=='inc' else 1
            if a in R8: return E(0x04+d+R8[a]*8)
            if a in RP: return E((0x03 if d==0 else 0x0B)+RP[a]*16)
            if a in('ix','iy'): return E(0xDD if a=='ix' else 0xFD,0x23 if d==0 else 0x2B)
            ix=self.idx(a)
            if ix: return E(ix[0],0x34+d,ix[1])
        if mn in ROT or mn in('bit','set','res'):
            if mn in ROT: k=ROT[mn]*8; tgt=a; base=0
            else:
                bit=self.ev(ops[0]); tgt=b
                base={'bit':0x40,'res':0x80,'set':0xC0}[mn]; k=bit*8
            ix=self.idx(tgt)
            if ix: return E(ix[0],0xCB,ix[1],base+k+6)
            return E(0xCB,base+k+R8[tgt])
        if mn=='jp':
            if n==1:
                if a=='(hl)': return E(0xE9)
                if a=='(ix)': return E(0xDD,0xE9)
                if a=='(iy)': return E(0xFD,0xE9)
                v=self.ev(ops[0]); return E(0xC3,v&255,v>>8)
            v=self.ev(ops[1]); return E(0xC2+CC[a]*8,v&255,v>>8)
        if mn=='jr':
            if n==1: return E(0x18,self.rel(ops[0]))
            return E({'nz':0x20,'z':0x28,'nc':0x30,'c':0x38}[a],self.rel(ops[1]))
        if mn=='djnz': return E(0x10,self.rel(ops[0]))
        if mn=='call':
            if n==1: v=self.ev(ops[0]); return E(0xCD,v&255,v>>8)
            v=self.ev(ops[1]); return E(0xC4+CC[a]*8,v&255,v>>8)
        if mn=='ret':
            if n==0: return E(0xC9)
            return E(0xC0+CC[a]*8)
        if mn=='rst': return E(0xC7+self.ev(a))
        if mn=='out':
            if a=='(c)': return E(0xED,0x41+R8[b]*8)
            v=self.ev(a[1:-1]); return E(0xD3,v&255)
        if mn=='in':
            if b=='(c)': return E(0xED,0x40+R8[a]*8)
            v=self.ev(b[1:-1]); return E(0xDB,v&255)
        raise AsmError('instruccion no soportada: %s %s'%(mn,','.join(ops)))
    def ar16(self,mn,a,b):
        E=self.emit
        if a=='hl':
            if mn=='add': return E(0x09+RP[b]*16)
            if mn=='adc': return E(0xED,0x4A+RP[b]*16)
            if mn=='sbc': return E(0xED,0x42+RP[b]*16)
        if a in('ix','iy') and mn=='add':
            p=0xDD if a=='ix' else 0xFD
            m={'bc':0,'de':1,a:2,'sp':3}
            return E(p,0x09+m[b]*16)
        raise AsmError('alu16')
    def ld(self,lo,ops):
        E=self.emit;a,b=lo
        if a in R8 and b in R8 and not(a=='(hl)' and b=='(hl)'): return E(0x40+R8[a]*8+R8[b])
        if a=='a' and b=='(bc)': return E(0x0A)
        if a=='a' and b=='(de)': return E(0x1A)
        if a=='(bc)' and b=='a': return E(0x02)
        if a=='(de)' and b=='a': return E(0x12)
        if a=='a' and b in('i','r'): return E(0xED,0x57 if b=='i' else 0x5F)
        if b=='a' and a in('i','r'): return E(0xED,0x47 if a=='i' else 0x4F)
        if a=='sp' and b=='hl': return E(0xF9)
        if a=='sp' and b in('ix','iy'): return E(0xDD if b=='ix' else 0xFD,0xF9)
        ia=self.idx(a); ib=self.idx(b)
        if ia and b in R8 and b!='(hl)': return E(ia[0],0x70+R8[b],ia[1])
        if ib and a in R8 and a!='(hl)': return E(ib[0],0x46+R8[a]*8,ib[1])
        if ia: return E(ia[0],0x36,ia[1],self.n8(ops[1]))
        if a in R8:
            if self.isind(b) and b!='(hl)':
                if a!='a': raise AsmError('ld r,(nn)')
                v=self.ev(ops[1][1:-1]); return E(0x3A,v&255,v>>8)
            return E(0x06+R8[a]*8,self.n8(ops[1]))
        if self.isind(a) and b=='a':
            v=self.ev(ops[0][1:-1]); return E(0x32,v&255,v>>8)
        if a in RP or a in('ix','iy'):
            pre=[] if a in RP else [0xDD if a=='ix' else 0xFD]
            if self.isind(b):
                v=self.ev(ops[1][1:-1])
                if a=='hl' or pre: return E(*pre,0x2A,v&255,v>>8)
                return E(0xED,0x4B+RP[a]*16,v&255,v>>8)
            v=self.ev(ops[1])
            if pre: return E(*pre,0x21,v&255,(v>>8)&255)
            return E(0x01+RP[a]*16,v&255,(v>>8)&255)
        if self.isind(a) and (b in RP or b in('ix','iy')):
            v=self.ev(ops[0][1:-1])
            if b=='hl': return E(0x22,v&255,v>>8)
            if b in('ix','iy'): return E(0xDD if b=='ix' else 0xFD,0x22,v&255,v>>8)
            return E(0xED,0x43+RP[b]*16,v&255,v>>8)
        raise AsmError('ld no soportado: %s'%','.join(ops))
    def data(self,ops,size):
        for o in ops:
            if o.startswith('"'):
                for ch in o[1:-1]: self.emit(ord(ch))
            else:
                v=self.ev(o)
                if size==1: self.emit(v&255)
                else: self.emit(v&255,(v>>8)&255)
    def run(self,path):
        lines=self.load(path)
        for p in (1,2):
            self.pass_=p; self.pc=0; self.glob=''
            self.cond=[]
            for (f,ln,l) in lines:
                try:
                    w=l.strip().split(None,1)
                    kw=w[0].lower() if w else ''
                    if kw=='if':
                        self.cond.append(all(self.cond) and bool(self.ev(w[1]))); continue
                    if kw=='else':
                        self.cond[-1]=(not self.cond[-1]) and all(self.cond[:-1]); continue
                    if kw=='endif':
                        self.cond.pop(); continue
                    if not all(self.cond): continue
                    self.line(l)
                except AsmError as e:
                    raise SystemExit('%s:%d: %s\n  %s'%(f,ln,e,l))
                except Exception as e:
                    raise SystemExit('%s:%d: %r\n  %s'%(f,ln,e,l))
    def line(self,l):
        if not l.strip(): return
        m=re.match(r'^([A-Za-z_\.][A-Za-z0-9_\.]*)\s*(:|\s+equ\s|\s*=)',l,re.I)
        if m and (m.group(2)==':' or l[0] not in ' \t'):
            name=m.group(1)
            rest=l[m.end():]
            if m.group(2).strip().lower() in('equ','='):
                full=self.lab(name)
                self.sym[full]=self.ev(rest); return
            if not name.startswith('.'): self.glob=name.lower()
            full=self.lab(name)
            if self.pass_==1 and full in self.sym: raise AsmError('etiqueta duplicada '+full)
            self.sym[full]=self.pc
            l=rest
            if not l.strip(): return
        l=l.strip()
        parts=l.split(None,1)
        mn=parts[0].lower(); ops=split_ops(parts[1]) if len(parts)>1 else []
        if mn=='org': self.pc=self.ev(ops[0]); return
        if mn in('db','defb','byte'): return self.data(ops,1)
        if mn in('dw','defw','word'): return self.data(ops,2)
        if mn in('ds','defs'):
            cnt=self.ev(ops[0]); fill=self.ev(ops[1]) if len(ops)>1 else 0
            for _ in range(cnt): self.emit(fill)
            return
        if mn=='align':
            al=self.ev(ops[0])
            while self.pc%al: self.emit(0xFF)
            return
        if mn=='assert':
            if self.pass_==2 and not self.ev(ops[0]): raise AsmError('assert fallido: '+ops[0])
            return
        if mn=='incbin':
            for b in open(ops[0].strip('"'),'rb').read(): self.emit(b)
            return
        self.ins(mn,ops)

if __name__=='__main__':
    src,dst=sys.argv[1],sys.argv[2]
    a=Asm(); a.run(src)
    lo=a.sym.get('rom_start',0x4000); hi=a.sym.get('rom_end_fill',0xC000)
    img=bytearray([0xFF]*(hi-lo))
    for ad,v in a.out.items():
        if lo<=ad<hi: img[ad-lo]=v
        elif ad<0xC000: raise SystemExit('byte fuera de la ROM en %04x'%ad)
    open(dst,'wb').write(img)
    if len(sys.argv)>3:
        with open(sys.argv[3],'w') as f:
            for k,v in sorted(a.sym.items(),key=lambda kv:kv[1]): f.write('%04X %s\n'%(v&0xffff,k))
    used=max([ad for ad in a.out if ad<0xC000]+[lo])-lo+1
    print('ROM %s: %d bytes usados de %d'%(dst,used,hi-lo))
