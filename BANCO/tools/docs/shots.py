import sys; sys.path.insert(0,'tools')
from PIL import Image
import importlib
OUT='build/docs/shots/'
def take(mod, prefix, fire='F', right='R'):
    T=importlib.import_module(mod)
    out,R,p=T.run([],120,shots=((110,prefix+'_title'),)); Image.open(p[0]).save(OUT+prefix+'_title.png')
    for ph in (1,2,3,4,5):
        ev=[T.poke(10,'dbg_inv',1),T.poke(10,'dbg_phase',ph),(100,'keys',fire),(105,'keys','.'),(110,'keys',right+fire),(300,'keys','U'+fire),(500,'keys','D'+fire)]
        out,R,p=T.run(ev,701,shots=((700,prefix+'_ph%d'%ph),)); Image.open(p[0]).save(OUT+prefix+'_ph%d.png'%ph)
    for ph in (1,5):
        ev=[T.poke(10,'dbg_inv',1),T.poke(10,'dbg_phase',ph),T.poke(10,'dbg_fast',1),(100,'keys',fire),(105,'keys','.'),(110,'keys',fire),(300,'keys','U'+fire),(330,'keys',fire)]
        out,R,p=T.run(ev,1000,shots=((950,prefix+'_boss%d'%ph),)); Image.open(p[0]).save(OUT+prefix+'_boss%d.png'%ph)
take('c64test','c64')
take('cpctest','cpc')
take('uztest','msx')
