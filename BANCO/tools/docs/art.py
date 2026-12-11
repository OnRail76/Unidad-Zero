import sys, re
sys.path.insert(0,'neutral'); sys.path.insert(0,'tools')
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import palettes as P, platform_render as R, sprites as S
OUT='build/docs/img/'
def inc(path):
    d={}; cur=None
    for l in open(path):
        m=re.match(r'^([A-Za-z_]\w*):',l)
        if m: cur=m.group(1); d[cur]=[]; continue
        m=re.match(r'^\s+db\s+(.*)',l)
        if m and cur:
            for x in m.group(1).split(','):
                x=x.strip()
                try: d[cur].append(int(x,0) if not x.endswith('h') else int(x[:-1],16))
                except: pass
    return d
FAMS=[('robot','robot_a'),('bat','bat_a'),('wasp','wasp_a'),('wolf','wolf_a'),('scorpion','scorpion_a'),('serpent','serpent_a'),('lion','lion_a'),('flower','flower_a')]
EXTRA=[('ebullet','ebullet'),('capP','capP'),('capS','capS'),('missile','misF'),('shot','shot3')]
def sprite_sheet(plat, keys, scale=6, cols=8, bg=(12,14,22)):
    ims=[R.sprite_image(plat,k,f,scale=scale,bg=bg) for f,k in keys]
    w=max(i.width for i in ims)+12; h=max(i.height for i in ims)+12
    rows=(len(ims)+cols-1)//cols
    g=Image.new('RGB',(cols*w,rows*h),bg)
    for i,im in enumerate(ims): g.paste(im,((i%cols)*w+(w-im.width)//2,(i//cols)*h+(h-im.height)//2))
    return g
# hojas de sprites por máquina (familias con sus dos fotogramas + extras)
allkeys=[]
for f,k in FAMS:
    allkeys += [(f,k),(f,k[:-1]+'b')] if f!='robot' else [(f,'robot_a'),(f,'robot_b'),(f,'robot_c')]
allkeys+=EXTRA
for plat in ('msx','zx','cpc','c64'):
    sprite_sheet(plat,allkeys,cols=7).save(OUT+'spr_%s.png'%plat)
# enemigos para el manual (C64 y MSX lado a lado no; uno por familia en C64)
for f,k in FAMS:
    R.sprite_image('cpc',k,f,scale=8).save(OUT+'fam_%s.png'%f)
for f,k in EXTRA:
    R.sprite_image('cpc',k,f,scale=8).save(OUT+'x_%s.png'%f)
# paletas
def swatches(cols, names=None, size=40):
    g=Image.new('RGB',(len(cols)*size,size),(0,0,0)); d=ImageDraw.Draw(g)
    for i,c in enumerate(cols): d.rectangle((i*size+2,2,i*size+size-3,size-3),fill=tuple(c))
    return g
swatches([P.CPC_HW[k][1] for k in range(27)]).save(OUT+'pal_cpc.png')
swatches([P.C64[k][1] for k in range(16)]).save(OUT+'pal_c64.png')
swatches([P.MSX[k][1] for k in range(1,16)]).save(OUT+'pal_msx.png')
swatches([P.zx_rgb(k,False) for k in range(8)]+[P.zx_rgb(k,True) for k in range(8)]).save(OUT+'pal_zx.png')
# juegos de caracteres del C64 por fase (con sus colores)
C=inc('src/c64_data.inc')
pal=[np.array(P.C64[k][1]) for k in range(16)]
def c64char(pat, colr, d022, d023, sc=6):
    im=np.zeros((8,8,3),np.uint8)
    for y in range(8):
        b=pat[y]
        if colr & 8:
            for x in range(4):
                v=(b>>(6-2*x))&3
                c=[pal[0],pal[d022],pal[d023],pal[colr&7]][v]
                im[y,2*x]=c; im[y,2*x+1]=c
        else:
            for x in range(8):
                im[y,x]=pal[colr&7] if (b>>(7-x))&1 else pal[0]
    return Image.fromarray(im).resize((8*sc,8*sc),Image.NEAREST)
def sheet(chars, cols=16, sc=6, bg=(30,30,40)):
    rows=(len(chars)+cols-1)//cols; s=8*sc+4
    g=Image.new('RGB',(cols*s,rows*s),bg)
    for i,c in enumerate(chars): g.paste(c,((i%cols)*s+2,(i//cols)*s+2))
    return g
regs=C['phase_regs']
for ph in range(1,6):
    chr_=C['ph%d_chr'%ph]; tc=C['ph%d_tcol'%ph]; n=len(tc)
    d022,d023=regs[2*ph-2],regs[2*ph-1]
    sheet([c64char(chr_[8*i:8*i+8],tc[i],d022,d023) for i in range(n)],cols=10).save(OUT+'c64_tiles_ph%d.png'%ph)
cc=C['cen_chr']; ct=C['cen1_tcol']
sheet([c64char(cc[8*i:8*i+8],ct[i],6,12,sc=4) for i in range(len(ct))],cols=18,sc=4).save(OUT+'c64_tiles_cen.png')
tc=C['tit_chr']; tt=C['tit_tcol']
sheet([c64char(tc[8*i:8*i+8],tt[i],8,12,sc=4) for i in range(len(tt))],cols=18,sc=4).save(OUT+'c64_tiles_tit.png')
com=C['chr_common']; cco=C['col_common']
sheet([c64char(com[8*i:8*i+8],cco[i],11,12) for i in range(64)],cols=16).save(OUT+'c64_tiles_common.png')
# MSX: patrones de la fase (Screen 2: 2 colores por fila)
M=inc('src/data.inc')
mp={k:np.array(v[1]) for k,v in P.MSX.items()}; mp[0]=np.array((0,0,0))
def msxtile(pat,col,sc=6):
    im=np.zeros((8,8,3),np.uint8)
    for y in range(8):
        fg,bg=col[y]>>4,col[y]&15
        for x in range(8): im[y,x]=mp[fg if (pat[y]>>(7-x))&1 else bg]
    return Image.fromarray(im).resize((8*sc,8*sc),Image.NEAREST)
for ph in range(1,6):
    pt=M['ph%d_pat'%ph]; cl=M['ph%d_col'%ph]; n=len(pt)//8
    sheet([msxtile(pt[8*i:8*i+8],cl[8*i:8*i+8]) for i in range(n)],cols=10).save(OUT+'msx_tiles_ph%d.png'%ph)
# arte de 1 bit de los jefes
for f in ('core_112x56_1bit.png','leon_112x112_1bit.png'):
    im=Image.open('neutral/arte/'+f).convert('L'); im=im.resize((im.width*4,im.height*4),Image.NEAREST); im.save(OUT+'arte_'+f)
print('ok')
