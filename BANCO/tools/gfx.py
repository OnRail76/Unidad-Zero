#!/usr/bin/env python3
# Genera src/gfx.inc: tiles 8x8 (patron+color), sprites 16x16, fuentes y logotipo.
import json, os
HERE=os.path.dirname(os.path.abspath(__file__))
G=json.load(open(os.path.join(HERE,'gfx.json')))
BG=1   # fondo oscuro explicito

def rows8(lst): return [l.ljust(8,'.')[:8] for l in lst]
def pat_bytes(rows):
    return [int(''.join('1' if c!='.' else '0' for c in r),2) for r in rows]

tiles={}   # id -> (rows, colors[8]) ; color byte = fg<<4|bg ; 'Z' zona, 'z' zona oscura
def T(i,rows,fg,bg=BG):
    rows=rows8(rows)
    assert len(rows)==8,(i,rows)
    if not isinstance(fg,list): fg=[fg]*8
    if not isinstance(bg,list): bg=[bg]*8
    tiles[i]=(rows,list(zip(fg,bg)))

# ---------------- fuente ----------------
FONT={
' ':['','','','','','','',''],
'0':['.####.','##..##','##.###','######','###.##','##..##','.####.'],
'1':['..##..','.###..','..##..','..##..','..##..','..##..','.####.'],
'2':['.####.','##..##','....##','..###.','.##...','##....','######'],
'3':['.####.','##..##','....##','..###.','....##','##..##','.####.'],
'4':['...##.','..###.','.####.','##.##.','######','...##.','...##.'],
'5':['######','##....','#####.','....##','....##','##..##','.####.'],
'6':['.####.','##....','#####.','##..##','##..##','##..##','.####.'],
'7':['######','....##','...##.','..##..','.##...','.##...','.##...'],
'8':['.####.','##..##','##..##','.####.','##..##','##..##','.####.'],
'9':['.####.','##..##','##..##','.#####','....##','...##.','.###..'],
'A':['..##..','.####.','##..##','##..##','######','##..##','##..##'],
'B':['#####.','##..##','##..##','#####.','##..##','##..##','#####.'],
'C':['.####.','##..##','##....','##....','##....','##..##','.####.'],
'D':['####..','##.##.','##..##','##..##','##..##','##.##.','####..'],
'E':['######','##....','##....','#####.','##....','##....','######'],
'F':['######','##....','##....','#####.','##....','##....','##....'],
'G':['.####.','##..##','##....','##.###','##..##','##..##','.#####'],
'H':['##..##','##..##','##..##','######','##..##','##..##','##..##'],
'I':['.####.','..##..','..##..','..##..','..##..','..##..','.####.'],
'J':['...###','....##','....##','....##','##..##','##..##','.####.'],
'K':['##..##','##.##.','####..','###...','####..','##.##.','##..##'],
'L':['##....','##....','##....','##....','##....','##....','######'],
'M':['##...##','###.###','#######','##.#.##','##...##','##...##','##...##'],
'N':['##..##','###.##','######','######','##.###','##..##','##..##'],
'O':['.####.','##..##','##..##','##..##','##..##','##..##','.####.'],
'P':['#####.','##..##','##..##','#####.','##....','##....','##....'],
'Q':['.####.','##..##','##..##','##..##','##.###','##..##','.###.#'],
'R':['#####.','##..##','##..##','#####.','####..','##.##.','##..##'],
'S':['.####.','##..##','##....','.####.','....##','##..##','.####.'],
'T':['######','..##..','..##..','..##..','..##..','..##..','..##..'],
'U':['##..##','##..##','##..##','##..##','##..##','##..##','.####.'],
'V':['##...##','##...##','.##.##.','.##.##.','..###..','..###..','...#...'],
'W':['##...##','##...##','##...##','##.#.##','#######','###.###','##...##'],
'X':['##..##','##..##','.####.','..##..','.####.','##..##','##..##'],
'Y':['##..##','##..##','##..##','.####.','..##..','..##..','..##..'],
'Z':['######','....##','...##.','..##..','.##...','##....','######'],
'!':['..##..','..##..','..##..','..##..','..##..','......','..##..'],
'¡':['..##..','......','..##..','..##..','..##..','..##..','..##..'],
'?':['.####.','##..##','....##','...##.','..##..','......','..##..'],
'¿':['..##..','......','..##..','.##...','##....','##..##','.####.'],
'.':['','','','','','..##..','..##..'],
',':['','','','','..##..','..##..','.##...'],
':':['','..##..','..##..','','..##..','..##..',''],
'-':['','','','.####.','','',''],
'/':['.....#','....##','...##.','..##..','.##...','##....','#.....'],
"'":['..##..','..##..','.##...','','','',''],
'*':['','.#..#.','..##..','######','..##..','.#..#.',''],
'(':['...##.','..##..','.##...','.##...','.##...','..##..','...##.'],
')':['.##...','..##..','...##.','...##.','...##.','..##..','.##...'],
'+':['','..##..','..##..','######','..##..','..##..',''],
'=':['','','######','','######','',''],
'<':['...##.','..##..','.##...','##....','.##...','..##..','...##.'],
'>':['.##...','..##..','...##.','....##','...##.','..##..','.##...'],
'©':['.####.','#....#','#.##.#','#.#..#','#.##.#','#....#','.####.'],
'Á':['...##.', '..##..', '.####.', '##..##', '##..##', '######', '##..##', '##..##'],
'É':['...##.', '######', '##....', '##....', '#####.', '##....', '##....', '######'],
'Í':['...##.', '.####.', '..##..', '..##..', '..##..', '..##..', '..##..', '.####.'],
'Ó':['...##.', '.####.', '##..##', '##..##', '##..##', '##..##', '##..##', '.####.'],
'Ú':['...##.', '##..##', '##..##', '##..##', '##..##', '##..##', '##..##', '.####.'],
'Ñ':['.##.#.', '##..##', '###.##', '######', '######', '##.###', '##..##', '##..##'],
'"':['.##.##','.##.##','.#..#.','','','',''],
}
# codigos: ASCII directo; acentos en huecos
REMAP={'Á':'[','É':'\\','Í':']','Ó':'^','Ú':'_','Ñ':'@','¡':'#','¿':'$','©':'&'}
def glyph_rows(rows):
    out=[]
    for r in (rows+['']*8)[:8]:
        r=r.ljust(7,'.')[:7]
        out.append(r+'.')
    # desplazar 1 px a la derecha si cabe (centrado)
    return out
