#!/usr/bin/env python3
# Banco de pruebas: ejecuta la ROM en tools/msxemu con una secuencia de teclas,
# vuelca la RAM cada frame y compara la fisica del Z80 con tools/sim.py.
import os, sys, subprocess, tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
ROOT=os.path.join(HERE,'..')

def syms():
    d={}
    for l in open(os.path.join(ROOT,'pastelito.sym')):
        a,n=l.split(); d[n]=int(a,16)
    return d

def run(keys_by_frame, frames, dump_from=0, shots=(), hz=50, rom=None):
    """keys_by_frame: dict frame->'LRUDF' ; devuelve lista de RAM (bytes) por frame"""
    tmp=tempfile.mkdtemp()
    sc=[]
    for f in sorted(keys_by_frame): sc.append('keys %d %s'%(f,keys_by_frame[f] or '.'))
    for f in range(dump_from,frames): sc.append('ram %d %s/r%05d.bin'%(f,tmp,f))
    for f,fn in shots: sc.append('shot %d %s'%(f,fn))
    sc.sort(key=lambda l:int(l.split()[1]))
    sc.append('end %d'%frames)
    open(tmp+'/s.txt','w').write('\n'.join(sc)+'\n')
    out=subprocess.run([os.path.join(HERE,'msxemu'),rom or os.path.join(ROOT,'PASTELITO.ROM'),tmp+'/s.txt',str(hz)],capture_output=True,text=True).stdout
    rams={}
    for f in range(dump_from,frames):
        p='%s/r%05d.bin'%(tmp,f)
        if os.path.exists(p): rams[f]=open(p,'rb').read(); os.remove(p)
    return rams,out

class RV:
    def __init__(self,ram,S): self.r=ram; self.S=S
    def b(self,name,off=0): return self.r[self.S[name]+off-0xC000]
    def w(self,name):
        v=self.b(name)|(self.b(name,1)<<8)
        return v
    def sw(self,name):
        v=self.w(name); return v-65536 if v>=32768 else v
