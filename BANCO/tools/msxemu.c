/* Emulador MSX1 minimo para pruebas automatizadas de Pastelito.
   Z80 + TMS9918A (modo Graphics II + sprites) + PSG (registros) + PPI teclado.
   No usa BIOS real: pagina 0 es una BIOS falsa con RET y el byte 002Bh.
   Uso: msxemu rom script [hz]
   Script: lineas "frame accion args"
     keys <frame> <teclas>   teclas: L R U D F(espacio) E(esc) N(return) S(stop) .(nada)
     shot <frame> fichero.ppm
     ram  <frame> fichero.bin   (vuelca C000-FFFF)
     end  <frame>
*/
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef uint8_t u8; typedef uint16_t u16;
static u8 mem[65536]; static u8 rom[65536]; static int romsize;
static u8 vram[16384]; static u8 vreg[8]; static u8 vstat; static u16 vaddr; static u8 vlatch; static int vfirst; static u8 vbuf;
static u8 psg[16]; static int psgsel; static u8 ppic; static u8 keyrow[16];
static long psgwrites=0;
/* ---------------- Z80 ---------------- */
static u8 A,F,B,C,D,E,H,L; static u8 A_,F_,B_,C_,D_,E_,H_,L_; static u16 IX,IY,SP,PC; static u8 I,R,IFF1,IFF2,IM,halted;
static long cyc;
#define FC 1
#define FN 2
#define FP 4
#define F3 8
#define FH 16
#define F5 32
#define FZ 64
#define FS 128
static u8 szp[256];
static u8 rd(u16 a){return mem[a];}
static void wr(u16 a,u8 v){ if(a>=0xC000) mem[a]=v; }
static u16 rd16(u16 a){return rd(a)|(rd(a+1)<<8);}
static void wr16(u16 a,u16 v){wr(a,v&255);wr(a+1,v>>8);}
static u8 fetch(){return rd(PC++);}
static u16 fetch16(){u16 v=rd16(PC);PC+=2;return v;}
static void push(u16 v){SP-=2;wr16(SP,v);}
static u16 pop(){u16 v=rd16(SP);SP+=2;return v;}
#define BC ((B<<8)|C)
#define DE ((D<<8)|E)
#define HL ((H<<8)|L)
static void setBC(u16 v){B=v>>8;C=v;} static void setDE(u16 v){D=v>>8;E=v;} static void setHL(u16 v){H=v>>8;L=v;}

static u8 in_port(u8 p);
static void out_port(u8 p,u8 v);

