#!/usr/bin/env python3
"""Banco: adapta una pista de audio (ogg/wav) a dos voces de PSG (melodía + bajo).
Uso: ogg2psg.py pista.ogg [bpm] [desde_compás] [compases]  -> imprime las cadenas para music.song()
Método: tempo y fase por flujo espectral; melodía por ataques de nota (no por energía, que
recogería los pads); acordes por plantillas de tríadas con peso del bajo; todo cuantizado a corcheas
y ajustado a la tonalidad detectada."""
import sys, subprocess, tempfile, os
import numpy as np
import scipy.io.wavfile as W
import scipy.signal as sg

NAMES = 'C C# D D# E F F# G G# A A# B'.split()


def load(path, sr=22050):
    tmp = tempfile.mktemp(suffix='.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(sr), tmp], check=True)
    sr, x = W.read(tmp)
    os.remove(tmp)
    return sr, x.astype(float) / 32768


def tempo_phase(x, sr, bpm=None):
    n, hop = 2048, 256
    f, t, Z = sg.stft(x, sr, nperseg=n, noverlap=n - hop)
    lm = np.log1p(100 * np.abs(Z))
    flux = np.maximum(0, np.diff(lm, axis=1)).sum(0)
    flux -= flux.mean()
    fr = sr / hop
    if bpm is None:
        ac = np.correlate(flux, flux, 'full')[len(flux) - 1:]
        bpm = max(np.arange(70, 190, 0.5), key=lambda b: sum(ac[int(round(60 / b * fr * k))] for k in range(1, 9)))
    spb = 60 / bpm
    best = max(np.arange(0, spb, 0.01), key=lambda p: flux[np.clip(((p + np.arange(0, len(x) / sr, spb / 2)) * fr).astype(int), 0, len(flux) - 1)].sum())
    return bpm, best


def key_from_chords(chs):
    # tónica = raíz menor más frecuente en los acordes
    cnt = np.zeros(12)
    for r, q in chs:
        cnt[r] += 2 if q == 3 else 1
    tonic = int(cnt.argmax())
    minor = [0, 2, 3, 5, 7, 8, 10]
    return tonic, [(tonic + s) % 12 for s in minor] + [(tonic + 11) % 12]


def key_scale(x, sr):
    f, t, Z = sg.stft(x, sr, nperseg=4096, noverlap=4096 - 1024)
    M = np.abs(Z).sum(1)
    c = np.zeros(12)
    for i, fq in enumerate(f):
        if 60 < fq < 2000:
            c[int(round(12 * np.log2(fq / 440) + 69)) % 12] += M[i]
    minor = [0, 2, 3, 5, 7, 8, 10]
    tonic = max(range(12), key=lambda r: sum(c[(r + s) % 12] for s in minor) + c[r])
    return tonic, [(tonic + s) % 12 for s in minor] + [(tonic + 11) % 12]   # menor natural + sensible


def chords(x, sr, bpm, ph):
    n, hop = 8192, 512
    f, t, Z = sg.stft(x, sr, nperseg=n, noverlap=n - hop)
    M = np.abs(Z); fr = sr / hop
    half = 60 / bpm * 2
    out = []
    for i in range(int((len(x) / sr - ph) / half)):
        a, b = int((ph + i * half) * fr), int((ph + (i + 1) * half) * fr)
        sp = M[:, a:b].mean(1)
        cb, ch = np.zeros(12), np.zeros(12)
        for k, fq in enumerate(f):
            if 35 < fq < 1200:
                pc = int(round(12 * np.log2(fq / 440) + 69)) % 12
                (cb if fq < 130 else ch)[pc] += sp[k] ** 2
        cb /= cb.max() + 1e-9; ch /= ch.max() + 1e-9
        cands = [(r, q) for r in range(12) for q in (3, 4)]
        r, q = max(cands, key=lambda rq: ch[rq[0]] + ch[(rq[0] + rq[1]) % 12] + ch[(rq[0] + 7) % 12] + 1.5 * cb[rq[0]])
        out.append((r, q))
    return out


def melody(x, sr, bpm, ph, lo=60, hi=90):
    n, hop = 4096, 256
    f, t, Z = sg.stft(x, sr, nperseg=n, noverlap=n - hop)
    M = np.abs(Z); fr = sr / hop
    P = np.zeros((hi - lo + 1, M.shape[1]))
    for j, m in enumerate(range(lo, hi + 1)):
        f0 = 440 * 2 ** ((m - 69) / 12)
        for h in (1, 2, 3):
            k = int(round(f0 * h * n / sr))
            P[j] += M[k - 1:k + 2].max(0) / h
    L = np.log1p(50 * P)
    dL = np.pad(np.maximum(0, L[:, 3:] - L[:, :-3]), ((0, 0), (3, 0)))
    step = 60 / bpm / 2
    out = []
    for i in range(int((len(x) / sr - ph) / step)):
        a, b = int((ph + i * step - 0.03) * fr), int((ph + i * step + 0.12) * fr)
        score = dL[:, a:b].max(1) * L[:, a + 2:b + 6].mean(1)
        out.append(lo + int(score.argmax()))
    return out


def nn(m):
    return f'{NAMES[m % 12]}{m // 12 - 1}'


def arrange(mel, chs, scale, bar0, nbars, lead_lo=65, lead_hi=86):
    """Devuelve (melodía, bajo) en formato de music.song(): duraciones en corcheas."""
    # melodía: cada nota en la octava más cercana a la anterior (dentro del registro del solista),
    # notas fuera de escala al grado más cercano y repetidas ligadas
    notes = []
    prev = (lead_lo + lead_hi) // 2
    for i in range(bar0 * 8, (bar0 + nbars) * 8):
        pc = mel[i] % 12
        if pc not in scale:
            pc = min(((pc - 1) % 12, (pc + 1) % 12), key=lambda v: v not in scale)
        opts = [pc + 12 * o for o in range(3, 9) if lead_lo <= pc + 12 * o <= lead_hi]
        m = min(opts, key=lambda v: abs(v - prev))
        notes.append(m)
        prev = m
    mtoks = []
    i = 0
    while i < len(notes):
        j = i
        while j + 1 < len(notes) and notes[j + 1] == notes[i] and (j + 1) % 8 != 0 and j - i < 3:
            j += 1
        mtoks.append(f'{nn(notes[i])}/{j - i + 1}')
        i = j + 1
    # bajo: raíz por medio compás con patrón raíz-raíz-octava-raíz (corcheas)
    btoks = []
    for h in range(bar0 * 2, (bar0 + nbars) * 2):
        r, q = chs[min(h, len(chs) - 1)]
        root = 36 + r if r >= 5 else 48 + r      # entre F2 y E3
        root = root if root <= 52 else root - 12
        btoks += [f'{nn(root)}/1', f'{nn(root)}/1', f'{nn(root + 12)}/1', f'{nn(root)}/1']
    return ' '.join(mtoks), ' '.join(btoks)


if __name__ == '__main__':
    path = sys.argv[1]
    bpm = float(sys.argv[2]) if len(sys.argv) > 2 else None
    bar0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    nbars = int(sys.argv[4]) if len(sys.argv) > 4 else 32
    sr, x = load(path)
    bpm, ph = tempo_phase(x, sr, bpm)
    chs = chords(x, sr, bpm, ph)
    tonic, scale = key_from_chords(chs)
    mel = melody(x, sr, bpm, ph)
    m, b = arrange(mel, chs, scale, bar0, nbars)
    print(f'# tempo {bpm} bpm, fase {ph:.2f} s, tónica {NAMES[tonic]} menor')
    print('MEL =', repr(m))
    print('BAS =', repr(b))
