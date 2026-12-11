#!/usr/bin/env python3
"""Banco: renderiza una canción de music.py (formato del reproductor) a WAV, simulando el PSG:
ondas cuadradas con los mismos periodos, la misma envolvente (volumen, caída, suelo) y 50 ticks/s."""
import sys, os, numpy as np, scipy.io.wavfile as W
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
CLOCK = 1789773
VOL = [0] + [10 ** ((v - 15) * 1.5 / 20) for v in range(1, 16)]   # escala logarítmica del AY


def channel_ticks(name, ev, ins, loops):
    import music as M
    vol0, dec, floor = ins
    per = M.periods()
    out = []
    for _ in range(loops):
        for n, d in ev:
            v, cnt = (0 if n == 0x60 else vol0), dec
            for k in range(d):
                out.append((0 if n == 0x60 else per[n], v))
                cnt -= 1
                if cnt == 0:
                    cnt = dec
                    if v > floor:
                        v -= 1
    return out


def render(song_name, path, loops=2, sr=44100):
    import uz_music  # noqa: registra las canciones
    import music as M
    s = [x for x in M.SONGS if x[0] == song_name][0]
    name, unit, loop, im, mel, ib, bas = s
    ea, _ = M.seq(mel, unit); eb, _ = M.seq(bas, unit)
    A = channel_ticks(name, ea, im, loops); B = channel_ticks(name, eb, ib, loops)
    spt = sr // 50
    y = np.zeros(len(A) * spt)
    t = np.arange(spt)
    pha = [0.0, 0.0]
    for ch, data in enumerate((A, B)):
        for i, (p, v) in enumerate(data):
            if p == 0 or v == 0:
                continue
            f = CLOCK / (16 * p)
            ph = pha[ch] + 2 * np.pi * f * t / sr
            y[i * spt:(i + 1) * spt] += np.sign(np.sin(ph)) * VOL[v] * 0.3
            pha[ch] = ph[-1]
    y = np.clip(y, -1, 1)
    W.write(path, sr, (y * 32000).astype(np.int16))


if __name__ == '__main__':
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)