static void add8(u8 v,int c){int r=A+v+c;F=(r&0x80)|((r&255)?0:FZ)|((A^v^r)&FH)|(((A^~v)&(A^r)&0x80)?FP:0)|((r>>8)&1);A=r;}
static void sub8(u8 v,int c,int store){int r=A-v-c;u8 f=(r&0x80)|((r&255)?0:FZ)|((A^v^r)&FH)|(((A^v)&(A^r)&0x80)?FP:0)|FN|((r>>8)&1);F=f;if(store)A=r;}
static void alu(int op,u8 v){
  switch(op){case 0:add8(v,0);break;case 1:add8(v,F&FC);break;case 2:sub8(v,0,1);break;case 3:sub8(v,F&FC,1);break;
  case 4:A&=v;F=szp[A]|FH;break;case 5:A^=v;F=szp[A];break;case 6:A|=v;F=szp[A];break;case 7:sub8(v,0,0);break;}
}
static u8 inc8(u8 v){u8 r=v+1;F=(F&FC)|(r&0x80)|(r?0:FZ)|((r&15)==0?FH:0)|(v==0x7f?FP:0);return r;}
static u8 dec8(u8 v){u8 r=v-1;F=(F&FC)|FN|(r&0x80)|(r?0:FZ)|((v&15)==0?FH:0)|(v==0x80?FP:0);return r;}
static u16 add16(u16 a,u16 b){int r=a+b;F=(F&(FS|FZ|FP))|(((a^b^r)>>8)&FH)|((r>>16)&1);return r;}
static u16 adc16(u16 a,u16 b){int c=F&1;int r=a+b+c;F=((r>>8)&0x80)|((r&0xffff)?0:FZ)|(((a^b^r)>>8)&FH)|((((a^~b)&(a^r))&0x8000)?FP:0)|((r>>16)&1);return r;}
static u16 sbc16(u16 a,u16 b){int c=F&1;int r=a-b-c;F=((r>>8)&0x80)|((r&0xffff)?0:FZ)|(((a^b^r)>>8)&FH)|((((a^b)&(a^r))&0x8000)?FP:0)|FN|((r>>16)&1);return r;}
static u8 getr(int i){switch(i){case 0:return B;case 1:return C;case 2:return D;case 3:return E;case 4:return H;case 5:return L;case 6:return rd(HL);default:return A;}}
static void setr(int i,u8 v){switch(i){case 0:B=v;break;case 1:C=v;break;case 2:D=v;break;case 3:E=v;break;case 4:H=v;break;case 5:L=v;break;case 6:wr(HL,v);break;default:A=v;}}
static u16 getrp(int i){switch(i){case 0:return BC;case 1:return DE;case 2:return HL;default:return SP;}}
static void setrp(int i,u16 v){switch(i){case 0:setBC(v);break;case 1:setDE(v);break;case 2:setHL(v);break;default:SP=v;}}
static int cond(int c){switch(c){case 0:return !(F&FZ);case 1:return F&FZ;case 2:return !(F&FC);case 3:return F&FC;case 4:return !(F&FP);case 5:return F&FP;case 6:return !(F&FS);default:return F&FS;}}
static u8 rot(int op,u8 v){u8 r;int c;
  switch(op){case 0:c=v>>7;r=(v<<1)|c;break;case 1:c=v&1;r=(v>>1)|(c<<7);break;case 2:c=v>>7;r=(v<<1)|(F&1);break;
  case 3:c=v&1;r=(v>>1)|((F&1)<<7);break;case 4:c=v>>7;r=v<<1;break;case 5:c=v&1;r=(v>>1)|(v&0x80);break;
  case 6:c=v>>7;r=(v<<1)|1;break;default:c=v&1;r=v>>1;}
  F=szp[r]|c;return r;}
