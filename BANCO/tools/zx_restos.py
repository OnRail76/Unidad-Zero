#!/usr/bin/env python3
"""Busca restos en pantalla (Spectrum): en varios cuadros quita todos los sprites, disparos y mensajes,
pausa, y compara la pantalla con el fondo que debería verse (anillo + desplazamiento fino).
Uso: zx_restos.py fase   ->  (cuadro, desplazamiento, celdas con restos, primeras celdas)"""
import subprocess,sys,os
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
sym={l.split()[1]:int(l.split()[0],16) for l in open(os.path.join(ROOT,'build/uzzx.sym'))}
def check(ph, frames, keys, inv=1):
    lines=[f'poke 5 dbg_inv={inv}\n',f'poke 5 dbg_phase={ph}\n','keys 70 F\n']+keys
    res=[]
    for N in frames:
        L=list(lines)
        for a in range(5): L.append(f'poke {N} enemies+{a*16}=ff\n')
        for a in range(6): L.append(f'poke {N} bullets+{a*10}=0\n')
        for a in range(3): L.append(f'poke {N} shots+{a*8}=0\n')
        for a in range(4): L.append(f'poke {N} expls+{a*4}=0\n')
        L+= [f'poke {N} cap_act=0\n',f'poke {N} mis_act=0\n',f'poke {N} paused=1\n',f'poke {N} msg_ptr=0\n',f'poke {N} msg_ptr+1=0\n',
             f'ram {N+12} /tmp/dbr.bin\n',f'shot {N+12} /tmp/dbr.ppm\n',f'end {N+13}\n']
        L=[l for l in L if not (l.startswith('keys') and int(l.split()[1])>=N)]
        open('/tmp/dbr.txt','w').write(''.join(L))
        subprocess.run([sys.executable,os.path.join(ROOT,'tools/zxrun.py'),'/tmp/dbr.txt'],capture_output=True)
        m=open('/tmp/dbr.bin','rb').read()
        head=m[sym['zx_head']]; fine=m[sym['fine']]; nt=sym['nt_buf']
        px=m[sym['px']+1]; py=m[sym['py']+1]
        tgl=sym['tgl_page']; tgh=tgl+256
        bad=[]
        for r in range(18):
            R=r+3
            for c in range(1,31):
                p=(head+c)&31; ta=m[nt+r*32+p]; tb=m[nt+r*32+((p+1)&31)]
                ga=m[tgl+ta]|(m[tgh+ta]<<8); gb=m[tgl+tb]|(m[tgh+tb]<<8)
                # robot area skip
                if c*8+8>px-8 and c*8<px+24 and r*8+8>py-8 and r*8<py+24: continue
                for l in range(8):
                    exp=((m[ga+l]<<fine)|(m[gb+l]>>(8-fine)))&255 if fine else m[ga+l]
                    y=R*8+l; a=0x4000|((y&0xC0)<<5)|((y&7)<<8)|((y&0x38)<<2)|c
                    if m[a]!=exp: bad.append((r,c)); break
        res.append((N,fine,len(bad),bad[:12]))
    return res
if __name__=='__main__':
    ph=int(sys.argv[1])
    keys=['keys 75 RF\n','keys 200 UF\n','keys 260 DF\n','keys 330 RMF\n','keys 420 UMF\n','keys 500 DF\n','keys 600 LF\n','keys 700 RF\n']
    for r in check(ph, [301,402,503,604,705,806,907], keys): print(r)
