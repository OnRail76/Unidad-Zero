import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import os
from uztest import *
import numpy as np
from PIL import Image
def rows_report(png, rows, label):
    a=np.array(Image.open(png).resize((256,192),Image.NEAREST)).astype(int).sum(2)
    bad=[]
    for r in rows:
        band=a[r*8:r*8+8]
        cols=np.where(band.max(0)>60)[0]
        if len(cols)==0: continue
        l,rr=cols[0],255-cols[-1]
        if abs(l-rr)>6: bad.append((r,int(l),int(rr)))
    print(label,'filas descentradas:',bad if bad else 'ninguna')
p=run([(5,'keys','.')],40,shots=[(30,'c_titulo')])[2]
rows_report(p[0],[0,7,9,11,12,14,15,17,19,21,23],'título')
ev=[poke(10,'dbg_inv',1),(30,'keys','F'),(32,'keys','.'),poke(50,'shield',1),poke(50,'has_missile',1),poke(50,'hud_dirty',1)]
p2=run(ev,300,shots=[(290,'c_juego')])[2]
rows_report(p2[0],[1,22],'marcador')
ev=[poke(10,'dbg_phase',5),poke(10,'dbg_inv',1),poke(10,'dbg_fast',1),(30,'keys','F'),(32,'keys','.'),(40,'keys','F'),(300,'keys','UF'),(312,'keys','F'),
    poke(2000,'boss_hp',0),poke(2001,'boss_state',4),poke(2001,'boss_timer',10)]   # Titanio vencido a la fuerza
p3=run(ev,2400,shots=[(2390,'c_victoria')])[2]
rows_report(p3[0],[4,7,9,11,14,17,21],'victoria')
montage(p+p2+p3,os.path.join(ROOT,'build','centrado.png'),cols=3)
