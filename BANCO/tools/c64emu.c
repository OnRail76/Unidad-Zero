/* Emulador de pruebas de C64 (PAL) para el banco de Unidad Zero.
   6502 con tiempos por instrucción y modo decimal, VIC-II por líneas (modos de carácter y de mapa de bits,
   scroll fino, bordes, 8 sprites con multiplexado por raster, interrupción de raster, líneas malas),
   CIA 1 (teclado y joysticks), CIA 2 (banco del VIC), SID (registros, con registro por cuadro).
   No lleva ROM: el PRG se carga en su dirección y se arranca por su SYS (o por la dirección que se dé).
   Uso: c64emu juego.prg guion [inicio_hex]
   Guion (una orden por línea, como cpcemu): keys F TECLAS | shot F f.ppm | ram F f.bin | poke F AAAA=VV
                                             prof F x | psave F f.bin | end F
   TECLAS: U D L R F (joystick 2), S (espacio), 2 (segundo botón, POTX), H, Q A O P, M, N, 1 ('.' = ninguna)
   Entorno: SIDLOG=fichero (25 registros del SID por cuadro). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16;

static u8 ram[65536], cram[1024], vic[64], sid[32], cia1[16], cia2[16];
static u8 port01 = 0x37, ddr01 = 0x2F;
static u8 A, X, Y, S = 0xFF, P = 0x24; static u16 PC;
static long cyc;
static int irq_line, nmi = 0;
static int raster = 0;
static u8 kbd[8];          /* matriz: kbd[columna] bits de fila, 0 = pulsada */
static u8 joy2 = 0xFF, joy1 = 0xFF, potx = 0xFF;
static unsigned long long prof[65536]; static int profon = 0;
static long sidwrites = 0;
static FILE *ywlog; static int curfr;
static int tracepc = -1, tracen = 20; static u16 hist[32]; static unsigned histi;

/* ---------------------------------------------------------------- memoria */
static int io_vis(void) { u8 p = port01 | ~ddr01; return (p & 4) && (p & 3); }
static u8 vic_read(int r) {
  r &= 63;
  if (r == 0x11) return (vic[0x11] & 0x7F) | ((raster >> 1) & 0x80);
  if (r == 0x12) return raster & 255;
  if (r == 0x19) return vic[0x19] | 0x70 | ((vic[0x19] & vic[0x1A] & 15) ? 0x80 : 0);
  if (r == 0x1E || r == 0x1F) { u8 v = vic[r]; vic[r] = 0; return v; }
  if (r >= 0x2F) return 0xFF;
  if (r >= 0x20) return vic[r] | 0xF0;
  return vic[r];
}
static void vic_write(int r, u8 v) {
  r &= 63;
  if (r == 0x19) { vic[0x19] &= ~v; return; }
  vic[r] = v;
}
static u8 rd(u16 a) {
  if (a >= 0xD000 && a < 0xE000 && io_vis()) {
    if (a < 0xD400) return vic_read(a);
    if (a < 0xD800) { int r = a & 31; if (r == 0x19) return potx; if (r == 0x1B || r == 0x1C) return rand() & 255; return 0; }
    if (a < 0xDC00) return cram[a & 0x3FF] | 0xF0;
    if (a < 0xDD00) {
      int r = a & 15;
      if (r == 0) { /* puerto A: columnas (salida) y joystick 2 */
        return (cia1[0] | ~cia1[2]) & joy2;
      }
      if (r == 1) {
        u8 cols = (cia1[0] | ~cia1[2]) & joy2, rows = 0xFF;
        for (int c = 0; c < 8; c++) if (!(cols & (1 << c))) rows &= kbd[c];
        return rows & joy1;
      }
      if (r == 13) { u8 v = cia1[13]; cia1[13] = 0; return v; }
      return cia1[r];
    }
    if (a < 0xDE00) { int r = a & 15; if (r == 0) return (cia2[0] | ~cia2[2]) & 0x3F | 0xC0; if (r == 13) return 0; return cia2[r]; }
    return 0xFF;
  }
  if (a == 0) return ddr01;
  if (a == 1) return port01;
  return ram[a];
}
static void wr(u16 a, u8 v) {
  if (a >= 0xD000 && a < 0xE000 && io_vis()) {
    if (a < 0xD400) { if (ywlog && (a & 63) < 16 && ((a & 63) & 1)) fprintf(ywlog, "%d %d %d %d\n", curfr, raster, (a & 63) >> 1, v); vic_write(a, v); return; }
    if (a < 0xD800) { sid[a & 31] = v; sidwrites++; return; }
    if (a < 0xDC00) { cram[a & 0x3FF] = v & 15; return; }
    if (a < 0xDD00) { cia1[a & 15] = v; return; }
    if (a < 0xDE00) { cia2[a & 15] = v; return; }
    return;
  }
  if (a == 0) { ddr01 = v; return; }
  if (a == 1) { port01 = v; return; }
  ram[a] = v;
}