FONT_A=32; FONT_B=192
gA=[15,15,15,11,11,11,10,10]       # blanco -> amarillo
gB=[9,9,9,8,8,8,6,6]               # rosa -> rojo
for ch,rows in FONT.items():
    code=ord(REMAP.get(ch,ch))
    assert 32<=code<96,ch
    gr=glyph_rows(rows)
    T(FONT_A+code-32,gr,gA)
    T(FONT_B+code-32,gr,gB)

# ---------------- tiles de juego ----------------
T_EMPTY=0
ids={}
def tid(name,i): ids[name]=i; return i
n=96
def nxt(name):
    global n
    ids[name]=n; n+=1; return n-1
Z='Z'  # color de zona (se resuelve por zona)
zone_tiles=[]   # (id, row) que usan color de zona
def TZ(i,rows,fg,bg=BG):
    T(i,rows,fg,bg);
plat=G['t_plat']
T(nxt('PLAT'),plat,[Z,Z,Z,'z','z','z','z','z'])
T(nxt('PLATL'),['.#######','########','........','###.####','###.####','###.####','###.####','.##.####'],[Z,Z,Z,'z','z','z','z','z'])
T(nxt('PLATR'),['#######.','########','........','###.####','###.####','###.####','###.####','###.###.'],[Z,Z,Z,'z','z','z','z','z'])
T(nxt('ONEWAY'),['########','#.#.#.#.','.#.#.#.#','','','','',''],[Z,'z','z',BG,BG,BG,BG,BG])
T(nxt('WALL'),['###.####','###.####','........','#######.','#######.','#######.','........','###.####'],'z')
lad=G['t_ladder']
T(nxt('LADDER'),lad,14)
T(nxt('LADTOP'),['########','########','.#....#.','.######.','.#....#.','.#....#.','.######.','.#....#.'],[Z,Z,14,14,14,14,14,14])
beltA=['########','.#..#...','..#..#..','...#..#.','.##.##..','########','','']
# cintas: 4 tiles animados (lenta izq, lenta der, rapida izq, rapida der)
BELT_FR=[['########','#.##.##.','.##.##.#','########','.#....#.','#.#..#.#','.#....#.',''],
         ['########','##.##.##','#.##.##.','########','.#....#.','#.#..#.#','.#....#.',''],
         ['########','.##.##.#','##.##.##','########','.#....#.','#.#..#.#','.#....#.','']]
def mirror(rows): return [r[::-1] for r in rows]
bcol=[11,11,11,11,14,14,14,BG]
fcol=[9,9,9,9,14,14,14,BG]
for nm,col in (('BELTL',bcol),('BELTR',bcol),('FBELTL',fcol),('FBELTR',fcol)):
    T(nxt(nm),BELT_FR[0],col)
