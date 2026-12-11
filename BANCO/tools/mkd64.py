#!/usr/bin/env python3
"""Imagen de disco 1541 (.d64, 35 pistas) con ficheros PRG. Uso: make_d64([(nombre, bytes)], salida, título, id)."""

SECTORS = [21] * 17 + [19] * 7 + [18] * 6 + [17] * 5


def ts_offset(t, s):
    return (sum(SECTORS[:t - 1]) + s) * 256


def petscii(name, n=16):
    b = bytes(ord(c) if 32 <= ord(c) < 128 else 32 for c in name.upper())[:n]
    return b + b'\xa0' * (n - len(b))


def make_d64(files, out, title='DISCO', ident='00'):
    img = bytearray(174848)
    used = {(18, 0), (18, 1)}
    # pistas para datos: de la 17 hacia abajo y de la 19 hacia arriba (intercalado 10)
    order = [t for t in range(17, 0, -1)] + [t for t in range(19, 36)]
    entries = []

    def alloc_chain(data):
        blocks = [data[i:i + 254] for i in range(0, len(data), 254)] or [b'']
        secs = []
        for t in order:
            n = SECTORS[t - 1]
            s = 0
            avail = [x for x in range(n) if (t, x) not in used]
            k = 0
            while avail and len(secs) < len(blocks):
                x = avail[(k * 10) % len(avail)]
                secs.append((t, x)); used.add((t, x)); avail.remove(x); k += 1
            if len(secs) == len(blocks):
                break
        for i, (t, s) in enumerate(secs):
            off = ts_offset(t, s)
            blk = blocks[i]
            if i + 1 < len(secs):
                img[off] = secs[i + 1][0]; img[off + 1] = secs[i + 1][1]
            else:
                img[off] = 0; img[off + 1] = len(blk) + 1
            img[off + 2:off + 2 + len(blk)] = blk
        return secs

    for name, data in files:
        secs = alloc_chain(data)
        entries.append((name, secs[0], len(secs)))
    # directorio (18/1)
    off = ts_offset(18, 1)
    img[off] = 0; img[off + 1] = 0xFF
    for i, (name, (t, s), n) in enumerate(entries):
        e = off + i * 32
        img[e + 2] = 0x82
        img[e + 3] = t; img[e + 4] = s
        img[e + 5:e + 21] = petscii(name)
        img[e + 30] = n & 255; img[e + 31] = n >> 8
    # BAM (18/0)
    b = ts_offset(18, 0)
    img[b] = 18; img[b + 1] = 1; img[b + 2] = 0x41
    for t in range(1, 36):
        n = SECTORS[t - 1]
        free = [x for x in range(n) if (t, x) not in used]
        e = b + 4 * t
        img[e] = len(free)
        bits = 0
        for x in free: bits |= 1 << x
        img[e + 1] = bits & 255; img[e + 2] = (bits >> 8) & 255; img[e + 3] = (bits >> 16) & 255
    img[b + 0x90:b + 0xA0] = petscii(title)
    img[b + 0xA0] = 0xA0; img[b + 0xA1] = 0xA0
    img[b + 0xA2:b + 0xA4] = petscii(ident, 2)
    img[b + 0xA4] = 0xA0
    img[b + 0xA5] = ord('2'); img[b + 0xA6] = ord('A')
    img[b + 0xA7:b + 0xAB] = b'\xa0' * 4
    open(out, 'wb').write(img)