/* ---------------------------------------------------------------- 6502 */
#define FC 1
#define FZ 2
#define FI 4
#define FD 8
#define FB 16
#define FV 64
#define FN 128
static int extra;  /* ciclos de más (cruce de página, saltos) */
static void push(u8 v) { ram[0x100 | S] = v; S--; }
static u8 pop(void) { S++; return ram[0x100 | S]; }
static void nz(u8 v) { P = (P & ~(FZ | FN)) | (v ? 0 : FZ) | (v & FN); }
static u16 rd16(u16 a) { return rd(a) | (rd((u16)(a + 1)) << 8); }
static u16 zp16(u8 a) { return ram[a] | (ram[(u8)(a + 1)] << 8); }
static u8 fetch(void) { return rd(PC++); }
static u16 fetch16(void) { u16 v = rd16(PC); PC += 2; return v; }
static void adc(u8 v) {
  int c = P & FC;
  if (P & FD) {
    int lo = (A & 15) + (v & 15) + c, hi = (A >> 4) + (v >> 4);
    if (lo > 9) { lo += 6; hi++; }
    int bin = A + v + c;
    P = (P & ~(FZ | FN | FV | FC)) | ((bin & 255) ? 0 : FZ);
    if (hi & 8) P |= FN;
    if (~(A ^ v) & (A ^ (hi << 4)) & 0x80) P |= FV;
    if (hi > 9) hi += 6;
    if (hi > 15) P |= FC;
    A = ((hi << 4) | (lo & 15)) & 255;
  } else {
    int r = A + v + c;
    P = (P & ~(FV | FC)) | (r > 255 ? FC : 0) | ((~(A ^ v) & (A ^ r) & 0x80) ? FV : 0);
    A = r & 255; nz(A);
  }
}
static void sbc(u8 v) {
  int c = (P & FC) ? 0 : 1;
  int r = A - v - c;
  if (P & FD) {
    int lo = (A & 15) - (v & 15) - c, hi = (A >> 4) - (v >> 4);
    if (lo < 0) { lo -= 6; hi--; }
    if (hi < 0) hi -= 6;
    P = (P & ~(FV | FC)) | (r >= 0 ? FC : 0) | (((A ^ v) & (A ^ r) & 0x80) ? FV : 0);
    nz(r & 255);
    A = ((hi << 4) | (lo & 15)) & 255;
  } else {
    P = (P & ~(FV | FC)) | (r >= 0 ? FC : 0) | (((A ^ v) & (A ^ r) & 0x80) ? FV : 0);
    A = r & 255; nz(A);
  }
}
static void cmp(u8 r, u8 v) { int d = r - v; P = (P & ~FC) | (d >= 0 ? FC : 0); nz(d & 255); }
/* direcciones efectivas */
static u16 a_zp(void) { return fetch(); }
static u16 a_zpx(void) { return (u8)(fetch() + X); }
static u16 a_zpy(void) { return (u8)(fetch() + Y); }
static u16 a_abs(void) { return fetch16(); }
static u16 a_absx(int pen) { u16 b = fetch16(), a = b + X; if (pen && ((a ^ b) & 0xFF00)) extra++; return a; }
static u16 a_absy(int pen) { u16 b = fetch16(), a = b + Y; if (pen && ((a ^ b) & 0xFF00)) extra++; return a; }
static u16 a_indx(void) { return zp16((u8)(fetch() + X)); }
static u16 a_indy(int pen) { u16 b = zp16(fetch()), a = b + Y; if (pen && ((a ^ b) & 0xFF00)) extra++; return a; }
static void branch(int c) { int8_t d = (int8_t)fetch(); if (c) { u16 t = PC + d; extra += 1 + (((t ^ PC) & 0xFF00) ? 1 : 0); PC = t; } }
static u8 asl_(u8 v) { P = (P & ~FC) | (v >> 7); v <<= 1; nz(v); return v; }
static u8 lsr_(u8 v) { P = (P & ~FC) | (v & 1); v >>= 1; nz(v); return v; }
static u8 rol_(u8 v) { int c = P & FC; P = (P & ~FC) | (v >> 7); v = (v << 1) | c; nz(v); return v; }
static u8 ror_(u8 v) { int c = P & FC; P = (P & ~FC) | (v & 1); v = (v >> 1) | (c << 7); nz(v); return v; }
static const u8 CYC[256] = {
/*0*/7,6,2,8,3,3,5,5,3,2,2,2,4,4,6,6, /*1*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
/*2*/6,6,2,8,3,3,5,5,4,2,2,2,4,4,6,6, /*3*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
/*4*/6,6,2,8,3,3,5,5,3,2,2,2,3,4,6,6, /*5*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
/*6*/6,6,2,8,3,3,5,5,4,2,2,2,5,4,6,6, /*7*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
/*8*/2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4, /*9*/2,6,2,6,4,4,4,4,2,5,2,5,5,5,5,5,
/*A*/2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4, /*B*/2,5,2,5,4,4,4,4,2,4,2,4,4,4,4,4,
/*C*/2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6, /*D*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
/*E*/2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6, /*F*/2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7};
static int bad_op = 0;
static void irq_enter(u16 vec, int brk) {
  push(PC >> 8); push(PC & 255); push((P | 0x20 | (brk ? FB : 0)) & ~(brk ? 0 : FB)); P |= FI;
  PC = rd16(vec);
}
static int step(void) {
  u8 op = fetch(); u16 a; u8 v; extra = 0;
  switch (op) {
#define LD(r, ea) r = rd(ea); nz(r); break;
  case 0xA9: A = fetch(); nz(A); break; case 0xA5: LD(A, a_zp()) case 0xB5: LD(A, a_zpx()) case 0xAD: LD(A, a_abs())
  case 0xBD: LD(A, a_absx(1)) case 0xB9: LD(A, a_absy(1)) case 0xA1: LD(A, a_indx()) case 0xB1: LD(A, a_indy(1))
  case 0xA2: X = fetch(); nz(X); break; case 0xA6: LD(X, a_zp()) case 0xB6: LD(X, a_zpy()) case 0xAE: LD(X, a_abs()) case 0xBE: LD(X, a_absy(1))
  case 0xA0: Y = fetch(); nz(Y); break; case 0xA4: LD(Y, a_zp()) case 0xB4: LD(Y, a_zpx()) case 0xAC: LD(Y, a_abs()) case 0xBC: LD(Y, a_absx(1))
  case 0x85: wr(a_zp(), A); break; case 0x95: wr(a_zpx(), A); break; case 0x8D: wr(a_abs(), A); break;
  case 0x9D: wr(a_absx(0), A); break; case 0x99: wr(a_absy(0), A); break; case 0x81: wr(a_indx(), A); break; case 0x91: wr(a_indy(0), A); break;
  case 0x86: wr(a_zp(), X); break; case 0x96: wr(a_zpy(), X); break; case 0x8E: wr(a_abs(), X); break;
  case 0x84: wr(a_zp(), Y); break; case 0x94: wr(a_zpx(), Y); break; case 0x8C: wr(a_abs(), Y); break;
  case 0xAA: X = A; nz(X); break; case 0xA8: Y = A; nz(Y); break; case 0x8A: A = X; nz(A); break; case 0x98: A = Y; nz(A); break;
  case 0xBA: X = S; nz(X); break; case 0x9A: S = X; break;
  case 0x48: push(A); break; case 0x68: A = pop(); nz(A); break;
  case 0x08: push(P | 0x30); break; case 0x28: P = (pop() & ~FB) | 0x20; break;
#define ALU(f) \
  case f##_imm: v = fetch(); goto f##_do; case f##_zp: v = rd(a_zp()); goto f##_do; case f##_zpx: v = rd(a_zpx()); goto f##_do; \
  case f##_abs: v = rd(a_abs()); goto f##_do; case f##_absx: v = rd(a_absx(1)); goto f##_do; case f##_absy: v = rd(a_absy(1)); goto f##_do; \
  case f##_indx: v = rd(a_indx()); goto f##_do; case f##_indy: v = rd(a_indy(1)); goto f##_do;
  case 0x69: v = fetch(); adc(v); break; case 0x65: adc(rd(a_zp())); break; case 0x75: adc(rd(a_zpx())); break; case 0x6D: adc(rd(a_abs())); break;
  case 0x7D: adc(rd(a_absx(1))); break; case 0x79: adc(rd(a_absy(1))); break; case 0x61: adc(rd(a_indx())); break; case 0x71: adc(rd(a_indy(1))); break;
  case 0xE9: sbc(fetch()); break; case 0xE5: sbc(rd(a_zp())); break; case 0xF5: sbc(rd(a_zpx())); break; case 0xED: sbc(rd(a_abs())); break;
  case 0xFD: sbc(rd(a_absx(1))); break; case 0xF9: sbc(rd(a_absy(1))); break; case 0xE1: sbc(rd(a_indx())); break; case 0xF1: sbc(rd(a_indy(1))); break;
  case 0x29: A &= fetch(); nz(A); break; case 0x25: A &= rd(a_zp()); nz(A); break; case 0x35: A &= rd(a_zpx()); nz(A); break; case 0x2D: A &= rd(a_abs()); nz(A); break;
  case 0x3D: A &= rd(a_absx(1)); nz(A); break; case 0x39: A &= rd(a_absy(1)); nz(A); break; case 0x21: A &= rd(a_indx()); nz(A); break; case 0x31: A &= rd(a_indy(1)); nz(A); break;
  case 0x09: A |= fetch(); nz(A); break; case 0x05: A |= rd(a_zp()); nz(A); break; case 0x15: A |= rd(a_zpx()); nz(A); break; case 0x0D: A |= rd(a_abs()); nz(A); break;
  case 0x1D: A |= rd(a_absx(1)); nz(A); break; case 0x19: A |= rd(a_absy(1)); nz(A); break; case 0x01: A |= rd(a_indx()); nz(A); break; case 0x11: A |= rd(a_indy(1)); nz(A); break;
  case 0x49: A ^= fetch(); nz(A); break; case 0x45: A ^= rd(a_zp()); nz(A); break; case 0x55: A ^= rd(a_zpx()); nz(A); break; case 0x4D: A ^= rd(a_abs()); nz(A); break;
  case 0x5D: A ^= rd(a_absx(1)); nz(A); break; case 0x59: A ^= rd(a_absy(1)); nz(A); break; case 0x41: A ^= rd(a_indx()); nz(A); break; case 0x51: A ^= rd(a_indy(1)); nz(A); break;
  case 0xC9: cmp(A, fetch()); break; case 0xC5: cmp(A, rd(a_zp())); break; case 0xD5: cmp(A, rd(a_zpx())); break; case 0xCD: cmp(A, rd(a_abs())); break;
  case 0xDD: cmp(A, rd(a_absx(1))); break; case 0xD9: cmp(A, rd(a_absy(1))); break; case 0xC1: cmp(A, rd(a_indx())); break; case 0xD1: cmp(A, rd(a_indy(1))); break;
  case 0xE0: cmp(X, fetch()); break; case 0xE4: cmp(X, rd(a_zp())); break; case 0xEC: cmp(X, rd(a_abs())); break;
  case 0xC0: cmp(Y, fetch()); break; case 0xC4: cmp(Y, rd(a_zp())); break; case 0xCC: cmp(Y, rd(a_abs())); break;
  case 0x24: v = rd(a_zp()); goto bitop; case 0x2C: v = rd(a_abs());
  bitop: P = (P & ~(FZ | FN | FV)) | ((A & v) ? 0 : FZ) | (v & (FN | FV)); break;
#define RMW(o, fn) case o##6: a = a_zp(); wr(a, fn(rd(a))); break; case o##E: a = a_abs(); wr(a, fn(rd(a))); break; \
                   case o##6 + 0x10: a = a_zpx(); wr(a, fn(rd(a))); break; case o##E + 0x10: a = a_absx(0); wr(a, fn(rd(a))); break;
  case 0x06: a = a_zp(); wr(a, asl_(rd(a))); break; case 0x0E: a = a_abs(); wr(a, asl_(rd(a))); break;
  case 0x16: a = a_zpx(); wr(a, asl_(rd(a))); break; case 0x1E: a = a_absx(0); wr(a, asl_(rd(a))); break; case 0x0A: A = asl_(A); break;
  case 0x46: a = a_zp(); wr(a, lsr_(rd(a))); break; case 0x4E: a = a_abs(); wr(a, lsr_(rd(a))); break;
  case 0x56: a = a_zpx(); wr(a, lsr_(rd(a))); break; case 0x5E: a = a_absx(0); wr(a, lsr_(rd(a))); break; case 0x4A: A = lsr_(A); break;
  case 0x26: a = a_zp(); wr(a, rol_(rd(a))); break; case 0x2E: a = a_abs(); wr(a, rol_(rd(a))); break;
  case 0x36: a = a_zpx(); wr(a, rol_(rd(a))); break; case 0x3E: a = a_absx(0); wr(a, rol_(rd(a))); break; case 0x2A: A = rol_(A); break;
  case 0x66: a = a_zp(); wr(a, ror_(rd(a))); break; case 0x6E: a = a_abs(); wr(a, ror_(rd(a))); break;
  case 0x76: a = a_zpx(); wr(a, ror_(rd(a))); break; case 0x7E: a = a_absx(0); wr(a, ror_(rd(a))); break; case 0x6A: A = ror_(A); break;
  case 0xE6: a = a_zp(); v = rd(a) + 1; wr(a, v); nz(v); break; case 0xEE: a = a_abs(); v = rd(a) + 1; wr(a, v); nz(v); break;
  case 0xF6: a = a_zpx(); v = rd(a) + 1; wr(a, v); nz(v); break; case 0xFE: a = a_absx(0); v = rd(a) + 1; wr(a, v); nz(v); break;
  case 0xC6: a = a_zp(); v = rd(a) - 1; wr(a, v); nz(v); break; case 0xCE: a = a_abs(); v = rd(a) - 1; wr(a, v); nz(v); break;
  case 0xD6: a = a_zpx(); v = rd(a) - 1; wr(a, v); nz(v); break; case 0xDE: a = a_absx(0); v = rd(a) - 1; wr(a, v); nz(v); break;
  case 0xE8: X++; nz(X); break; case 0xCA: X--; nz(X); break; case 0xC8: Y++; nz(Y); break; case 0x88: Y--; nz(Y); break;
  case 0x4C: PC = fetch16(); break;
  case 0x6C: a = fetch16(); PC = rd(a) | (rd((a & 0xFF00) | ((a + 1) & 0xFF)) << 8); break;
  case 0x20: a = fetch16(); PC--; push(PC >> 8); push(PC & 255); PC = a; break;
  case 0x60: PC = pop(); PC |= pop() << 8; PC++; break;
  case 0x40: P = (pop() & ~FB) | 0x20; PC = pop(); PC |= pop() << 8; break;
  case 0x00: PC++; irq_enter(0xFFFE, 1); break;
  case 0x10: branch(!(P & FN)); break; case 0x30: branch(P & FN); break; case 0x50: branch(!(P & FV)); break; case 0x70: branch(P & FV); break;
  case 0x90: branch(!(P & FC)); break; case 0xB0: branch(P & FC); break; case 0xD0: branch(!(P & FZ)); break; case 0xF0: branch(P & FZ); break;
  case 0x18: P &= ~FC; break; case 0x38: P |= FC; break; case 0x58: P &= ~FI; break; case 0x78: P |= FI; break;
  case 0xB8: P &= ~FV; break; case 0xD8: P &= ~FD; break; case 0xF8: P |= FD; break; case 0xEA: break;
  default:
    if (!bad_op) fprintf(stderr, "opcode ilegal %02X en %04X\n", op, (u16)(PC - 1));
    bad_op = 1; break;
  }
  return CYC[op] + extra;
}