T(nxt('ICE'),G['t_ice'],[15,7,7,7,7,7,7,5])
T(nxt('CRUMBLE'),G['t_crumble'],10)
T(nxt('CRACK'),['#.#..#.#','.#.#..#.','#..#.#..','.#..#..#','#.#..#.#','..#.#..#','.#..#.#.','#..#..#.'],[10,10,10,10,4,4,4,4])
T(nxt('SPRING'),G['t_spring'],[2,2,12,12,12,12,12,2])
T(nxt('SPRING2'),['','','','########','.##.....','...###..','.###....','########'],[2,2,2,2,12,12,12,2])
T(nxt('PIT'),G['t_pit'],[8,8,8,8,6,6,6,6])
T(nxt('PRESS_H'),['########','#......#','#.####.#','#.#..#.#','#.####.#','#......#','########','..####..'],[14,14,8,8,8,14,14,14])
T(nxt('PRESS_W'),['########','#......#','#.####.#','#.####.#','#.####.#','#......#','########','..####..'],[14,14,9,9,9,14,14,14])
T(nxt('PRESS_R'),['..#..#..','..#..#..','..#..#..','..#..#..','..#..#..','..#..#..','..#..#..','..#..#..'],14)
T(nxt('PRESS_HEAD'),['..#..#..','..#..#..','.######.','########','########','########','########','#.#.#.#.'],[14,14,8,8,8,8,6,6])
T(nxt('VENT'),['########','#.#..#.#','########','#.#.#.#.','.#.#.#.#','########','###.####','###.####'],[14,14,14,4,4,'z','z','z'])
steam=G['t_steam']
T(nxt('STEAM1'),steam,[15,7,7,15,7,7,15,7])
T(nxt('STEAM2'),mirror(steam[4:]+steam[:4]),[7,15,7,7,15,7,7,15])
T(nxt('PUFF'),['','','','..#.....','.###.#..','..#.###.','.###.#..','########'],[BG,BG,BG,14,14,14,14,14])
T(nxt('WARN'),G['t_warn'],[11,11,11,11,11,11,11,11])
# elevador: 3 filas de grosor (2 claras + 1 oscura) desplazadas 0..7 px
for o in range(8):
    rows=['']*8; col=[BG]*8
    for k,(pat,c) in enumerate((('########',15),('########',14),('#.#.#.#.',14))):
        y=o+k
        if y<8: rows[y]=pat; col[y]=c
    T(nxt('LIFTU%d'%o),rows,col)
for o in range(8):
    rows=['']*8; col=[BG]*8
    for k,(pat,c) in enumerate((('########',15),('########',14),('#.#.#.#.',14))):
        y=o+k-8
        if 0<=y<8: rows[y]=pat; col[y]=c
    T(nxt('LIFTD%d'%o),rows,col)
cand=[('c_car1',13),('c_gal1',10),('c_bom1',6),('c_car2',7),('c_gal2',11),('c_bom2',9)]
for k,(nm,c) in enumerate(cand):
    T(nxt('CANDY%d'%k),G[nm],c)
T(nxt('LIFEICON'),['...##...','.######.','##.##.##','########','#.####.#','.######.','.##..##.',''],11)
# decoracion de fondo (oscura, no parece plataforma ni dulce)
T(nxt('DECO1'),['','','...#....','..#.#...','...#....','','',''],4)
T(nxt('DECO2'),['#.......','#.......','#.......','#.......','#.......','#.......','#.......','#.......'],4)
T(nxt('DECO3'),['........','.#......','........','........','.....#..','........','........','........'],4)
T(nxt('DECO4'),['##.##.##','........','','','','','',''],4)
# 16 tiles de cuadrantes para el logotipo (bloques 4x4) con degradado
LOGO=n
grad=[15,11,11,10,10,9,9,8]
for q in range(16):
    rows=[]
    for y in range(8):
        top=y<4
        l=(q>>(3 if top else 1))&1; r=(q>>(2 if top else 0))&1
        rows.append(('####' if l else '....')+('####' if r else '....'))
    T(n,rows,grad); n+=1
# marco del titulo
T(nxt('FRAME_H'),['','','########','########','','','',''],[BG,BG,13,9,BG,BG,BG,BG])
T(nxt('STAR'),['','...#....','..###...','.#####..','..###...','...#....','',''],[BG,15,11,11,11,15,BG,BG])
assert n<=FONT_B, n

# ---------------- sprites ----------------
SPR=['p_idle','p_runA','p_runB','p_runC','p_jump','p_fall','p_hit','p_dead',
     'm_idle','m_a','m_b','m_ko','r_idle','r_a','r_b','r_ko','j_idle','j_a','j_b','j_ko']