static void cb_op(u8 op,u16 addr,int useaddr,int reg){
  int x=op>>6,y=(op>>3)&7,z=op&7; u8 v= useaddr?rd(addr):getr(z);
  if(x==0){u8 r=rot(y,v);if(useaddr){wr(addr,r);if(z!=6)setr(z,r);}else setr(z,r);cyc+=8;}
  else if(x==1){F=(F&FC)|FH|((v&(1<<y))?0:(FZ|FP))|((y==7&&(v&0x80))?FS:0);cyc+=8;}
  else if(x==2){u8 r=v&~(1<<y);if(useaddr){wr(addr,r);if(z!=6)setr(z,r);}else setr(z,r);cyc+=8;}
  else {u8 r=v|(1<<y);if(useaddr){wr(addr,r);if(z!=6)setr(z,r);}else setr(z,r);cyc+=8;}
}
static void ed_op(){
  u8 op=fetch(); int x=op>>6,y=(op>>3)&7,z=op&7,p=y>>1,q=y&1; cyc+=8;
  if(x==1){
    switch(z){
    case 0:{u8 v=in_port(C);if(y!=6)setr(y,v);F=(F&FC)|szp[v];break;}
    case 1:out_port(C,y==6?0:getr(y));break;
    case 2:setHL(q?adc16(HL,getrp(p)):sbc16(HL,getrp(p)));cyc+=7;break;
    case 3:{u16 a=fetch16();if(q)setrp(p,rd16(a));else wr16(a,getrp(p));cyc+=12;break;}
    case 4:{u8 t=A;A=0;sub8(t,0,1);break;}
    case 5:PC=pop();IFF1=IFF2;break;
    case 6:IM=(y&3)==0?0:((y&3)==2?1:2);if(y==3)IM=2;if(y==2)IM=1;break;
    case 7:switch(y){case 0:I=A;break;case 1:R=A;break;case 2:A=I;F=(F&FC)|(szp[A]&~FP)|(IFF2?FP:0);break;case 3:A=R;F=(F&FC)|(szp[A]&~FP)|(IFF2?FP:0);break;
      case 4:{u8 m=rd(HL);u8 nm=(m>>4)|(A<<4);A=(A&0xf0)|(m&15);wr(HL,nm);F=(F&FC)|szp[A];break;}
      case 5:{u8 m=rd(HL);u8 nm=(m<<4)|(A&15);A=(A&0xf0)|(m>>4);wr(HL,nm);F=(F&FC)|szp[A];break;}
      }break;
    }
  } else if(x==2 && y>=4 && z<=3){
    int dir=(y&1)?-1:1, rep=y>=6;
    do{
      if(z==0){wr(DE,rd(HL));setHL(HL+dir);setDE(DE+dir);setBC(BC-1);F=(F&(FS|FZ|FC))|(BC?FP:0);}
      else if(z==1){u8 v=rd(HL);u8 r=A-v;setHL(HL+dir);setBC(BC-1);F=(F&FC)|FN|(r&0x80)|(r?0:FZ)|((A^v^r)&FH)|(BC?FP:0);if(rep&&(!BC||!r))break;}
      else if(z==2){wr(HL,in_port(C));setHL(HL+dir);B--;F=FN|(B?0:FZ);}
      else {u8 v=rd(HL);B--;out_port(C,v);setHL(HL+dir);F=FN|(B?0:FZ);}
      cyc+=13;
      if(!rep)break;
      if(z==0&&!BC)break; if(z>=2&&!B)break;
    }while(1);
  }
}
static int exec_idx(u16 *ir){
  u8 op=fetch(); cyc+=4;
  #define IRH (*ir>>8)
  #define IRL (*ir&255)
  switch(op){
  case 0x09:case 0x19:case 0x29:case 0x39:{u16 v=op==0x09?BC:op==0x19?DE:op==0x29?*ir:SP;*ir=add16(*ir,v);cyc+=11;return 1;}
  case 0x21:*ir=fetch16();cyc+=10;return 1;
  case 0x22:wr16(fetch16(),*ir);cyc+=16;return 1;
  case 0x2A:*ir=rd16(fetch16());cyc+=16;return 1;
  case 0x23:(*ir)++;cyc+=6;return 1;
  case 0x2B:(*ir)--;cyc+=6;return 1;
  case 0x34:{u16 a=*ir+(int8_t)fetch();wr(a,inc8(rd(a)));cyc+=19;return 1;}
  case 0x35:{u16 a=*ir+(int8_t)fetch();wr(a,dec8(rd(a)));cyc+=19;return 1;}
  case 0x36:{u16 a=*ir+(int8_t)fetch();wr(a,fetch());cyc+=15;return 1;}
  case 0xE1:*ir=pop();cyc+=10;return 1;
  case 0xE5:push(*ir);cyc+=11;return 1;
  case 0xE9:PC=*ir;return 1;
  case 0xF9:SP=*ir;return 1;
  case 0xE3:{u16 t=rd16(SP);wr16(SP,*ir);*ir=t;cyc+=19;return 1;}
  case 0xCB:{u16 a=*ir+(int8_t)fetch();u8 o=fetch();int z=o&7;cb_op(o,a,1,z);cyc+=12;return 1;}
  }
  int x=op>>6,y=(op>>3)&7,z=op&7;
  if(x==1 && (y==6||z==6) && op!=0x76){
    u16 a=*ir+(int8_t)fetch(); cyc+=15;
    if(y==6) wr(a,getr(z)); else setr(y,rd(a));
    return 1;
  }
  if(x==2 && z==6){u16 a=*ir+(int8_t)fetch();alu(y,rd(a));cyc+=15;return 1;}
  PC--; return 0;
}
/* ---------------- tiempos exactos del Z80 (T-states) ---------------- */
static const u8 T_MAIN[256]={
 4,10,7,6,4,4,7,4,4,11,7,6,4,4,7,4,   8,10,7,6,4,4,7,4,12,11,7,6,4,4,7,4,
 7,10,16,6,4,4,7,4,7,11,16,6,4,4,7,4, 7,10,13,6,11,11,10,4,7,11,13,6,4,4,7,4,
 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4,
 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 7,7,7,7,7,7,4,7,4,4,4,4,4,4,7,4,
 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4,
 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4, 4,4,4,4,4,4,7,4,4,4,4,4,4,4,7,4,
 5,10,10,10,10,11,7,11,5,10,10,0,10,17,7,11, 5,10,10,11,10,11,7,11,5,4,10,11,10,0,7,11,
 5,10,10,19,10,11,7,11,5,4,10,4,10,0,7,11, 5,10,10,4,10,11,7,11,5,6,10,4,10,0,7,11};
