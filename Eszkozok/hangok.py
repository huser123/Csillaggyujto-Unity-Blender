#!/usr/bin/env python3
"""Csillagrév – hangeffektek és zene szintézise (numpy, külső minta nélkül).

Használat:  python3 hangok.py <kimeneti_mappa>
Kimenet: 22 050 Hz-es, 16 bites mono WAV-fájlok.
"""
import os
import sys
import wave
import numpy as np

SR = 22050
rng = np.random.default_rng(42)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, a=0.005, d=0.2, curve=4.0):
    x = np.arange(n) / SR
    e = np.minimum(1.0, x / max(a, 1e-4))
    return e * np.exp(-np.maximum(0, x - a) / max(d, 1e-4) * curve / 4)




def lp_fast(x, cutoff):
    """Gyors aluláteresztő FFT-vel (hosszú jelekhez)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def hp_fast(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / (1 + (cutoff / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


def save(outdir, name, x, gain=0.9):
    x = np.asarray(x, dtype=np.float64)
    peak = np.max(np.abs(x)) or 1.0
    x = x / peak * gain
    data = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    with wave.open(os.path.join(outdir, f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("kész:", name, f"{len(x) / SR:.1f} s")


def reverb(x, decay=1.6, mix=0.3):
    n = int(SR * decay)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 5.0 / decay)
    ir = lp_fast(ir, 3500)
    L = len(x) + n - 1
    wet = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    wet /= np.max(np.abs(wet)) or 1
    out = np.concatenate([x, np.zeros(n - 1)])
    return out * (1 - mix) + wet * mix * np.max(np.abs(x))


# ---------------------------------------------------------------- effektek
def footsteps(outdir):
    for i in range(4):
        n = int(SR * 0.16)
        noise = rng.standard_normal(n)
        x = lp_fast(noise, 900 + i * 150) * env(n, 0.002, 0.05)
        thump = np.sin(2 * np.pi * (70 + i * 6) * t(0.16)) * env(n, 0.002, 0.04)
        save(outdir, f"lepes_{i + 1}", x + thump * 0.6, 0.5)


def jump(outdir):
    n = int(SR * 0.3)
    noise = hp_fast(rng.standard_normal(n), 400)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    save(outdir, "ugras", lp_fast(noise, 2500) * e, 0.45)


def land(outdir):
    n = int(SR * 0.35)
    x = lp_fast(rng.standard_normal(n), 500) * env(n, 0.002, 0.12)
    x += np.sin(2 * np.pi * 55 * t(0.35)) * env(n, 0.002, 0.1) * 0.8
    save(outdir, "erkezes", x, 0.75)


def grab(outdir):
    n = int(SR * 0.18)
    x = hp_fast(rng.standard_normal(n), 1200) * env(n, 0.001, 0.035)
    x += lp_fast(rng.standard_normal(n), 600) * env(n, 0.001, 0.06) * 0.6
    save(outdir, "kapaszkodas", x, 0.55)


def ignite(outdir):
    n = int(SR * 1.6)
    whoosh = lp_fast(rng.standard_normal(n), 1800) * np.minimum(1, t(1.6) / 0.15) * np.exp(-t(1.6) * 2.5)
    crack = np.zeros(n)
    for _ in range(40):
        p = rng.integers(int(SR * 0.1), n - 400)
        crack[p:p + 200] += hp_fast(rng.standard_normal(200), 2000) * np.exp(-np.arange(200) / 30) * rng.uniform(0.2, 0.8)
    body = np.sin(2 * np.pi * 110 * t(1.6)) * np.exp(-t(1.6) * 3) * 0.3
    save(outdir, "gyujtas", whoosh + crack * 0.5 + body, 0.8)


def bell(outdir):
    dur = 7.0
    x = np.zeros(int(SR * dur))
    tt = t(dur)
    f0 = 196.0  # G3
    partials = [(0.5, 0.6, 1.2), (1.0, 1.0, 2.6), (1.19, 0.5, 2.0), (1.5, 0.45, 1.6), (2.0, 0.55, 1.4),
                (2.51, 0.25, 0.9), (2.66, 0.2, 0.8), (3.01, 0.18, 0.6), (4.07, 0.12, 0.45), (5.4, 0.06, 0.3)]
    for ratio, amp, dec in partials:
        x += amp * np.sin(2 * np.pi * f0 * ratio * tt + rng.uniform(0, 6)) * np.exp(-tt / dec)
    strike = lp_fast(rng.standard_normal(len(x)), 3000) * np.exp(-tt / 0.02) * 0.6
    save(outdir, "harang", reverb(x + strike, 2.5, 0.25), 0.95)


def shard(outdir):
    notes = [880.0, 1108.7, 1318.5, 1760.0]
    out = np.zeros(int(SR * 1.6))
    for i, f in enumerate(notes):
        s = int(SR * 0.07 * i)
        n = int(SR * 0.9)
        tone = (np.sin(2 * np.pi * f * t(0.9)) + 0.3 * np.sin(2 * np.pi * f * 2.01 * t(0.9))) * env(n, 0.003, 0.35)
        out[s:s + n] += tone
    save(outdir, "szilank", reverb(out, 1.2, 0.3), 0.6)


def hay(outdir):
    n = int(SR * 0.9)
    x = np.zeros(n)
    for _ in range(90):
        p = rng.integers(0, n - 800)
        L = rng.integers(200, 800)
        x[p:p + L] += hp_fast(rng.standard_normal(L), 1500) * np.hanning(L) * rng.uniform(0.2, 1)
    x *= np.exp(-t(0.9) * 2.5)
    x += lp_fast(rng.standard_normal(n), 300) * env(n, 0.002, 0.15)
    save(outdir, "szena", x, 0.7)


def viewpoint(outdir):
    dur = 4.5
    tt = t(dur)
    chord = [261.6, 329.6, 392.0, 523.3, 659.3]
    x = np.zeros(len(tt))
    for i, f in enumerate(chord):
        a = np.minimum(1, tt / (0.8 + i * 0.15)) * np.exp(-np.maximum(0, tt - 2.0) * 1.2)
        x += np.sin(2 * np.pi * f * tt) * a * (0.9 - i * 0.1)
        x += 0.25 * np.sin(2 * np.pi * f * 2.003 * tt) * a
    swell = lp_fast(rng.standard_normal(len(tt)), 900) * np.sin(np.linspace(0, np.pi, len(tt))) * 0.3
    save(outdir, "kilato", reverb(x + swell, 2.0, 0.35), 0.6)


def ui_click(outdir):
    n = int(SR * 0.12)
    x = np.sin(2 * np.pi * 1200 * t(0.12)) * env(n, 0.001, 0.03)
    save(outdir, "kattintas", x, 0.35)


def ambience(outdir):
    dur = 24.0
    n = int(SR * dur)
    tt = t(dur)
    # szél: lassan hullámzó, sávszűrt zaj; a hurok végei összefésülve
    wind = lp_fast(rng.standard_normal(n), 420)
    wind *= 0.6 + 0.4 * np.sin(2 * np.pi * tt / dur * 2) * np.sin(2 * np.pi * tt / dur * 3 + 1)
    # tücskök: rövid, ismétlődő ciripelések
    crick = np.zeros(n)
    for c in range(3):
        f = 4200 + c * 380
        period = 0.9 + c * 0.27
        start = rng.uniform(0, 1)
        k = start
        while k < dur - 0.3:
            s = int(k * SR)
            for p in range(3):
                ss = s + int(p * 0.045 * SR)
                L = int(0.03 * SR)
                if ss + L < n:
                    crick[ss:ss + L] += np.sin(2 * np.pi * f * t(0.03)) * np.hanning(L)
            k += period * rng.uniform(0.8, 1.3)
    x = wind * 1.0 + crick * 0.05
    fade = int(SR * 1.5)
    x[:fade] = x[:fade] * np.linspace(0, 1, fade) + x[-fade:] * np.linspace(1, 0, fade)
    x = x[:-fade]
    save(outdir, "alkony_hatter", x, 0.45)


def music(outdir):
    """Csendes, pentaton pengetős hurok, lassú pad-del (64 s)."""
    bpm = 72
    beat = 60 / bpm
    bars = 16
    dur = bars * 4 * beat
    n = int(SR * dur)
    out = np.zeros(n + SR * 4)
    scale = [0, 2, 4, 7, 9]  # dúr pentaton
    base = 220.0  # A3
    chords = [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]]  # A, F#m, D, E
    def note(f, start, length, amp, kind="pluck"):
        L = int(SR * length)
        s = int(SR * start)
        tt = t(length)
        if kind == "pluck":
            w = (np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * 2 * f * tt) + 0.12 * np.sin(2 * np.pi * 3 * f * tt))
            e = np.exp(-tt * 3.2) * np.minimum(1, tt / 0.004)
        else:
            w = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f * 1.003 * tt) + 0.2 * np.sin(2 * np.pi * 2 * f * tt))
            e = np.minimum(1, tt / 1.2) * np.minimum(1, (length - tt) / 1.2)
        out[s:s + L] += w * e * amp
    melody_rng = np.random.default_rng(7)
    for bar in range(bars):
        ch = chords[(bar // 2) % 4]
        t0 = bar * 4 * beat
        if bar % 2 == 0:
            for c in ch:
                note(base / 2 * 2 ** (c / 12), t0, 8 * beat, 0.08, "pad")
        # arpeggio
        for k in range(8):
            if melody_rng.random() < 0.72:
                deg = scale[melody_rng.integers(0, 5)] + 12 * melody_rng.integers(0, 2)
                note(base * 2 ** (deg / 12), t0 + k * beat / 2, 1.6, 0.18 if k % 2 == 0 else 0.12)
    out = reverb(out, 2.8, 0.38)[: n + SR * 3]
    tail = out[n:n + SR * 3]
    loop = out[:n].copy()
    loop[: len(tail)] += tail
    save(outdir, "zene_alkony", loop, 0.55)


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(outdir, exist_ok=True)
    for f in (footsteps, jump, land, grab, ignite, bell, shard, hay, viewpoint, ui_click, ambience, music):
        f(outdir)


if __name__ == "__main__":
    main()