/* ---------------------------------------------------------------- VIC-II */
#define LINES 312
#define LINE_C 63
#define OUT_W 384
#define OUT_H 272
#define OUT_Y0 16          /* primera línea de raster capturada */
static u8 fb[OUT_H][OUT_W];
static const unsigned char PAL[16][3] = {{0,0,0},{255,255,255},{136,57,50},{103,182,189},{139,63,150},{85,160,73},{64,49,141},{191,206,114},
  {139,84,41},{87,66,0},{184,105,98},{80,80,80},{120,120,120},{148,224,137},{120,105,196},{159,159,159}};
static u16 vbank(void) { return (u16)((3 - ((cia2[0] | ~cia2[2]) & 3)) << 14); }
static u8 vrd(u16 off) {  /* lectura del VIC: 16 KB del banco; ROM de caracteres en 1000h-1FFFh de los bancos 0 y 2 (no está: se ve FFh) */
  u16 b = vbank(); off &= 0x3FFF;
  if ((b == 0 || b == 0x8000) && off >= 0x1000 && off < 0x2000) return 0xFF;
  return ram[b + off];
}
static int spr_starts = 0; static FILE *sprlog;
static int spr_on[8], spr_row[8], spr_ydup[8];
static int den_latch = 0;
static void vic_line_start(int ln) {
  /* sprites que empiezan: su Y coincide con la línea anterior */
  for (int i = 0; i < 8; i++) {
    if (spr_on[i]) {
      if (!(vic[0x17] & (1 << i)) || spr_ydup[i]) { spr_row[i]++; }
      spr_ydup[i] = (vic[0x17] & (1 << i)) ? !spr_ydup[i] : 0;
      if (spr_row[i] >= 21) spr_on[i] = 0;
    }
    if (!spr_on[i] && (vic[0x15] & (1 << i)) && vic[1 + 2 * i] == ((ln - 1) & 255)) { spr_on[i] = 1; spr_row[i] = 0; spr_ydup[i] = 0; if (i >= 2 && ln > 0x30 && ln < 0xF8) { spr_starts++; if (sprlog) { fputc(i, sprlog); fputc(ln & 255, sprlog); } } }
  }
}
static int badline(int ln) {
  if (ln == 0x30) den_latch = (vic[0x11] & 16) != 0;
  return den_latch && ln >= 0x30 && ln <= 0xF7 && (ln & 7) == (vic[0x11] & 7);
}
static void vic_render_line(int ln) {
  if (ln < OUT_Y0 || ln >= OUT_Y0 + OUT_H) return;
  u8 *o = fb[ln - OUT_Y0];
  u8 fg[OUT_W]; memset(fg, 0, sizeof fg);
  int rsel = vic[0x11] & 8, csel = vic[0x16] & 8;
  int top = rsel ? 0x33 : 0x37, bot = rsel ? 0xFB : 0xF7;
  int left = csel ? 32 : 39, right = csel ? 352 : 343;   /* en coordenadas de salida (x=32 es la columna 0) */
  int vborder = (ln < top || ln >= bot || !den_latch);
  u8 bg = vic[0x21] & 15;
  for (int x = 0; x < OUT_W; x++) o[x] = bg;
  if (!vborder) {
    int ys = vic[0x11] & 7, xs = vic[0x16] & 7;
    int yy = ln - 0x30 - ys;
    int ecm = vic[0x11] & 64, bmm = vic[0x11] & 32, mcm = vic[0x16] & 16;
    u16 scr = ((vic[0x18] >> 4) & 15) << 10, chr = ((vic[0x18] >> 1) & 7) << 11, bmp = (vic[0x18] & 8) << 10;
    if (yy >= 0 && (yy >> 3) < 25) {
      int row = yy >> 3, rl = yy & 7;
      for (int col = 0; col < 40; col++) {
        int idx = row * 40 + col;
        u8 c = vrd(scr + idx), cr = cram[idx] & 15, pat;
        u8 cols[4]; int mc = 0;
        if (bmm) {
          pat = vrd(bmp + idx * 8 + rl);
          if (mcm) { mc = 1; cols[0] = bg; cols[1] = c >> 4; cols[2] = c & 15; cols[3] = cr; }
          else { cols[0] = c & 15; cols[1] = c >> 4; }
        } else if (ecm) {
          pat = vrd(chr + (c & 63) * 8 + rl); cols[0] = vic[0x21 + (c >> 6)] & 15; cols[1] = cr;
        } else {
          pat = vrd(chr + c * 8 + rl);
          if (mcm && (cr & 8)) { mc = 1; cols[0] = bg; cols[1] = vic[0x22] & 15; cols[2] = vic[0x23] & 15; cols[3] = cr & 7; }
          else { cols[0] = bg; cols[1] = mcm ? (cr & 7) : cr; }
        }
        for (int px = 0; px < 8; px++) {
          int x = 32 + col * 8 + px + xs;
          if (x >= OUT_W) break;
          if (mc) { int b = (pat >> (6 - (px & 6))) & 3; o[x] = cols[b]; fg[x] = b >= 2; }
          else { int b = (pat >> (7 - px)) & 1; o[x] = cols[b]; fg[x] = b; }
        }
      }
    }
  }
  /* sprites: el 7 primero, el 0 encima */
  u16 scr = ((vic[0x18] >> 4) & 15) << 10;
  for (int i = 7; i >= 0; i--) {
    if (!spr_on[i]) continue;
    int sx = vic[2 * i] | ((vic[0x10] >> i) & 1) << 8;
    u16 ptr = vrd(scr + 0x3F8 + i) * 64 + spr_row[i] * 3;
    unsigned long bits = (vrd(ptr) << 16) | (vrd(ptr + 1) << 8) | vrd(ptr + 2);
    int xe = (vic[0x1D] >> i) & 1, mc = (vic[0x1C] >> i) & 1, behind = (vic[0x1B] >> i) & 1;
    for (int p = 0; p < 24; p++) {
      int c;
      if (mc) { int b = (bits >> (22 - (p & ~1))) & 3; if (!b) continue; c = b == 1 ? vic[0x25] : b == 2 ? vic[0x27 + i] : vic[0x26]; }
      else { if (!((bits >> (23 - p)) & 1)) continue; c = vic[0x27 + i]; }
      for (int d = 0; d <= xe; d++) {
        int x = sx - 24 + 32 + p * (xe + 1) + d;
        if (sx >= 0x1F8) x -= 0x1F8;   /* posiciones X altas: aparecen por la izquierda */
        if (x < 0 || x >= OUT_W) continue;
        if (behind && fg[x]) continue;
        o[x] = c & 15;
      }
    }
  }
  /* bordes */
  u8 bc = vic[0x20] & 15;
  if (vborder) for (int x = 0; x < OUT_W; x++) o[x] = bc;
  else { for (int x = 0; x < left; x++) o[x] = bc; for (int x = right; x < OUT_W; x++) o[x] = bc; }
}
static void saveppm(const char *fn) {
  FILE *f = fopen(fn, "wb"); fprintf(f, "P6\n%d %d\n255\n", OUT_W, OUT_H);
  for (int y = 0; y < OUT_H; y++) for (int x = 0; x < OUT_W; x++) fwrite(PAL[fb[y][x]], 1, 3, f);
  fclose(f);
}