static int t_base(u8 op,u16 pc,u16 pc1){
  int t=T_MAIN[op];
  if(op==0x10||op==0x20||op==0x28||op==0x30||op==0x38){ if(pc1!=(u16)(pc+2)) t+=5; }
  else if((op&0xC7)==0xC0){ if(pc1!=(u16)(pc+1)) t+=6; }
  else if((op&0xC7)==0xC4){ if(pc1!=(u16)(pc+3)) t+=7; }
  return t;
}
static int m1waits=1;   /* MSX: 1 espera en cada ciclo M1 */   /* MSX: 1 espera por ciclo M1 */
static int z80_cycles(u16 pc0,u16 pc1,u16 bc0,u16 bc1){
  u8 op=mem[pc0];
  if(op==0xCB){u8 o=mem[(u16)(pc0+1)]; return m1waits*2+(((o&7)==6)?(((o>>6)==1)?12:15):8);}
  if(op==0xED){u8 o=mem[(u16)(pc0+1)]; int x=o>>6,y=(o>>3)&7,z=o&7; int t=8;
    if(x==1){ switch(z){case 0:case 1:t=12;break;case 2:t=15;break;case 3:t=20;break;case 4:t=8;break;case 5:t=14;break;case 6:t=8;break;
        case 7:t=(y<4)?9:((y<6)?18:8);break;} }
    else if(x==2&&y>=4&&z<=3){ if(y<6) t=16; else { long n = (z<=1)? (u16)(bc0-bc1) : (u8)((bc0>>8)-(bc1>>8)); if(n<=0) n=1; t=21*(n-1)+16; } }
    return m1waits*2+t;}
  if(op==0xDD||op==0xFD){u8 o=mem[(u16)(pc0+1)]; int t;
    if(o==0xCB){u8 o2=mem[(u16)(pc0+3)]; t=((o2>>6)==1)?20:23;}
    else if(o==0x34||o==0x35) t=23; else if(o==0x36) t=19;
    else if((o&0xC7)==0x46&&o!=0x76) t=19; else if((o&0xF8)==0x70&&o!=0x76) t=19; else if((o&0xC7)==0x86) t=19;
    else t=4+t_base(o,(u16)(pc0+1),pc1);
    return m1waits*2+t;}
  return m1waits+t_base(op,pc0,pc1);
}