def spr_bytes(rows):
    rows=[r.ljust(16,'.') for r in rows]
    out=[]
    for half in (0,8):
        for y in range(16):
            out.append(int(''.join('1' if c!='.' else '0' for c in rows[y][half:half+8]),2))
    return out

ZONECOL=[(13,13),(11,10),(9,6),(15,7),(5,4)]   # (claro, oscuro) por zona: recepcion, obrador, chocolateria, congelacion, expedicion

def emit(path):
    o=[]
    o.append('; generado por tools/gfx.py - no editar')
    for k,v in ids.items(): o.append('T_%s equ %d'%(k,v))
    o.append('T_LOGO equ %d'%LOGO)
    o.append('FONT_A equ %d'%(FONT_A-32))
    o.append('FONT_B equ %d'%(FONT_B-32))
    o.append('NUM_SPR equ %d'%len(SPR))
    for k,nm in enumerate(SPR): o.append('S_%s equ %d'%(nm.upper(),k))
    # patrones: rango contiguo 0..maxid
    maxid=max(tiles)+1
    o.append('NUM_TILES equ %d'%maxid)
    o.append('tile_pat:')
    zonelist=[]
    pats=[];cols=[]
    for i in range(maxid):
        rows,cl=tiles.get(i,(['']*8,[(BG,BG)]*8))
        pats+=pat_bytes(rows8(rows))
        for r,(f,b) in enumerate(cl):
            if f in ('Z','z') or b in('Z','z'): zonelist.append((i,r,f,b)); cols.append((1<<4)|BG)
            else: cols.append((f<<4)|b)
    def dbl(name,data):
        o.append(name+':' if name else '')
        for k in range(0,len(data),16): o.append('  db '+','.join('%d'%x for x in data[k:k+16]))
    dbl('',pats)
    dbl('tile_col',cols)
    # tabla de colores de zona: para cada zona, lista (offset de color, valor)
    o.append('NUM_ZONEFIX equ %d'%len(zonelist))
    o.append('zone_fix_ofs:')
    o.append('  dw '+','.join('%d'%(i*8+r) for (i,r,f,b) in zonelist))
    o.append('zone_fix_val:')
    for zl,zd in ZONECOL:
        vals=[]
        for (i,r,f,b) in zonelist:
            fc={'Z':zl,'z':zd}.get(f,f); bc={'Z':zl,'z':zd}.get(b,b)
            vals.append((fc<<4)|bc)
        o.append('  db '+','.join('%d'%v for v in vals))
    o.append('spr_pat:')
    for nm in SPR:
        dbl('',spr_bytes(G[nm]))
    o.append('spr_pat_end:')
    # patrones de cinta (3 fases) para animacion
    o.append('belt_frames:')
    for fr in BELT_FR: dbl("",pat_bytes(rows8(fr)))
    o.append('belt_frames_m:')
    for fr in BELT_FR: dbl("",pat_bytes(mirror(rows8(fr))))
    open(path,'w').write('\n'.join(o)+'\n')
    return ids

def text_bytes(s):
    out=[]
    for ch in s.upper():
        ch=REMAP.get(ch,ch)
        if ch not in [chr(c) for c in range(32,96)]: raise ValueError('glifo '+ch)
        out.append(ord(ch))
    return out

# logotipo PASTELITO 5x7 escalado: cada 'pixel' = 4x4 -> cuadrantes
LOGOFONT={k:FONT[k] for k in 'PASTELITO'}
def logo_names(word='PASTELITO'):
    # devuelve matriz de filas de tiles (alto 4 tiles = 7 pix*4=28 px -> 4 tiles)
    W=len(word)*7-1
    bits=[[0]*(W+1) for _ in range(8)]
    for k,ch in enumerate(word):
        g=FONT[ch]
        for y,r in enumerate(g):
            r=r.ljust(7,'.')
            for x in range(7):
                if x<len(r) and r[x]=='#': bits[y][k*7+x]=1
    cols=(W+2)//2; rws=4
    out=[]
    for ty in range(rws):
        row=[]
        for tx in range(cols):
            def b(y,x): return bits[y][x] if y<8 and x<len(bits[0]) else 0
            q=(b(2*ty,2*tx)<<3)|(b(2*ty,2*tx+1)<<2)|(b(2*ty+1,2*tx)<<1)|b(2*ty+1,2*tx+1)
            row.append(LOGO+q)
        out.append(row)
    return out

if __name__=='__main__':
    emit(os.path.join(HERE,'..','src','gfx.inc'))
    print('tiles hasta',max(tiles))
