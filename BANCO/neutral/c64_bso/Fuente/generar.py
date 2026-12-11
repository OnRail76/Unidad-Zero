#!/usr/bin/env python3
"""UNIDAD ZERO - original SID arrangements. Python 3, standard library only."""
from pathlib import Path
import math, struct, json, hashlib
ROOT=Path(__file__).resolve().parents[1]
LOAD=0x2000
CLOCKS={'PAL':(50,985248,4),'NTSC':(60,1022727,8)}
# Instruments: waveform, AD, SR, pulse width. All voices native SID.
INST={'lead':(0x40,0x04,0xb3,0x650),'saw':(0x20,0x04,0xa3,0x800),'bass':(0x40,0x03,0x82,0x9a0),'arp':(0x10,0x03,0x82,0x800),'brass':(0x20,0x13,0xc3,0x800),'kick':(0x10,0x02,0x03,0x800),'snare':(0x80,0x03,0x02,0x800),'hat':(0x80,0x01,0x01,0x800)}
class Song:
 def __init__(self,key,title,loop,seconds): self.key=key;self.title=title;self.loop=loop;self.seconds=seconds;self.notes=[]
 def note(self,ch,t,d,p,inst):
  if p is not None:self.notes.append((ch,t,d,p,inst))
 def events(self,hz,clock):
  N=round(self.seconds*hz); frames=[[] for _ in range(N)]; regs=[0]*25
  def wr(t,r,v,force=False):
   if 0<=t<N and (force or regs[r]!=v): frames[t].append((r,v));regs[r]=v
  # Schedule actions then process in chronological order. Gate off on release;
  # adjacent notes are shortened one tick to permit a real SID retrigger.
  actions=[]
  for ch,t,d,p,inst in self.notes:
   a=round(t*hz); b=min(N-1,max(a+1,round((t+d)*hz)-1))
   if a>=N-1:continue
   actions.append((a,1,ch,p,inst));actions.append((b,0,ch,p,inst))
   if inst=='kick':
    if a+1<b:actions.append((a+1,2,ch,p-12,inst))
   if inst in ('lead','saw','brass') and b-a>=9:
    for k in range(a+5,b,3):actions.append((k,2,ch,p+0.15*math.sin((k-a)*0.82),inst))
  # A release at same frame as next attack comes first.
  for t,kind,ch,p,inst in sorted(actions):
   base=ch*7; wave,ad,sr,pw=INST[inst];freq=min(65535,round(440*2**((p-69)/12)*16777216/clock))
   if kind==0:wr(t,base+4,wave)
   elif kind==1:
    wr(t,base+4,wave);wr(t,base,freq&255);wr(t,base+1,freq>>8);wr(t,base+2,pw&255);wr(t,base+3,pw>>8);wr(t,base+5,ad);wr(t,base+6,sr);wr(t,base+4,wave|1)
   else:wr(t,base,freq&255);wr(t,base+1,freq>>8)
  # First frame always initializes all registers (also for seamless restart).
  frames[0]=[(r,0) for r in range(24)]+[(24,15)]+frames[0]
  # Last tick keeps master volume for release; player silences at one-shot END.
  return frames