static void irq(){ if(!IFF1)return; halted=0; IFF1=IFF2=0; push(PC); PC=0x38; cyc+=13; }
static void step(){
  u8 op; if(halted){cyc+=4;return;}
  op=fetch(); R++; cyc+=4;
  int x,y,z,p,q;
  if(op==0xDD||op==0xFD){ if(exec_idx(op==0xDD?&IX:&IY)) return; op=fetch(); }
  x=op>>6;y=(op>>3)&7;z=op&7;p=y>>1;q=y&1;
  switch(x){
  case 0:
    switch(z){
    case 0: switch(y){case 0:break;case 1:{u8 t=A;A=A_;A_=t;t=F;F=F_;F_=t;break;}
      case 2:{int8_t d=fetch();B--;if(B){PC+=d;cyc+=5;}cyc+=4;break;}
      case 3:{int8_t d=fetch();PC+=d;cyc+=8;break;}
      default:{int8_t d=fetch();if(cond(y-4)){PC+=d;cyc+=5;}cyc+=3;}}break;
    case 1: if(q==0){setrp(p,fetch16());cyc+=6;}else{setHL(add16(HL,getrp(p)));cyc+=7;}break;
    case 2: switch(y){case 0:wr(BC,A);break;case 1:A=rd(BC);break;case 2:wr(DE,A);break;case 3:A=rd(DE);break;
      case 4:wr16(fetch16(),HL);cyc+=12;break;case 5:setHL(rd16(fetch16()));cyc+=12;break;
      case 6:wr(fetch16(),A);cyc+=9;break;case 7:A=rd(fetch16());cyc+=9;break;}cyc+=3;break;
    case 3: setrp(p,getrp(p)+(q?-1:1));cyc+=2;break;
    case 4: setr(y,inc8(getr(y)));break;
    case 5: setr(y,dec8(getr(y)));break;
    case 6: setr(y,fetch());cyc+=3;break;
    case 7: switch(y){
      case 0:{int c=A>>7;A=(A<<1)|c;F=(F&(FS|FZ|FP))|c;break;}
      case 1:{int c=A&1;A=(A>>1)|(c<<7);F=(F&(FS|FZ|FP))|c;break;}
      case 2:{int c=A>>7;A=(A<<1)|(F&1);F=(F&(FS|FZ|FP))|c;break;}
      case 3:{int c=A&1;A=(A>>1)|((F&1)<<7);F=(F&(FS|FZ|FP))|c;break;}
      case 4:{int a=A,c=F&FC,h=F&FH,n=F&FN;int corr=0;if(h||(a&15)>9)corr|=6;if(c||a>0x99){corr|=0x60;c=1;}
        if(n){A=a-corr;}else A=a+corr; F=szp[A]|(c?FC:0)|n|((a^A)&FH);break;}
      case 5:A=~A;F|=FH|FN;break;
      case 6:F=(F&(FS|FZ|FP))|FC;break;
      case 7:F=(F&(FS|FZ|FP))|((F&FC)?FH:0)|((F&FC)^1);break;}break;
    }break;
  case 1: if(op==0x76){halted=1;}else setr(y,getr(z));break;
  case 2: alu(y,getr(z));break;
  case 3:
    switch(z){
    case 0: if(cond(y)){PC=pop();cyc+=6;}cyc+=1;break;
    case 1: if(q==0){u16 v=pop();if(p==3){A=v>>8;F=v;}else setrp(p,v);cyc+=6;}
      else switch(p){case 0:PC=pop();cyc+=6;break;case 1:{u8 t;t=B;B=B_;B_=t;t=C;C=C_;C_=t;t=D;D=D_;D_=t;t=E;E=E_;E_=t;t=H;H=H_;H_=t;t=L;L=L_;L_=t;break;}
        case 2:PC=HL;break;case 3:SP=HL;cyc+=2;break;}break;
    case 2:{u16 a=fetch16();if(cond(y))PC=a;cyc+=6;break;}
    case 3: switch(y){case 0:PC=fetch16();cyc+=6;break;case 1:{u8 o=fetch();cb_op(o,HL,(o&7)==6,o&7);break;}
      case 2:out_port(fetch(),A);cyc+=7;break;case 3:A=in_port(fetch());cyc+=7;break;
      case 4:{u16 t=rd16(SP);wr16(SP,HL);setHL(t);cyc+=15;break;}
      case 5:{u16 t=DE;setDE(HL);setHL(t);break;}
      case 6:IFF1=IFF2=0;break;case 7:IFF1=IFF2=1;break;}break;
    case 4:{u16 a=fetch16();if(cond(y)){push(PC);PC=a;cyc+=7;}cyc+=6;break;}
    case 5: if(q==0){if(p==3)push((A<<8)|F);else push(getrp(p));cyc+=7;}
      else if(p==0){u16 a=fetch16();push(PC);PC=a;cyc+=13;}
      else if(p==2){ed_op();}
      break;
    case 6: alu(y,fetch());cyc+=3;break;
    case 7: push(PC);PC=y*8;cyc+=7;break;
    }break;
  }
}
/* ---------------- VDP ---------------- */
static void vdp_ctrl(u8 v){
  if(!vfirst){vlatch=v;vfirst=1;return;}
  vfirst=0;
  if(v&0x80){vreg[v&7]=vlatch;return;}
  vaddr=((v&0x3f)<<8)|vlatch;
  if(!(v&0x40)){vbuf=vram[vaddr];vaddr=(vaddr+1)&0x3fff;}
}
static u8 pal[16][3]={{0,0,0},{0,0,0},{33,200,66},{94,220,120},{84,85,237},{125,118,252},{212,82,77},{66,235,245},
 {252,85,84},{255,121,120},{212,193,84},{230,206,128},{33,176,59},{201,91,186},{204,204,204},{255,255,255}};