/* ---------------------------------------------------------------- teclado */
static void setkeys(const char *k) {
  memset(kbd, 0xFF, 8); joy2 = 0xFF; joy1 = 0xFF; potx = 0xFF;
  for (; *k; k++) switch (*k) {
    case 'U': joy2 &= ~1; break; case 'D': joy2 &= ~2; break; case 'L': joy2 &= ~4; break; case 'R': joy2 &= ~8; break;
    case 'F': joy2 &= ~16; break; case '2': potx = 0; break;
    case 'S': kbd[7] &= ~0x10; break;              /* espacio */
    case 'H': kbd[3] &= ~0x20; break;              /* H */
    case 'Q': kbd[7] &= ~0x40; break; case 'A': kbd[1] &= ~0x04; break;
    case 'O': kbd[4] &= ~0x40; break; case 'P': kbd[5] &= ~0x02; break;
    case 'M': kbd[4] &= ~0x10; break; case 'N': kbd[4] &= ~0x80; break;
    case '1': kbd[7] &= ~0x01; break;
  }
}

int main(int argc, char **argv) {
  if (argc < 3) { fprintf(stderr, "uso: c64emu juego.prg guion [inicio_hex]\n"); return 1; }
  FILE *f = fopen(argv[1], "rb"); if (!f) { perror(argv[1]); return 1; }
  int lo = fgetc(f), hi = fgetc(f); u16 la = lo | (hi << 8);
  size_t n = fread(ram + la, 1, 65536 - la, f); fclose(f);
  if (argc > 3) PC = (u16)strtol(argv[3], 0, 16);
  else { /* busca SYS (token 9Eh) en la línea BASIC */
    PC = 0; for (int i = 0; i < 40 && la + i < 65535; i++) if (ram[la + i] == 0x9E) { PC = (u16)atoi((char *)ram + la + i + 1); break; }
    if (!PC) { fprintf(stderr, "sin SYS\n"); return 1; }
  }
  (void)n;
  cia2[0] = 3; cia2[2] = 3; vic[0x11] = 0x1B; vic[0x16] = 0xC8; vic[0x18] = 0x15;
  setkeys("");
  if (getenv("TRACEPC")) tracepc = strtol(getenv("TRACEPC"), 0, 16);
  if (getenv("TRACEN")) tracen = atoi(getenv("TRACEN"));
  ywlog = getenv("YWLOG") ? fopen(getenv("YWLOG"), "w") : 0;
  sprlog = getenv("SPRLOG") ? fopen(getenv("SPRLOG"), "wb") : 0;
  FILE *slog = getenv("SIDLOG") ? fopen(getenv("SIDLOG"), "wb") : 0;
  FILE *sc = fopen(argv[2], "r"); char line[256];
  static struct { int fr; char act[8]; char arg[200]; } ev[20000]; int nev = 0;
  while (fgets(line, sizeof line, sc)) {
    if (line[0] == '#' || line[0] == '\n') continue; ev[nev].arg[0] = 0;
    if (sscanf(line, "%7s %d %199s", ev[nev].act, &ev[nev].fr, ev[nev].arg) >= 2) nev++;
  }
  fclose(sc);
  int frame = 0, ei = 0; long budget = 0;
  for (;;) {
    while (ei < nev && ev[ei].fr <= frame) {
      if (!strcmp(ev[ei].act, "keys")) setkeys(strcmp(ev[ei].arg, ".") ? ev[ei].arg : "");
      else if (!strcmp(ev[ei].act, "shot")) saveppm(ev[ei].arg);
      else if (!strcmp(ev[ei].act, "ram")) { FILE *o = fopen(ev[ei].arg, "wb"); fwrite(ram, 1, 65536, o); fclose(o); }
      else if (!strcmp(ev[ei].act, "poke")) { unsigned a, v; sscanf(ev[ei].arg, "%x=%x", &a, &v); ram[a & 0xFFFF] = v; }
      else if (!strcmp(ev[ei].act, "prof")) profon = 1;
      else if (!strcmp(ev[ei].act, "psave")) { FILE *o = fopen(ev[ei].arg, "wb"); fwrite(prof, 8, 65536, o); fclose(o); }
      else if (!strcmp(ev[ei].act, "end")) {
        if (slog) fclose(slog);
        if (sprlog) fclose(sprlog);
        printf("frames=%d sidwrites=%ld PC=%04X%s\n", frame, sidwrites, PC, bad_op ? " OPCODE-ILEGAL" : "");
        return 0;
      }
      ei++;
    }
    curfr = frame;
    for (int ln = 0; ln < LINES; ln++) {
      raster = ln;
      vic_line_start(ln);
      if (ln == (vic[0x12] | ((vic[0x11] & 0x80) << 1))) vic[0x19] |= 1;
      int steal = badline(ln) ? 40 : 0;
      for (int i = 0; i < 8; i++) if (spr_on[i]) steal += 2;
      budget += LINE_C - steal;
      while (budget > 0) {
        if (!(P & FI) && (vic[0x19] & vic[0x1A] & 15)) { irq_enter(0xFFFE, 0); budget -= 7; continue; }
        u16 pc0 = PC;
        hist[histi++ & 31] = PC;
        if (tracepc >= 0 && PC == tracepc && tracen > 0) { fprintf(stderr, "prev:"); for (int k = 31; k >= 1; k--) fprintf(stderr, " %04X", hist[(histi - 1 - k) & 31]); fprintf(stderr, "\n"); }
        if (tracepc >= 0 && PC == tracepc && tracen-- > 0)
          fprintf(stderr, "@%04X f%d A=%02X X=%02X Y=%02X P=%02X S=%02X zp02-0F: %02X%02X %02X%02X %02X%02X %02X%02X %02X%02X\n", PC, frame, A, X, Y, P, S,
                  ram[3], ram[2], ram[5], ram[4], ram[7], ram[6], ram[9], ram[8], ram[11], ram[10]);
        int c = step(); budget -= c; cyc += c;
        if (profon) prof[pc0] += c;
      }
      vic_render_line(ln);
    }
    if (slog) fwrite(sid, 1, 25, slog);
    if (sprlog) { fputc(0xFF, sprlog); fputc(0xFF, sprlog); } spr_starts = 0;
    frame++;
    if (frame > 2000000) break;
  }
  return 0;
}