def gameplay(key,title,bpm,roots,melodies,mode,bars=16):
 beat=60/bpm;step=beat/2;s=Song(key,title,True,bars*4*beat)
 # Different melodic language per theme; variations A/B/C/D, 4 bars each.
 for bar in range(bars):
  root=roots[bar%len(roots)];section=(bar//4)%4;pat=melodies[(bar+section)%len(melodies)];base=bar*4*beat
  chord=[0,3 if mode!='major' else 4,7,12]
  if root%12 in (11,6) and mode=='minor':chord=[0,4,7,12]
  basspat=([0,0,12,7,0,0,7,12] if section%2==0 else [0,7,12,0,0,12,7,0])
  if mode=='dark':basspat=[0,0,6,0,12,0,7,0]
  for j,off in enumerate(basspat):s.note(1,base+j*step,step*.86,root-24+off,'bass')
  # lead phrasing, actual rests and held notes; section 3 climbs an octave selectively.
  for j,off in enumerate(pat):
   if off is None:continue
   hold=1
   while j+hold<len(pat) and pat[j+hold]=='~':hold+=1
   if off=='~':continue
   shift=12 if section==2 and j>=4 and off<=7 else 0
   s.note(0,base+j*step,step*hold*.94,root+off+shift,'lead' if section%2==0 else 'saw')
  # Third channel alternates arpeggio and drums, never uses a fourth voice.
  q=step/2
  for j in range(16):
   t=base+j*q
   if j in (0,8):s.note(2,t,q*.82,40,'kick')
   elif j in (4,12):s.note(2,t,q*.86,83,'snare')
   elif j in (6,14) and section!=1:s.note(2,t,q*.78,96,'hat')
   else:s.note(2,t,q*.87,root+chord[(j+section)%4]-12,'arp')
 return s

songs=[]
# Preserve both original MSX jingles' melody and harmony, arranged for SID.
s=Song('titulo','Unidad Zero - Title',False,5.40)
mel=[64,64,67,71,76,74,71,67,62,62,66,69,74,73,69,66,60,64,67,72,76,79,76,72,71,69,66,63,64,67,71,76]
bass=[40,52,40,47,40,52,47,52,38,50,38,45,38,50,45,50,36,48,36,43,36,48,43,48,35,47,35,47,40,52,47,52]
harm=[59,55,59,64,67,66,64,59,57,54,57,62,66,64,62,57,55,52,55,60,64,67,64,60,66,63,59,57,59,64,67,71]
for i in range(32):
 t=(i*8 if i<28 else 224+(i-28)*6)/50; d=(8 if i<28 else 6)/50
 s.note(0,t,d,mel[i],'lead');s.note(1,t,d,bass[i],'bass');s.note(2,t,d,harm[i],'arp')
for ch,p,ins in [(0,76,'brass'),(1,40,'bass'),(2,68,'saw')]:s.note(ch,248/50,17/50,p,ins)
songs.append(s)
songs += [gameplay('star_interceptor','Star Interceptor',156,[64,64,60,62,64,67,60,59],[[0,7,12,10,7,3,7,None],[12,'~',10,7,5,7,3,None],[0,3,7,12,14,12,7,3],[7,10,12,'~',10,7,5,2]],'minor'),gameplay('nebula_frontier','Nebula Frontier',144,[57,60,65,67,57,64,65,67],[[12,'~',7,9,12,14,16,None],[7,9,12,16,14,12,9,7],[4,7,9,'~',12,9,7,None],[16,14,12,9,7,'~',4,2]],'major'),gameplay('orbital_siege','Orbital Siege',174,[62,62,58,60,62,65,63,61],[[0,0,6,7,12,10,6,None],[12,10,7,6,3,6,7,0],[0,3,6,7,6,3,0,12],[12,'~',15,13,12,6,3,1]],'dark'),gameplay('boss','Boss - Red Alert',180,[57,57,58,57,60,58,57,56],[[0,1,6,0,12,11,6,1],[12,13,18,12,6,7,3,1],[0,6,0,7,0,6,0,1],[12,11,10,9,6,3,1,0]],'dark',8)]
s=Song('fase_superada','Stage Clear',False,2.52)
for ch,seq,ins in [(0,[(0,7,64),(7,7,67),(14,7,71),(21,7,76),(28,14,79),(42,7,78),(49,7,76),(56,7,71),(63,7,73),(70,7,75),(77,39,76)],'lead'),(2,[(0,14,59),(14,14,64),(28,14,71),(42,14,69),(56,14,66),(70,7,71),(77,39,68)],'brass'),(1,[(0,7,40),(7,7,52),(14,7,47),(21,7,52),(28,14,43),(42,7,45),(49,7,47),(56,14,47),(70,7,47),(77,39,40)],'bass')]:
 for t,d,p in seq:s.note(ch,t/50,d/50,p,ins)
songs.append(s)
s=Song('game_over','Game Over',False,3.8)
for i,(p,b,h) in enumerate([(76,40,67),(74,38,65),(71,36,64),(70,35,61),(67,36,63),(64,40,59),(63,35,57),(64,40,55)]):
 t=i*.38;d=.36 if i<7 else .95
 for ch,n,ins in [(0,p,'saw'),(1,b,'bass'),(2,h,'arp')]:s.note(ch,t,d,n,ins)
songs.append(s)
s=Song('victoria','Final Victory',False,9.2)
for i,root in enumerate([64,60,62,64,67,60,59,64]):
 for j,off in enumerate([[0,4,7,12],[0,7,12,16],[12,11,7,4],[7,12,16,12]][i%4]):
  t=(i*4+j)*.25
  s.note(0,t,.24,root+off,'lead');s.note(1,t,.22,root-24+(12 if j%2 else 0),'bass');s.note(2,t,.24,root+([0,4,7,12][j])-12,'brass')
for ch,p,ins in [(0,88,'brass'),(1,40,'bass'),(2,68,'saw')]:s.note(ch,8,1.05,p,ins)
songs.append(s)

# Stage 4: a mechanical ostinato with irregular accents and chromatic riffs.
# Stage 5: a distinct heroic final assault, recalling the title's rising E motif.
# IDs 0..7 are deliberately unchanged from the first edition.
def machine_uprising():
 bpm=166; b=60/bpm; e=b/2; q=b/4
 roots=[40,40,41,38,40,43,41,35,40,45,41,35,40,43,38,35]
 phrases=[
 [(0,2,12),(2,1,13),(3,1,12),(4,2,18),(6,1,15),(7,1,13)],
 [(0,1,12),(1,1,6),(2,2,7),(4,1,12),(5,1,13),(6,2,19)],
 [(0,3,15),(3,1,13),(4,2,12),(6,1,6),(7,1,7)],
 [(0,2,12),(2,1,15),(3,1,18),(4,2,19),(6,2,13)],
 [(0,2,19),(2,2,18),(4,2,15),(6,2,12)],
 [(0,1,12),(1,1,15),(2,1,18),(3,1,19),(4,3,24),(7,1,18)],
 [(0,3,13),(3,1,12),(4,2,6),(6,2,7)],
 [(0,2,15),(2,2,13),(4,3,12)]]
 s=Song('machine_uprising','Machine Uprising',True,len(roots)*4*b)
 for i,r in enumerate(roots):
  t=i*4*b
  for j,off in enumerate([0,0,6,0,12,0,1,0] if i%2==0 else [0,7,0,6,0,12,0,1]):
   s.note(1,t+j*e,e*.82,r+off,'bass')
  for j,n,off in phrases[(i+(i//4)*2)%8]:
   s.note(0,t+j*e,n*e*.92,r+12+off,'saw' if i<8 else 'lead')
  for j in range(8):
   tt=t+j*e
   if j in (0,5):s.note(2,tt,q*.88,38,'kick')
   elif j in (2,6):s.note(2,tt,q*.9,72,'snare')
   else:s.note(2,tt,e*.70,r+12+[0,6,7,1][(j+i)%4],'arp')
 return s

def final_assault():
 bpm=184; b=60/bpm; e=b/2; q=b/4
 roots=[40,36,38,35,40,43,36,35,45,41,38,35,40,36,35,40]
 phrases=[
 [(0,1,24),(1,1,24),(2,1,27),(3,1,31),(4,2,36),(6,1,34),(7,1,31)],
 [(0,2,31),(2,1,29),(3,1,28),(4,2,24),(6,2,28)],
 [(0,1,24),(1,1,26),(2,1,29),(3,1,31),(4,2,33),(6,2,29)],
 [(0,2,32),(2,1,30),(3,1,27),(4,3,24)],
 [(0,2,31),(2,2,36),(4,1,39),(5,1,38),(6,2,36)],
 [(0,1,24),(1,1,28),(2,1,31),(3,1,35),(4,3,36),(7,1,31)],
 [(0,2,36),(2,1,35),(3,1,31),(4,2,28),(6,2,24)],
 [(0,1,27),(1,1,30),(2,1,32),(3,1,35),(4,3,36)]]
 s=Song('final_assault','Final Assault',True,len(roots)*4*b)
 for i,r in enumerate(roots):
  t=i*4*b
  for j,off in enumerate([0,12,0,7,0,12,7,12] if i%2==0 else [0,0,12,7,0,7,12,7]):
   s.note(1,t+j*e,e*.89,r+off,'bass')
  for j,n,off in phrases[i%8]:
   s.note(0,t+j*e,n*e*.94,r+off,'lead' if i<12 else 'brass')
  third=4 if r%12 in (0,7,5) else 3
  if r%12==11:third=4
  for j in range(8):
   tt=t+j*e
   if j in (0,4):s.note(2,tt,q*.8,42,'kick')
   elif j in (2,6):s.note(2,tt,q*.82,88,'snare')
   else:s.note(2,tt,e*.83,r+12+[0,third,7,12][(j+i)%4],'arp')
 return s
songs.extend([machine_uprising(),final_assault()])

# Register stream: 00..7F count of pairs; 80..FD skip 1..126 frames;
# FE one-shot end; FF loop. Initial frame can contain repeated writes.
def encode(frames,loop):
 out=bytearray();i=0
 while i<len(frames):
  if not frames[i]:
   j=i+1
   while j<len(frames) and not frames[j] and j-i<126:j+=1
   out.append(0x80+j-i-1);i=j
  else:
   assert len(frames[i])<128
   out.append(len(frames[i]));out.extend(x for pair in frames[i] for x in pair);i+=1
 out.append(0xff if loop else 0xfe);return bytes(out)

# Small exact assembler, with a matching readable .asm listing generated below.
class Asm:
 def __init__(self):self.b=bytearray();self.labels={};self.fix=[];self.lines=[f'* = ${LOAD:04x}']
 def label(self,n):self.labels[n]=LOAD+len(self.b);self.lines.append(n+':')
 def op(self,code,txt,*v):self.b.append(code);self.b.extend(v);self.lines.append('    '+txt)
 def addr(self,code,txt,n,offset=0):
  self.b.append(code);self.fix.append((len(self.b),n,offset,'abs'));self.b.extend([0,0]);self.lines.append('    '+txt)
 def branch(self,code,txt,n):self.b.append(code);self.fix.append((len(self.b),n,0,'rel'));self.b.append(0);self.lines.append('    '+txt)
 def byte(self,n=0):self.b.append(n);self.lines.append('    .byte $%02x'%n)
 def resolve(self):
  for pos,n,off,kind in self.fix:
   val=self.labels[n]+off
   if kind=='abs':self.b[pos:pos+2]=struct.pack('<H',val)
   else:
    delta=val-(LOAD+pos+1);assert -128<=delta<=127;self.b[pos]=delta&255
  return bytes(self.b)

def player(streams):
 a=Asm();o=a.op;ad=a.addr;br=a.branch;l=a.label
 for name in ('init','play','stop'):ad(0x4c,'jmp '+name,name)
 l('init');o(0xc9,f'cmp #{len(streams)}',len(streams));br(0x90,'bcc valid','valid');o(0xa9,'lda #0',0);l('valid');o(0xaa,'tax');ad(0xbd,'lda tracklo,x','tracklo');ad(0x8d,'sta startlo','startlo');ad(0xbd,'lda trackhi,x','trackhi');ad(0x8d,'sta starthi','starthi');ad(0x20,'jsr rewind','rewind');o(0xa9,'lda #0',0);ad(0x8d,'sta wait','wait');ad(0x8d,'sta done','done');o(0xa2,'ldx #24',24);l('clear');o(0x9d,'sta $d400,x',0,0xd4);o(0xca,'dex');br(0x10,'bpl clear','clear');o(0xa9,'lda #15',15);o(0x8d,'sta $d418',0x18,0xd4);o(0x60,'rts')
 l('play');ad(0xad,'lda done','done');br(0xd0,'bne ret','ret');ad(0xad,'lda wait','wait');br(0xf0,'beq next','next');ad(0xce,'dec wait','wait');o(0x60,'rts')
 l('next');ad(0x20,'jsr fetch','fetch');o(0xc9,'cmp #$ff',255);br(0xf0,'beq loop','loop');o(0xc9,'cmp #$fe',254);br(0xf0,'beq stop','stop');o(0xc9,'cmp #$80',128);br(0xb0,'bcs delay','delay');o(0xa8,'tay');br(0xf0,'beq ret','ret');l('writes');ad(0x20,'jsr fetch','fetch');o(0xaa,'tax');ad(0x20,'jsr fetch','fetch');o(0x9d,'sta $d400,x',0,0xd4);o(0x88,'dey');br(0xd0,'bne writes','writes');l('ret');o(0x60,'rts');l('delay');o(0x29,'and #$7f',127);ad(0x8d,'sta wait','wait');o(0x60,'rts');l('loop');ad(0x20,'jsr rewind','rewind');ad(0x4c,'jmp next','next')
 l('stop');o(0xa9,'lda #0',0)
 for r in (4,11,18,24):o(0x8d,f'sta $d4{r:02x}',r,0xd4)
 o(0xa9,'lda #1',1);ad(0x8d,'sta done','done');o(0x60,'rts')
 l('rewind');ad(0xad,'lda startlo','startlo');ad(0x8d,'sta fetch+1','fetch',1);ad(0xad,'lda starthi','starthi');ad(0x8d,'sta fetch+2','fetch',2);o(0x60,'rts')
 l('fetch');o(0xad,'lda $ffff',255,255);ad(0xee,'inc fetch+1','fetch',1);br(0xd0,'bne fetched','fetched');ad(0xee,'inc fetch+2','fetch',2);l('fetched');o(0x60,'rts')
 for n in ('startlo','starthi','wait','done'):l(n);a.byte()
 l('tracklo');lo=len(a.b);a.b.extend(bytes(len(streams)));a.lines.append('    .byte '+','.join('<song%d'%i for i in range(len(streams))))
 l('trackhi');hi=len(a.b);a.b.extend(bytes(len(streams)));a.lines.append('    .byte '+','.join('>song%d'%i for i in range(len(streams))))
 for i,stream in enumerate(streams):
  l('song%d'%i);pos=LOAD+len(a.b);a.b[lo+i]=pos&255;a.b[hi+i]=pos>>8;a.b.extend(stream);a.lines.append('    .binary "track_%02d.bin"'%i)
 return a.resolve(),'\n'.join(a.lines)+'\n',a.labels

def sid(data,title,count,clockflag):
 h=bytearray(124);struct.pack_into('>4s7HI',h,0,b'PSID',2,124,LOAD,LOAD,LOAD+3,count,1,0)
 for off,txt in [(22,title),(54,'Tony C. Ware / OpenAI'),(86,'2026 Unidad Zero')]:h[off:off+32]=txt.encode('ascii')[:31].ljust(32,b'\0')
 struct.pack_into('>H',h,118,clockflag|0x30);return h+data

# Execute the actual assembled machine code (subset 6502 interpreter) and compare
# every SID register write, including order, with the original score on every tick.
class CPU:
 def __init__(self,data):self.m=bytearray(65536);self.m[LOAD:LOAD+len(data)]=data;self.a=self.x=self.y=0;self.z=self.n=self.c=False;self.log=[];self.steps=0
 def nz(self,v):v&=255;self.z=v==0;self.n=bool(v&128);return v
 def call(self,pc,a=None):
  if a is not None:self.a=a
  stack=[];self.log=[];self.steps=0
  def read():
   nonlocal pc
   v=self.m[pc];pc+=1;return v
  def word():return read()|read()<<8
  def store(addr,v):
   self.m[addr]=v
   if 0xd400<=addr<=0xd418:self.log.append((addr-0xd400,v))
  while True:
   self.steps+=1;assert self.steps<3000
   op=read()
   if op==0x4c:pc=word()
   elif op==0x20:dest=word();stack.append(pc);pc=dest
   elif op==0x60:
    if not stack:return self.log
    pc=stack.pop()
   elif op in (0x90,0x10,0xd0,0xf0,0xb0):
    d=read();cond={0x90:not self.c,0x10:not self.n,0xd0:not self.z,0xf0:self.z,0xb0:self.c}[op]
    if cond:pc+=d if d<128 else d-256
   elif op==0xc9:v=read();self.c=self.a>=v;self.nz(self.a-v)
   elif op==0xa9:self.a=self.nz(read())
   elif op==0xa2:self.x=self.nz(read())
   elif op==0xaa:self.x=self.nz(self.a)
   elif op==0xa8:self.y=self.nz(self.a)
   elif op==0xbd:self.a=self.nz(self.m[word()+self.x])
   elif op==0xad:self.a=self.nz(self.m[word()])
   elif op==0x8d:store(word(),self.a)
   elif op==0x9d:store(word()+self.x,self.a)
   elif op==0xca:self.x=self.nz(self.x-1)
   elif op==0x88:self.y=self.nz(self.y-1)
   elif op==0xce:addr=word();store(addr,self.nz(self.m[addr]-1))
   elif op==0xee:addr=word();store(addr,self.nz(self.m[addr]+1))
   elif op==0x29:self.a=self.nz(self.a&read())
   else:raise ValueError(hex(op))

def build():
 global LOAD
 meta={}
 for region,(hz,clock,flag) in CLOCKS.items():
  folder=ROOT/'Integracion'/region;folder.mkdir(parents=True,exist_ok=True);sd=ROOT/'SID'/region;sd.mkdir(parents=True,exist_ok=True)
  frames=[s.events(hz,clock) for s in songs];streams=[encode(f,s.loop) for f,s in zip(frames,songs)]
  data,asm,labels=player(streams);assert LOAD+len(data)<=0xc000,(region,len(data))
  (folder/'unidad_zero.prg').write_bytes(struct.pack('<H',LOAD)+data);(folder/'unidad_zero.bin').write_bytes(data);(folder/'player.asm').write_text(asm)

  cpu=CPU(data);rows=[];worst=0
  for i,(s,f,stream) in enumerate(zip(songs,frames,streams)):
   (folder/f'track_{i:02d}.bin').write_bytes(stream);single,_,_=player([stream]);(sd/(s.key+'.sid')).write_bytes(sid(single,s.title,1,flag))
   (folder/'Individual').mkdir(exist_ok=True);(folder/'Individual'/(s.key+'.prg')).write_bytes(struct.pack('<H',LOAD)+single);(folder/'Individual'/(s.key+'.bin')).write_bytes(single); (folder/'Individual'/(s.key+'.asm')).write_text(player([stream])[1].replace('track_00.bin',s.key+'_stream.bin')); (folder/'Individual'/(s.key+'_stream.bin')).write_bytes(stream)
   solo=CPU(single);solo.call(LOAD,0)
   cpu.call(LOAD,i)
   for tick,expected in enumerate(f):
    got=cpu.call(LOAD+3);assert solo.call(LOAD+3)==expected;assert got==expected,(region,s.key,tick,got,expected);worst=max(worst,cpu.steps)
   assert cpu.call(LOAD+3)==(f[0] if s.loop else [(r,0) for r in (4,11,18,24)])
   assert solo.call(LOAD+3)==(f[0] if s.loop else [(r,0) for r in (4,11,18,24)])
   if not s.loop:assert cpu.call(LOAD+3)==[] and solo.call(LOAD+3)==[]
   rows.append({'id':i,'key':s.key,'title':s.title,'seconds':len(f)/hz,'loop':s.loop,'stream_bytes':len(stream),'individual_bytes':len(single)})
  cpu.call(LOAD+6);assert cpu.call(LOAD+3)==[]
  # The listening-only PSID bank uses $0800 to avoid BASIC ROM overlap.
  saved=LOAD
  try:
   LOAD=0x0800; listen,_,_=player(streams); assert LOAD+len(listen)<=0xa000
   (sd/'UNIDAD_ZERO_OST.sid').write_bytes(sid(listen,'Unidad Zero - SID OST',len(songs),flag))
   demo=CPU(listen)
   for i,(song,ff) in enumerate(zip(songs,frames)):
    demo.call(LOAD,i)
    for expected in ff:assert demo.call(LOAD+3)==expected
    assert demo.call(LOAD+3)==(ff[0] if song.loop else [(r,0) for r in (4,11,18,24)])
  finally:LOAD=saved
  meta[region]={'load':'$2000','last':f'${LOAD+len(data)-1:04X}','bytes':len(data),'done_address':f'${labels["done"]:04X}','worst_tested_instructions_per_tick':worst,'tracks':rows}
 # Fixed stage routing; prior IDs remain stable. Only phases 1..5 are valid.
 meta['routing']={'stage_count':5,'stage_music_ids':[1,2,3,8,9],'title':0,'boss':4,'stage_clear':5,'game_over':6,'final_victory':7,'random_default':False,'stage_clear_after':[1,2,3,4],'victory_after':5,'restart_on_life_lost':False}
 (ROOT/'Integracion'/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta,indent=2))
if __name__=='__main__':build()