static u8 screen[192][256];
static int sprite_overflow_lines=0;
static void render(){
  int bg=vreg[7]&15;
  u16 nt=(vreg[2]&0x0f)<<10;
  u16 ct=(vreg[3]&0x80)<<6; u16 pg=(vreg[4]&0x04)<<11;
  u16 cmask=((vreg[3]&0x7f)<<3)|7; u16 pmask=((vreg[4]&3)<<8)|0xff;
  u16 sat=(vreg[5]&0x7f)<<7; u16 spg=(vreg[6]&7)<<11;
  int blank=!(vreg[1]&0x40);
  for(int y=0;y<192;y++){
    for(int x=0;x<256;x++){
      if(blank){screen[y][x]=bg;continue;}
      int t=vram[nt+(y>>3)*32+(x>>3)];
      int third=(y>>6)<<8;
      int pidx=((t+third)&pmask);
      int cidx=((t+third)&cmask);
      u8 pat=vram[pg+pidx*8+(y&7)];
      u8 col=vram[ct+cidx*8+(y&7)];
      int c=(pat&(0x80>>(x&7)))?(col>>4):(col&15);
      if(!c)c=bg;
      screen[y][x]=c;
    }
    if(blank)continue;
    /* sprites 16x16 */
    int cnt=0; u8 linebuf[256]; memset(linebuf,0,256);
    for(int s=0;s<32;s++){
      int sy=vram[sat+s*4]; if(sy==208)break;
      int sx=vram[sat+s*4+1],pn=vram[sat+s*4+2]&0xfc,sc=vram[sat+s*4+3];
      int top=(sy+1)&255; if(top>=224)top-=256;
      int row=y-top; if(row<0||row>=16)continue;
      if(++cnt>4){sprite_overflow_lines++;break;}
      if(sc&0x80)sx-=32;
      for(int i=0;i<16;i++){
        int px=sx+i; if(px<0||px>255)continue;
        u8 b=vram[spg+pn*8+(i>=8?16:0)+row];
        if(b&(0x80>>(i&7))){ if(!linebuf[px]){linebuf[px]=1; if(sc&15)screen[y][px]=sc&15;} }
      }
    }
  }
}
static void saveppm(const char*fn){
  FILE*f=fopen(fn,"wb"); fprintf(f,"P6 256 192 255\n");
  for(int y=0;y<192;y++)for(int x=0;x<256;x++)fwrite(pal[screen[y][x]],1,3,f);
  fclose(f);
}
/* ---------------- I/O ---------------- */
static u8 in_port(u8 p){
  switch(p){
  case 0x98:{u8 v=vbuf;vbuf=vram[vaddr];vaddr=(vaddr+1)&0x3fff;vfirst=0;return v;}
  case 0x99:{u8 v=vstat;vstat&=0x1f;vfirst=0;return v;}
  case 0xA2: if(psgsel==14)return 0x3f|0x40; return psg[psgsel&15];
  case 0xA8: return 0xF0|0x0;
  case 0xA9: return keyrow[ppic&15];
  case 0xAA: return ppic;
  }
  return 0xff;
}
static void out_port(u8 p,u8 v){
  switch(p){
  case 0x98: vram[vaddr]=v;vbuf=v;vaddr=(vaddr+1)&0x3fff;vfirst=0;break;
  case 0x99: vdp_ctrl(v);break;
  case 0xA0: psgsel=v&15;break;
  case 0xA1: psg[psgsel]=v;psgwrites++;break;
  case 0xAA: ppic=v;break;
  case 0xAB: if(!(v&0x80)){int bit=(v>>1)&7;if(v&1)ppic|=1<<bit;else ppic&=~(1<<bit);}break;
  }
}
static void setkeys(const char*k){
  for(int i=0;i<16;i++)keyrow[i]=0xff;
  for(;*k;k++)switch(*k){
    case 'L':keyrow[8]&=~0x10;break;case 'R':keyrow[8]&=~0x80;break;case 'U':keyrow[8]&=~0x20;break;case 'D':keyrow[8]&=~0x40;break;
    case 'F':keyrow[8]&=~0x01;break;case 'E':keyrow[7]&=~0x04;break;case 'N':keyrow[7]&=~0x80;break;case 'M':keyrow[4]&=~0x04;break;case 'T':keyrow[5]&=~0x02;break;case 'n':keyrow[4]&=~0x08;break;case 'c':keyrow[3]&=~0x01;break;
  }
}
int main(int argc,char**argv){
  if(argc<3){fprintf(stderr,"uso: msxemu rom script [50|60]\n");return 1;}
  int hz=argc>3?atoi(argv[3]):50;
  for(int i=0;i<256;i++){int p=0;for(int b=0;b<8;b++)p^=(i>>b)&1;szp[i]=(i&0x80)|(i?0:FZ)|(p?0:FP);}
  FILE*f=fopen(argv[1],"rb"); romsize=fread(rom,1,65536,f); fclose(f);
  memset(mem,0xC9,0x4000); mem[0x2B]=(hz==50)?0x80:0x00; mem[0x138]=0xDB; mem[0x139]=0xA8; mem[0x13A]=0xC9; /* RSLREG: in a,(A8h) ; ret */
  memcpy(mem+0x4000,rom,romsize>0x8000?0x8000:romsize);
  if(rom[0]!='A'||rom[1]!='B'){fprintf(stderr,"cabecera AB ausente\n");return 1;}
  PC=rom[2]|(rom[3]<<8); SP=0xF380; IFF1=0;
  setkeys("");
  FILE*sc=fopen(argv[2],"r"); char line[256];
  struct {int fr;char act[8];char arg[200];} ev[20000]; int nev=0;
  while(fgets(line,sizeof line,sc)){ if(line[0]=='#'||line[0]=='\n')continue; ev[nev].arg[0]=0;
    if(sscanf(line,"%7s %d %199s",ev[nev].act,&ev[nev].fr,ev[nev].arg)>=2)nev++; }
  fclose(sc);
  long perframe=(hz==50)?71364:59736;
  int frame=0,ei=0; long next=perframe;
  long spr_total=0;
  FILE*plog=getenv("PSGLOG")?fopen(getenv("PSGLOG"),"wb"):0;  /* registros del PSG tras cada cuadro */
  for(;;){
    while(ei<nev && ev[ei].fr<=frame){
      if(!strcmp(ev[ei].act,"keys"))setkeys(strcmp(ev[ei].arg,".")?ev[ei].arg:"");
      else if(!strcmp(ev[ei].act,"shot")){render();saveppm(ev[ei].arg);}
      else if(!strcmp(ev[ei].act,"ram")){FILE*o=fopen(ev[ei].arg,"wb");fwrite(mem+0xC000,1,0x4000,o);fclose(o);}
      else if(!strcmp(ev[ei].act,"poke")){unsigned a,v;sscanf(ev[ei].arg,"%x=%x",&a,&v);mem[a&0xffff]=v;}
      else if(!strcmp(ev[ei].act,"end")){if(plog)fclose(plog);printf("frames=%d psgwrites=%ld spr_overflow_lines=%ld PC=%04X\n",frame,psgwrites,spr_total,PC);return 0;}
      ei++;
    }
    while(cyc<next){
      u16 pc0=PC, bc0=(B<<8)|C; long c0=cyc; int wh=halted;
      step();
      if(wh) continue;
      cyc=c0+z80_cycles(pc0,PC,bc0,(B<<8)|C);
    }
    next+=perframe;
    vstat|=0x80; if(vreg[1]&0x20)irq();
    sprite_overflow_lines=0; render(); spr_total+=sprite_overflow_lines;
    if(plog)fwrite(psg,1,16,plog);
    frame++;
    if(frame>2000000)break;
  }
  return 0;
}
