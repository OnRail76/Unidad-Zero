#!/usr/bin/env python3
# Musica original de Pastelito y efectos -> src/music.inc
import os, re
HERE=os.path.dirname(os.path.abspath(__file__))
CLOCK=1789773
NAMES={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def note_num(tok):
    m=re.match(r'^([A-G])([#b]?)(\d)$',tok)
    n=NAMES[m.group(1)]+({'#':1,'b':-1}.get(m.group(2),0))
    return (int(m.group(3))-1)*12+n
def periods():
    out=[]
    for k in range(96):
        f=32.703*2**(k/12)
        p=round(CLOCK/(16*f))
        out.append(min(p,4095))
    return out

def seq(txt,unit):
    """'C5/2 r/2 ...' -> eventos [(nota|0x60, ticks)]; devuelve lista y total"""
    ev=[];tot=0
    for tok in txt.replace('|',' ').split():
        if '/' in tok: n,d=tok.split('/'); d=int(d)
        else: n,d=tok,2
        t=d*unit
        while t>255: ev.append((0x60 if n=='r' else note_num(n),255)); t-=255
        ev.append((0x60 if n=='r' else note_num(n),t)); tot+=d*unit
    return ev,tot

SONGS=[]  # (nombre, unidad, loop, (instr,floor,mel), (instr,floor,bajo))
def song(name,unit,loop,mel,bass,imel=(12,3,6),ibass=(10,6,5)):
    SONGS.append((name,unit,loop,imel,mel,ibass,bass))

# 0 titulo (una vez)
song('TITLE',4,False,
 'E5/2 G5/2 C6/4 B5/2 A5/2 G5/4 | E5/2 F5/2 G5/2 A5/2 G5/4 E5/4 | D5/2 E5/2 F5/4 E5/2 D5/2 C5/4 | D5/2 G4/2 B4/2 D5/2 C5/8 '
 '| E5/2 G5/2 C6/4 D6/2 C6/2 B5/4 | A5/2 B5/2 C6/2 A5/2 G5/4 E5/4 | F5/2 E5/2 D5/2 G5/2 E5/2 D5/2 C5/4 | G5/2 B5/2 D6/2 B5/2 C6/8',
 'C3/4 G3/4 C3/4 G3/4 | F3/4 C4/4 F3/4 C4/4 | G3/4 D4/4 G3/4 B3/4 | G3/4 G2/4 C3/8 '
 '| C3/4 G3/4 E3/4 G3/4 | F3/4 C4/4 C3/4 E3/4 | F3/4 G3/4 C3/4 E3/4 | G3/4 G2/4 C3/8')
# 1 recepcion (Fa mayor, marcha)
song('ZONE1',5,True,
 'F5/2 A5/2 C6/2 A5/2 | Bb5/4 G5/4 | E5/2 G5/2 Bb5/2 G5/2 | A5/4 F5/4 | F5/2 A5/2 C6/2 D6/2 | C6/2 Bb5/2 A5/2 G5/2 | A5/2 G5/2 F5/2 E5/2 | F5/6 r/2 '
 '| D5/2 F5/2 A5/2 F5/2 | G5/4 E5/4 | C5/2 E5/2 G5/2 E5/2 | F5/4 C5/4 | Bb4/2 D5/2 F5/2 Bb5/2 | A5/2 G5/2 F5/2 E5/2 | D5/2 E5/2 F5/2 G5/2 | C6/6 r/2',
 'F3/4 C4/4 | Bb2/4 F3/4 | C3/4 G3/4 | F3/4 C3/4 | F3/4 A3/4 | Bb2/4 C3/4 | C3/4 G2/4 | F3/4 F2/4 '
 '| D3/4 A3/4 | C3/4 G3/4 | C3/4 E3/4 | F3/4 C3/4 | Bb2/4 F3/4 | F3/4 C3/4 | Bb2/4 C3/4 | C3/4 C2/4')
# 2 obrador (Sol mayor, saltarin)
def rf(root,fifth,octv): return '%s/2 %s/2 %s/2 %s/2'%(root,fifth,octv,fifth)
song('ZONE2',4,True,
 'G4/2 B4/2 D5/2 G5/2 | F#5/2 D5/2 A4/4 | E5/2 G5/2 E5/2 C5/2 | D5/6 r/2 | G5/2 F#5/2 E5/2 D5/2 | C5/2 E5/2 A5/4 | B5/2 A5/2 G5/2 F#5/2 | G5/6 r/2 '
 '| E5/3 E5/1 D5/2 C5/2 | B4/2 C5/2 D5/4 | C5/3 C5/1 B4/2 A4/2 | G4/2 A4/2 B4/4 | E5/2 F#5/2 G5/2 A5/2 | B5/2 G5/2 E5/4 | A5/2 G5/2 F#5/2 E5/2 | D5/6 r/2',
 ' '.join([rf('G2','D3','G3'),rf('D3','A3','D4'),rf('C3','G3','C4'),rf('D3','A3','D4'),rf('E3','B3','E4'),rf('A2','E3','A3'),rf('D3','A3','D4'),rf('G2','D3','G3'),
           rf('C3','G3','C4'),rf('G2','D3','G3'),rf('A2','E3','A3'),rf('E3','B3','E4'),rf('C3','G3','C4'),rf('E3','B3','E4'),rf('D3','A3','D4'),rf('D3','A3','D4')]),
 imel=(12,2,5))
# 3 chocolateria (La menor, groove)
song('ZONE3',5,True,
 'A4/3 C5/1 E5/2 A5/2 | G5/2 E5/2 D5/4 | C5/3 D5/1 E5/2 G5/2 | A5/6 r/2 | A5/2 G5/2 E5/2 D5/2 | C5/2 D5/2 E5/4 | D5/2 C5/2 B4/2 G#4/2 | A4/6 r/2 '
 '| E5/3 F5/1 E5/2 C5/2 | D5/2 B4/2 G4/4 | C5/3 D5/1 C5/2 A4/2 | B4/6 r/2 | C5/2 E5/2 A5/2 C6/2 | B5/2 A5/2 G5/4 | F5/2 E5/2 D5/2 B4/2 | E5/6 r/2',
 ' '.join([rf('A2','E3','A3'),rf('G2','D3','G3'),rf('F2','C3','F3'),rf('A2','E3','A3'),rf('A2','E3','A3'),rf('F2','C3','F3'),rf('E2','B2','E3'),rf('A2','E3','A3'),
           rf('C3','G3','C4'),rf('G2','D3','G3'),rf('F2','C3','F3'),rf('E2','B2','E3'),rf('A2','E3','A3'),rf('E2','B2','E3'),rf('D3','A3','D4'),rf('E2','B2','E3')]),
 imel=(12,3,5))
# 4 congelacion (Mi menor, arpegios helados)
song('ZONE4',4,True,
 'E5/1 r/1 B5/1 r/1 G5/1 r/1 B5/1 r/1 | E6/2 D6/2 B5/4 | C6/1 r/1 G5/1 r/1 E5/1 r/1 G5/1 r/1 | A5/2 B5/2 G5/4 | D6/1 r/1 A5/1 r/1 F#5/1 r/1 A5/1 r/1 | B5/2 A5/2 F#5/4 | G5/2 F#5/2 E5/2 D#5/2 | E5/6 r/2 '
 '| G5/1 r/1 B5/1 r/1 D6/1 r/1 B5/1 r/1 | C6/2 B5/2 A5/4 | F#5/1 r/1 A5/1 r/1 C6/1 r/1 A5/1 r/1 | B5/2 A5/2 G5/4 | E5/1 r/1 G5/1 r/1 B5/1 r/1 E6/1 r/1 | D6/2 C6/2 B5/4 | C6/2 B5/2 A5/2 F#5/2 | B5/6 r/2',
 'E2/4 B2/4 | E2/4 B2/4 | C3/4 G2/4 | C3/4 G2/4 | D3/4 A2/4 | D3/4 A2/4 | B2/4 F#3/4 | E2/4 B2/4 '
 '| G2/4 D3/4 | A2/4 E3/4 | D3/4 A2/4 | G2/4 D3/4 | E2/4 B2/4 | G2/4 D3/4 | A2/4 D3/4 | B2/4 B2/4',
 imel=(11,2,4))
# 5 expedicion galactica (Re dorico)
song('ZONE5',5,True,
 'D5/2 A5/2 G5/2 A5/2 | F5/2 E5/2 D5/4 | C5/2 G5/2 F5/2 G5/2 | E5/6 r/2 | D5/2 F5/2 A5/2 C6/2 | B5/2 A5/2 G5/4 | F5/2 G5/2 E5/2 C5/2 | D5/6 r/2 '
 '| A5/3 G5/1 F5/2 A5/2 | G5/2 F5/2 E5/4 | G5/3 F5/1 E5/2 G5/2 | F5/2 E5/2 D5/4 | B4/2 D5/2 G5/2 B5/2 | A5/2 G5/2 F5/4 | E5/2 F5/2 G5/2 E5/2 | A5/6 r/2',
 ' '.join([rf('D2','A2','D3'),rf('D2','A2','D3'),rf('C3','G3','C4'),rf('C3','G3','C4'),rf('D2','A2','D3'),rf('G2','D3','G3'),rf('C3','G3','C4'),rf('D2','A2','D3'),
           rf('D2','A2','D3'),rf('C3','G3','C4'),rf('C3','G3','C4'),rf('D2','A2','D3'),rf('G2','D3','G3'),rf('D2','A2','D3'),rf('C3','G3','C4'),rf('A2','E3','A3')]),
 imel=(12,3,5))
# 6 fase completada (una vez, ~50 ticks)
song('CLEAR',4,False,'C5/1 E5/1 G5/1 C6/3 G5/1 C6/5','C3/2 G3/2 C4/2 r/1 C3/5',imel=(13,2,4),ibass=(11,3,4))
# 7 game over
song('GAMEOVER',6,False,'G4/3 F#4/3 F4/3 E4/6 r/1 E4/1 C4/8','C3/3 B2/3 Bb2/3 A2/6 r/1 G2/1 C2/8',imel=(11,4,4),ibass=(10,5,3))
# 8 victoria (final)
song('VICTORY',5,False,
 'C5/2 C5/1 C5/1 E5/2 G5/2 | C6/4 G5/2 E5/2 | F5/2 A5/2 C6/2 A5/2 | G5/8 | E5/2 G5/2 C6/2 E6/2 | D6/2 B5/2 G5/2 B5/2 | C6/8 | r/8',
 'C3/2 G3/2 C3/2 G3/2 | C3/2 G3/2 E3/2 G3/2 | F3/2 C4/2 F3/2 C4/2 | G3/2 D4/2 G3/2 B3/2 | C3/2 G3/2 E3/2 G3/2 | G3/2 D4/2 G2/2 B2/2 | C3/8 | r/8')
# 9 muerte (jingle corto)
song('DEATH',4,False,'B4/1 A#4/1 A4/1 G#4/1 G4/2 F4/2 C4/4','E3/2 D#3/2 D3/2 C3/6',imel=(13,2,3),ibass=(11,3,3))

# ---------------- efectos ----------------
SFX=[]  # (nombre, prioridad, frames[(lo,hi,vol)])
def tone(p,v): return (p&255,(p>>8)&15,v)
def noise(n,v): return (n&31,0x80,v)
SFX.append(('JUMP',1,[tone(int(320-k*28),12-k//2) for k in range(8)]))
SFX.append(('CANDY',3,[tone(110,13),tone(110,12),tone(82,13),tone(82,12),tone(82,9),tone(82,6)]))
SFX.append(('STOMP',4,[noise(12,14),noise(14,12),tone(500,12),tone(560,10),tone(640,8),tone(720,6)]))
SFX.append(('WARN',5,[tone(180,10),tone(180,10),tone(180,0),tone(180,0),tone(180,10),tone(180,10)]))
SFX.append(('DEATH',6,[tone(200+k*30,13-k//3) for k in range(30)]+[noise(20,8),noise(24,6),noise(28,4)]))
SFX.append(('SPRING',2,[tone(600-k*45+(k%2)*60,13-k//2) for k in range(10)]))
SFX.append(('EXTRA',4,[tone(p,13) for p in (213,213,169,169,142,142,107,107,107)]+[tone(107,9),tone(107,6)]))
SFX.append(('MENU',1,[tone(150,11),tone(150,9),tone(100,8)]))
SFX.append(('CRUMBLE',1,[noise(25,7),noise(28,6),noise(31,5),noise(31,3)]))
SFX.append(('CHEAT',4,[tone(p,12) for p in (300,250,200,150,100,80)]))
SFX.append(('PAUSE',1,[tone(250,10),tone(250,0),tone(180,10),tone(180,8)]))

def emit(path):
    o=['; generado por tools/music.py - no editar']
    for k,s in enumerate(SONGS): o.append('MUS_%s equ %d'%(s[0],k))
    for k,s in enumerate(SFX): o.append('SFX_%s equ %d'%(s[0],k))
    o.append('note_periods:')
    p=periods()
    for k in range(0,96,12): o.append('  dw '+','.join(str(x) for x in p[k:k+12]))
    o.append('song_table:')
    for s in SONGS: o.append('  dw musd_%s_a,musd_%s_b'%(s[0].lower(),s[0].lower()))
    for (name,unit,loop,im,mel,ib,bass) in SONGS:
        ea,ta=seq(mel,unit); eb,tb=seq(bass,unit)
        if ta!=tb: raise SystemExit('cancion %s: duracion melodia %d != bajo %d'%(name,ta,tb))
        for ch,(ins,ev) in (('a',(im,ea)),('b',(ib,eb))):
            vol,dec,floor=ins
            b=[(vol<<4)|dec,floor]
            for n,d in ev: b+=[n,d]
            b.append(0xFF if loop else 0xFE)
            o.append('musd_%s_%s:'%(name.lower(),ch))
            for k in range(0,len(b),24): o.append('  db '+','.join(str(x) for x in b[k:k+24]))
    o.append('sfx_prio:')
    o.append('  db '+','.join(str(s[1]) for s in SFX))
    o.append('sfx_table:')
    o.append('  dw '+','.join('sfxd_%s'%s[0].lower() for s in SFX))
    for (name,pri,fr) in SFX:
        b=[]
        for f in fr: b+=list(f)
        b+=[0,0,0xFF]
        o.append('sfxd_%s:'%name.lower())
        for k in range(0,len(b),24): o.append('  db '+','.join(str(x) for x in b[k:k+24]))
    open(path,'w').write('\n'.join(o)+'\n')

if __name__=='__main__':
    emit(os.path.join(HERE,'..','src','music.inc'))
    print('musica OK')
