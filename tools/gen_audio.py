#!/usr/bin/env python3
"""WANTED: CAIRO — procedural audio generator (numpy only).
Outputs WAV loops & one-shots into Assets/Game/Resources/Audio/.
Style: Cairo street ambience, Egyptian percussion & maqam-flavoured radio loops.
"""
import math
import os
import struct
import sys
import wave

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Audio")
SR = 22050  # mobile-friendly sample rate


def ensure(sub):
    p = os.path.join(OUT, sub)
    os.makedirs(p, exist_ok=True)
    return p


def write_wav(path, data, sr=SR):
    """data: float32 array in [-1,1], shape (n,) mono or (n,2) stereo"""
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    data = np.clip(data, -1.0, 1.0)
    pcm = (data * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print("WAV", os.path.basename(path), f"{os.path.getsize(path)//1024} KB")


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env_ad(n, attack=0.01, decay=0.3, curve=2.0):
    a = max(1, int(attack * SR))
    e = np.ones(n, dtype=np.float32)
    e[:a] = np.linspace(0, 1, a)
    d = np.exp(-np.linspace(0, curve * 3, max(1, n - a)))
    e[a:] = d[: n - a]
    return e


def lowpass(x, cutoff, sr=SR):
    """simple one-pole lowpass"""
    a = math.exp(-2 * math.pi * cutoff / sr)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lowpass_fast(x, cutoff, sr=SR):
    """vectorized approximation via FFT brickwall-ish"""
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    X[freqs > cutoff] *= 0.0
    return np.fft.irfft(X, n).astype(np.float32)


def highpass_fast(x, cutoff, sr=SR):
    n = len(x)
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    X[freqs < cutoff] *= 0.0
    return np.fft.irfft(X, n).astype(np.float32)


def bandpass(x, lo, hi, sr=SR):
    return highpass_fast(lowpass_fast(x, hi, sr), lo, sr)


def pink_noise(n, rng):
    white = rng.standard_normal(n).astype(np.float32)
    X = np.fft.rfft(white)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1.0
    X /= np.sqrt(f)
    out = np.fft.irfft(X, n).astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out


def loop_seamless(x, fade=0.25):
    """crossfade tail into head for a perfect loop"""
    n = len(x)
    f = min(int(fade * SR), n // 4)
    head = x[:f].copy()
    tail = x[-f:].copy()
    ramp = np.linspace(0, 1, f, dtype=np.float32)
    x[:f] = head * ramp + tail * (1 - ramp)
    return x[: n - f]


# ------------------------------------------------------------------ instruments
def pluck(freq, dur, rng, bright=0.5, decay=6.0):
    """Karplus-Strong style oud/sitartar pluck"""
    n = int(dur * SR)
    period = max(2, int(SR / freq))
    buf = rng.standard_normal(period).astype(np.float32)
    buf = lowpass_fast(buf, 2000 + 6000 * bright)
    out = np.empty(n, dtype=np.float32)
    idx = 0
    damp = 0.996
    for i in range(n):
        cur = buf[idx]
        nxt = buf[(idx + 1) % period]
        buf[idx] = damp * 0.5 * (cur + nxt)
        out[i] = cur
        idx = (idx + 1) % period
    out *= np.exp(-np.linspace(0, decay, n)).astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out


def sine(freq, dur, rng=None, phase=0.0):
    t = t_axis(dur)
    return np.sin(2 * np.pi * freq * t + phase).astype(np.float32)


def saw(freq, dur, detune=0.0):
    t = t_axis(dur)
    ph = (t * freq * (1 + detune)) % 1.0
    return (2 * ph - 1).astype(np.float32)


def darbuka(dur, rng, pattern=("D", ".", "T", ".", "D", "D", "T", "."), bpm=95):
    """DumTek percussion loop. D=dum(low) T=tek(high) d=slap . =rest"""
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    beat = 60.0 / bpm
    step = beat / 2
    def hit(buf, start, kind):
        m = int(0.18 * SR)
        i0 = int(start * SR)
        if i0 >= n:
            return
        m = min(m, n - i0)
        tt = np.arange(m) / SR
        if kind == "D":  # dum: low resonant
            sig = (np.sin(2 * np.pi * 95 * tt) * 1.0 +
                   np.sin(2 * np.pi * 143 * tt) * 0.4) * np.exp(-tt * 26)
            sig += rng.standard_normal(m).astype(np.float32) * np.exp(-tt * 90) * 0.5
        elif kind == "T":  # tek: crisp rim
            sig = (np.sin(2 * np.pi * 620 * tt) * 0.6 +
                   rng.standard_normal(m).astype(np.float32) * 0.8) * np.exp(-tt * 55)
            sig = highpass_fast(sig, 300)
        else:  # slap
            sig = rng.standard_normal(m).astype(np.float32) * np.exp(-tt * 70)
            sig = bandpass(sig, 700, 5200)
        buf[i0:i0 + m] += (sig * 0.9).astype(np.float32)
    idx = 0.0
    while idx < dur:
        kind = pattern[int(round(idx / step)) % len(pattern)]
        if kind != ".":
            hit(out, idx, kind)
        idx += step
    return out


def bass_line(notes, dur_per, rng, waveform="sine"):
    """notes: list of (freq, start_beat, len_beats) in whole-loop beats"""
    total = int(dur_per * len(notes) * 0 + dur_per)  # unused
    return None


# ------------------------------------------------------------------ ambience
def amb_street_day(dur=14.0, seed=7):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    base = pink_noise(n, rng) * 0.35
    base = lowpass_fast(base, 900)
    # distant traffic rumble
    t = t_axis(dur)
    rumble = (np.sin(2 * np.pi * 47 * t) * 0.05 +
              np.sin(2 * np.pi * 71 * t + 1.3) * 0.03).astype(np.float32)
    rumble *= (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)).astype(np.float32)
    out = base + rumble
    # crowd murmur: filtered noise bursts
    for _ in range(60):
        start = rng.uniform(0, dur - 1.2)
        ln = rng.uniform(0.4, 1.1)
        m = int(ln * SR)
        i0 = int(start * SR)
        murmur = rng.standard_normal(m).astype(np.float32)
        murmur = bandpass(murmur, 300, 1400)
        murmur *= np.hanning(m).astype(np.float32) * rng.uniform(0.05, 0.12)
        out[i0:i0 + m] += murmur
    # horns (short beeps)
    for _ in range(5):
        start = rng.uniform(0.5, dur - 1.0)
        f = rng.choice([440, 494, 523, 392])
        ln = rng.uniform(0.12, 0.3)
        m = int(ln * SR)
        i0 = int(start * SR)
        tt = np.arange(m) / SR
        beep = np.sign(np.sin(2 * np.pi * f * tt)) * 0.06
        beep *= np.minimum(1, tt * 30) * np.exp(-tt * 4)
        out[i0:i0 + m] += beep.astype(np.float32)
    # birds (day)
    for _ in range(14):
        start = rng.uniform(0, dur - 0.5)
        f0 = rng.uniform(2400, 3600)
        ln = rng.uniform(0.08, 0.2)
        m = int(ln * SR)
        i0 = int(start * SR)
        tt = np.arange(m) / SR
        chirp = np.sin(2 * np.pi * (f0 + 900 * np.sin(2 * np.pi * 18 * tt)) * tt)
        chirp *= np.exp(-tt * 18) * 0.05
        out[i0:i0 + m] += chirp.astype(np.float32)
    # occasional distant shout (non-speech vocalization)
    out = loop_seamless(out, 0.6)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def amb_market(dur=14.0, seed=13):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    base = lowpass_fast(pink_noise(n, rng), 1400) * 0.5
    out = base
    # dense crowd
    for _ in range(140):
        start = rng.uniform(0, dur - 0.9)
        ln = rng.uniform(0.3, 0.85)
        m = int(ln * SR)
        i0 = int(start * SR)
        murmur = bandpass(rng.standard_normal(m).astype(np.float32), 350, 1700)
        murmur *= np.hanning(m).astype(np.float32) * rng.uniform(0.05, 0.11)
        out[i0:i0 + m] += murmur
    # clatter (metal/goods)
    for _ in range(26):
        start = rng.uniform(0, dur - 0.3)
        m = int(0.12 * SR)
        i0 = int(start * SR)
        cl = rng.standard_normal(m).astype(np.float32) * np.exp(-np.linspace(0, 14, m))
        cl = bandpass(cl, 1500, 8000) * rng.uniform(0.05, 0.14)
        out[i0:i0 + m] += cl
    # distant radio (musical blips)
    for _ in range(3):
        start = rng.uniform(0, dur - 3)
        ln = rng.uniform(1.5, 2.8)
        m = int(ln * SR)
        i0 = int(start * SR)
        tt = np.arange(m) / SR
        mel = sum(np.sin(2 * np.pi * f * tt + np.sin(2 * np.pi * 5 * tt))
                  for f in (660, 880, 990)) / 3
        mel *= (0.5 + 0.5 * np.sin(2 * np.pi * 3 * tt))
        seg = (mel * 0.04).astype(np.float32)
        seg = lowpass_fast(seg, 2600)
        out[i0:i0 + m] += seg
    out = loop_seamless(out, 0.6)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.9


def amb_night(dur=14.0, seed=21):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = lowpass_fast(pink_noise(n, rng), 500) * 0.3
    t = t_axis(dur)
    out += (np.sin(2 * np.pi * 55 * t) * 0.03).astype(np.float32)
    # crickets
    for _ in range(22):
        start = rng.uniform(0, dur - 1.4)
        f = rng.uniform(4300, 5400)
        ln = rng.uniform(0.7, 1.3)
        m = int(ln * SR)
        i0 = int(start * SR)
        tt = np.arange(m) / SR
        pulse = (np.sin(2 * np.pi * f * tt) > 0).astype(np.float32)
        pulse = pulse * (np.sin(2 * np.pi * 24 * tt) > 0.2)
        seg = pulse * 0.02 * np.hanning(m).astype(np.float32)
        out[i0:i0 + m] += seg
    # sparse distant traffic
    for _ in range(3):
        start = rng.uniform(0, dur - 2.5)
        ln = rng.uniform(1.5, 2.4)
        m = int(ln * SR)
        i0 = int(start * SR)
        pass_by = lowpass_fast(rng.standard_normal(m).astype(np.float32), 350)
        pass_by *= np.hanning(m).astype(np.float32) * 0.12
        out[i0:i0 + m] += pass_by
    out = loop_seamless(out, 0.6)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.8


def amb_nile(dur=14.0, seed=33):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    # lapping water: AM filtered noise
    noise = pink_noise(n, rng)
    t = t_axis(dur)
    am = (0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * t + np.sin(2 * np.pi * 0.13 * t))).astype(np.float32)
    out = bandpass(noise, 300, 3000) * am * 0.7
    # breeze
    out += lowpass_fast(pink_noise(n, rng), 700) * 0.25
    # distant boat motor hum
    motor = (np.sin(2 * np.pi * 88 * t) + 0.5 * np.sin(2 * np.pi * 132 * t)).astype(np.float32)
    motor *= 0.04 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t))
    out += lowpass_fast(motor, 400)
    out = loop_seamless(out, 0.6)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def amb_cafe(dur=12.0, seed=41):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = lowpass_fast(pink_noise(n, rng), 1100) * 0.35
    for _ in range(70):
        start = rng.uniform(0, dur - 0.8)
        ln = rng.uniform(0.3, 0.7)
        m = int(ln * SR)
        i0 = int(start * SR)
        murmur = bandpass(rng.standard_normal(m).astype(np.float32), 400, 1500)
        murmur *= np.hanning(m).astype(np.float32) * rng.uniform(0.04, 0.09)
        out[i0:i0 + m] += murmur
    # cups & spoons
    for _ in range(16):
        start = rng.uniform(0, dur - 0.3)
        m = int(0.1 * SR)
        i0 = int(start * SR)
        clink = np.sin(2 * np.pi * rng.uniform(2200, 3800) * np.arange(m) / SR)
        clink *= np.exp(-np.linspace(0, 16, m)) * rng.uniform(0.04, 0.1)
        out[i0:i0 + m] += clink.astype(np.float32)
    out = loop_seamless(out, 0.5)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


# ------------------------------------------------------------------ engines
def engine_loop(dur=6.0, base_rpm_hz=46.0, seed=3, growl=1.0):
    """loopable combustion engine: harmonic stack + sub thump"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = t_axis(dur)
    out = np.zeros(n, dtype=np.float32)
    for h in range(1, 14):
        amp = (1.0 / h) * (0.7 if h % 2 == 0 else 1.0)
        jitter = 1 + 0.004 * np.sin(2 * np.pi * (0.7 + 0.13 * h) * t)
        out += (np.sin(2 * np.pi * base_rpm_hz * h * t * jitter) * amp).astype(np.float32)
    out *= 0.25 * growl
    # intake hiss
    hiss = bandpass(rng.standard_normal(n).astype(np.float32), 900, 4500)
    hiss *= 0.03 * (0.6 + 0.4 * np.sin(2 * np.pi * 1.5 * t))
    out += hiss
    # exhaust burble
    burble = np.sign(np.sin(2 * np.pi * base_rpm_hz * 0.5 * t)).astype(np.float32)
    burble = lowpass_fast(burble, 300) * 0.06
    out += burble
    out = loop_seamless(out, 0.4)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.9


def one_shot_engine_start(dur=1.6, seed=5):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = t_axis(dur)
    # crank: rhythmic low pulses ramping up
    crank = np.zeros(n, dtype=np.float32)
    rate = np.linspace(14, 42, n)
    phase = np.cumsum(2 * np.pi * rate / SR)
    crank = (np.sin(phase) * 0.5 + np.sin(phase * 2) * 0.2).astype(np.float32)
    crank *= np.minimum(1, t * 4) * np.exp(-t * 0.8)
    # starter whine
    whine = np.sin(2 * np.pi * (900 + 400 * t) * t) * 0.1 * np.exp(-t * 3)
    out = crank * 0.7 + whine.astype(np.float32)
    # catch: rev blip
    i0 = int(0.9 * SR)
    m = n - i0
    rev = np.sin(2 * np.pi * np.cumsum(np.linspace(70, 160, m)) / SR) * 0.4
    rev *= np.exp(-np.linspace(0, 5, m)).astype(np.float32)
    out[i0:] += rev.astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.9


def horn(dur=0.55, seed=9):
    rng = np.random.default_rng(seed)
    t = t_axis(dur)
    # dual-tone "bip bip" style
    sig = (np.sign(np.sin(2 * np.pi * 370 * t)) * 0.5 +
           np.sign(np.sin(2 * np.pi * 466 * t)) * 0.5)
    gate = ((t % 0.3) < 0.16).astype(np.float32)
    env = np.minimum(1, t * 60) * np.exp(-t * 1.2)
    out = (sig * gate * env * 0.5).astype(np.float32)
    out = lowpass_fast(out, 3200)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out


def tire_skid(dur=1.1, seed=11):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    squeal = np.sin(2 * np.pi * np.cumsum(np.linspace(950, 700, n)) / SR).astype(np.float32)
    t = np.arange(n) / SR
    env = np.minimum(1, t * 8) * np.exp(-t * 2.5)
    out = (noise * 0.5 + squeal * 0.5) * env
    out = bandpass(out.astype(np.float32), 600, 6500)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.8


def crash_soft(dur=0.9, seed=17):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * 70 * np.exp(-t * 6) * t) * np.exp(-t * 9)
    crunch = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 14)
    crunch = bandpass(crunch, 400, 6000)
    metal = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 8)
                for f in (520, 830, 1240)) * 0.1
    out = (thud * 0.8 + crunch * 0.5 + metal).astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def door(dur=0.7, seed=19, closing=True):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    # handle click + swing creak
    click = rng.standard_normal(int(0.05 * SR)).astype(np.float32)
    click = bandpass(click, 1800, 7000) * np.exp(-np.linspace(0, 12, len(click)))
    out = np.zeros(n, dtype=np.float32)
    out[:len(click)] += click * 0.8
    creak_n = int(0.4 * SR)
    creak = bandpass(rng.standard_normal(creak_n).astype(np.float32), 300, 1200)
    creak *= np.hanning(creak_n).astype(np.float32) * 0.15
    out[int(0.05 * SR):int(0.05 * SR) + creak_n] += creak
    # slam
    i0 = int((dur - 0.22) * SR)
    m = n - i0
    slam = np.sin(2 * np.pi * 90 * np.arange(m) / SR) * np.exp(-np.linspace(0, 10, m))
    slam += rng.standard_normal(m).astype(np.float32) * np.exp(-np.linspace(0, 25, m)) * 0.6
    out[i0:] += (slam * 0.7).astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def footstep(dur=0.28, seed=23, surface="concrete"):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    if surface == "concrete":
        step = bandpass(noise, 250, 4200)
    else:  # gravel / dirt
        step = bandpass(noise, 500, 7000)
    step *= np.exp(-t * 34)
    thump = np.sin(2 * np.pi * 120 * t) * np.exp(-t * 40) * 0.4
    out = (step * 0.8 + thump).astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.7


def ui_click(dur=0.12):
    t = t_axis(dur)
    out = (np.sin(2 * np.pi * 1180 * t) * 0.5 + np.sin(2 * np.pi * 1770 * t) * 0.3)
    out *= np.exp(-t * 42)
    return (out * 0.7).astype(np.float32)


def ui_back(dur=0.16):
    t = t_axis(dur)
    f = np.linspace(760, 520, len(t))
    out = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26)
    return (out * 0.7).astype(np.float32)


def ui_success(dur=0.9, seed=29):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    notes = [523.25, 659.25, 783.99, 1046.5]  # C E G C
    for i, f in enumerate(notes):
        seg = pluck(f, dur - i * 0.12, rng, bright=0.7, decay=4.0)
        i0 = int(i * 0.11 * SR)
        m = min(len(seg), n - i0)
        out[i0:i0 + m] += seg[:m] * 0.6
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def ui_fail(dur=0.7, seed=31):
    t = t_axis(dur)
    f = np.linspace(420, 190, len(t))
    out = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4)
    out += np.sin(2 * np.pi * 98 * t) * 0.3 * np.exp(-t * 3)
    return (out * 0.6).astype(np.float32)


def ui_money(dur=0.5, seed=37):
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), dtype=np.float32)
    for i, f in enumerate((1318.5, 1760.0)):
        seg = pluck(f, 0.3, rng, bright=0.9, decay=6)
        i0 = int(i * 0.07 * SR)
        m = min(len(seg), len(out) - i0)
        out[i0:i0 + m] += seg[:m] * 0.7
    # coin ring
    t = t_axis(dur)
    out += np.sin(2 * np.pi * 2637 * t) * 0.08 * np.exp(-t * 9)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.8


def notification(dur=0.45):
    t = t_axis(dur)
    out = np.sin(2 * np.pi * 880 * t) * (t < 0.12) + np.sin(2 * np.pi * 1174 * t) * (t > 0.14) * (t < 0.3)
    env = np.minimum(1, t * 30)
    return (out * env * 0.5).astype(np.float332 if False else np.float32)


def whoosh(dur=0.6, seed=43):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    t = np.arange(n) / SR
    # sweeping bandpass via amplitude of two bands mixed over time
    low = lowpass_fast(noise, 700)
    high = highpass_fast(noise, 2500)
    mix = np.sin(np.pi * t / dur).astype(np.float32)
    out = low * (1 - mix) + high * mix
    out *= np.sin(np.pi * t / dur).astype(np.float32) ** 1.5
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.7


def sting_dramatic(dur=2.4, seed=47):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = t_axis(dur)
    # low swell (Hijaz-ish tension: D, Eb, F#, G)
    out = np.zeros(n, dtype=np.float32)
    for f, a in ((73.42, 0.5), (110.0, 0.35), (155.6, 0.25)):
        out += (np.sin(2 * np.pi * f * t) * a).astype(np.float32)
    swell = np.minimum(1, t / (dur * 0.7)) ** 2
    out *= swell * 0.5
    # tremolo strings hint
    trem = (saw(293.66, dur) + saw(311.13, dur, detune=0.004)) * 0.12
    trem = lowpass_fast(trem.astype(np.float32), 1600)
    out += trem * swell
    # final hit
    i0 = int((dur - 0.5) * SR)
    m = n - i0
    hit = (np.sin(2 * np.pi * 65 * np.arange(m) / SR) +
           rng.standard_normal(m).astype(np.float32) * 0.4)
    hit *= np.exp(-np.linspace(0, 9, m)) * 0.7
    out[i0:] += hit.astype(np.float32)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.9


def sting_success(dur=2.0, seed=53):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    # maqam Hijaz flourish on oud: D Eb F# G A
    freqs = [293.66, 311.13, 369.99, 392.0, 440.0, 587.33]
    for i, f in enumerate(freqs):
        seg = pluck(f, dur - i * 0.1, rng, bright=0.8, decay=3.5)
        i0 = int(i * 0.13 * SR)
        m = min(len(seg), n - i0)
        out[i0:i0 + m] += seg[:m] * 0.55
    # darbuka flourish
    out += darbuka(dur, rng, pattern=("D", "T", "D", "T", "D", "D", "T", "T"), bpm=130) * 0.4
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.9


# ------------------------------------------------------------------ music loops
def radio_shaabi(dur=16.0, seed=61):
    """shaabi-flavoured loop: darbuka + bass + simple synth hook"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = darbuka(dur, rng, pattern=("D", ".", "T", "D", ".", "T", "D", "."), bpm=104) * 0.8
    # bass riff (D minor pentatonic-ish)
    riff = [(73.42, 0, 1), (73.42, 1.5, 0.5), (87.31, 2, 1), (98.0, 3, 1),
            (73.42, 4, 1), (65.41, 5, 1), (73.42, 6, 1.5), (87.31, 7.5, 0.5)]
    beat = dur / 8
    for freq, b, ln in riff:
        i0 = int(b * beat * SR)
        m = int(ln * beat * SR)
        if i0 + m > n:
            m = n - i0
        tt = np.arange(m) / SR
        note = (np.sin(2 * np.pi * freq * tt) * 0.6 +
                np.sin(2 * np.pi * freq * 2 * tt) * 0.2)
        note *= np.minimum(1, tt * 40) * np.exp(-tt * 2.2)
        out[i0:i0 + m] += (note * 0.35).astype(np.float32)
    # hook: plucked synth (Hijaz on D)
    hooks = [(587.33, 0.5), (622.25, 1.0), (739.99, 1.5), (587.33, 2.5),
             (523.25, 4.5), (587.33, 5.0), (622.25, 5.5), (587.33, 6.5)]
    for f, b in hooks:
        i0 = int(b * beat * SR)
        seg = pluck(f, 1.4, rng, bright=0.85, decay=4.5)
        m = min(len(seg), n - i0)
        out[i0:i0 + m] += seg[:m] * 0.4
    out = loop_seamless(out.astype(np.float32), 0.4)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def radio_pop(dur=16.0, seed=67):
    """modern Egyptian pop feel: four-on-floor-ish + chords + arpeggio"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    bpm = 100
    beat = 60.0 / bpm
    steps = int(dur / (beat / 2))
    for i in range(steps):
        tt = i * beat / 2
        i0 = int(tt * SR)
        # kick on beats
        if i % 2 == 0:
            m = int(0.16 * SR)
            if i0 + m <= n:
                t = np.arange(m) / SR
                kick = np.sin(2 * np.pi * (120 * np.exp(-t * 18) + 45) * t) * np.exp(-t * 16)
                out[i0:i0 + m] += (kick * 0.55).astype(np.float32)
        # hat
        if i % 2 == 1:
            m = int(0.05 * SR)
            if i0 + m <= n:
                hat = rng.standard_normal(m).astype(np.float32) * np.exp(-np.linspace(0, 10, m))
                hat = highpass_fast(hat, 6000) * 0.16
                out[i0:i0 + m] += hat
        # snare/clap on 2 & 4
        if i % 4 == 2:
            m = int(0.14 * SR)
            if i0 + m <= n:
                clap = rng.standard_normal(m).astype(np.float32) * np.exp(-np.linspace(0, 12, m))
                clap = bandpass(clap, 1200, 7000) * 0.3
                out[i0:i0 + m] += clap
    # chord pads: Am - F - C - G feel (2s each in16s loop = 4 bars)
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63],
              [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    seg_len = dur / 4
    for ci, chord in enumerate(chords):
        i0 = int(ci * seg_len * SR)
        m = int(seg_len * SR)
        tt = np.arange(m) / SR
        pad = np.zeros(m, dtype=np.float32)
        for f in chord:
            pad += (np.sin(2 * np.pi * f * tt) * 0.5 +
                    np.sin(2 * np.pi * f * 2 * tt) * 0.15).astype(np.float32)
        env = np.minimum(1, tt * 3) * np.minimum(1, (seg_len - tt) * 3 + 0.2)
        out[i0:i0 + m] += (pad * env * 0.1).astype(np.float32)
    # arp lead
    arp_sets = [[440, 523.25, 659.25, 523.25], [349.23, 440, 523.25, 440],
                [523.25, 659.25, 783.99, 659.25], [392, 493.88, 587.33, 493.88]]
    for ci, arp in enumerate(arp_sets):
        for k in range(8):
            f = arp[k % len(arp)]
            tt = ci * seg_len + k * (seg_len / 8)
            i0 = int(tt * SR)
            m = int(0.22 * SR)
            if i0 + m > n:
                continue
            t = np.arange(m) / SR
            lead = np.sin(2 * np.pi * f * t) * np.exp(-t * 9) * 0.14
            out[i0:i0 + m] += lead.astype(np.float32)
    out = loop_seamless(out, 0.35)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def radio_maqam(dur=18.0, seed=71):
    """maqam Bayati instrumental: ney-like lead + oud + riq"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    # soft darbuka bed
    out += darbuka(dur, rng, pattern=("D", ".", "T", ".", "D", ".", "T", "T"), bpm=80) * 0.45
    # riq (frame drum) ticks
    for i in range(0, int(dur * 4)):
        i0 = int(i * 0.25 * SR)
        if i0 + 400 < n:
            tick = rng.standard_normal(300).astype(np.float32)
            tick = highpass_fast(tick, 5000) * np.exp(-np.linspace(0, 8, 300)) * 0.1
            out[i0:i0 + 300] += tick
    # ney-ish lead (breathy sine + vibrato), maqam Bayati on D: D Eb F G A Bb C
    scale = [293.66, 311.13, 349.23, 392.0, 440.0, 466.16, 523.25, 587.33]
    melody = [(0, 2.0), (1, 1.0), (2, 1.0), (3, 2.0), (2, 1.0), (1, 1.0),
              (4, 2.0), (3, 1.0), (2, 1.0), (0, 2.0), (5, 1.0), (4, 1.0), (0, 2.0)]
    total_beats = sum(m[1] for m in melody)
    beat = dur / total_beats
    cursor = 0.0
    for idx, ln in melody:
        f = scale[idx]
        i0 = int(cursor * SR)
        m = int(ln * beat * SR)
        if i0 + m > n:
            m = n - i0
        t = np.arange(m) / SR
        vib = 1 + 0.012 * np.sin(2 * np.pi * 5.5 * t)
        ney = np.sin(2 * np.pi * f * t * vib) * 0.4
        ney += np.sin(2 * np.pi * f * 2 * t * vib) * 0.12
        breath = bandpass(rng.standard_normal(m).astype(np.float32), f * 1.5, f * 4) * 0.05
        env = np.minimum(1, t * 12) * np.minimum(1, (m / SR - t) * 6 + 0.15)
        out[i0:i0 + m] += ((ney + breath) * env * 0.3).astype(np.float32)
        cursor += ln * beat
    # oud punctuation
    for b in (0.0, 4.0, 8.0, 12.0, 15.5):
        i0 = int(b / 4 * dur * SR / (dur / 4) * (dur / 4) * 0 + (b / 16) * dur * SR)
        if i0 < n:
            seg = pluck(scale[int(rng.integers(0, 4))], 1.6, rng, bright=0.6, decay=5)
            m = min(len(seg), n - i0)
            out[i0:i0 + m] += seg[:m] * 0.4
    out = loop_seamless(out.astype(np.float32), 0.5)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


def menu_theme(dur=24.0, seed=73):
    """cinematic menu theme: pad + oud motif + light percussion"""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    t = t_axis(dur)
    # warm pad (Dm9)
    for f in (146.83, 220.0, 261.63, 329.63, 369.99):
        det = 1 + 0.002 * np.sin(2 * np.pi * 0.13 * t + f)
        out += (np.sin(2 * np.pi * f * t * det) * 0.16).astype(np.float32)
    pad_env = 0.5 + 0.5 * np.sin(2 * np.pi * t / dur * 2 - np.pi / 2)
    out *= (0.4 + 0.6 * pad_env).astype(np.float32)
    # oud motif (Hijaz on D): D Eb F# G
    motif = [(587.33, 0.0), (622.25, 0.75), (739.99, 1.5), (659.25, 2.25),
             (587.33, 3.0), (523.25, 4.5), (587.33, 5.25), (622.25, 6.0),
             (587.33, 7.0)]
    for rep in range(3):
        off = rep * 8.0
        if off >= dur:
            break
        for f, b in motif:
            i0 = int((off + b) * SR)
            if i0 >= n:
                break
            seg = pluck(f, 2.2, rng, bright=0.7, decay=3.2)
            m = min(len(seg), n - i0)
            out[i0:i0 + m] += seg[:m] * 0.45
    # frame drum accents every 2s
    for b in range(0, int(dur), 2):
        i0 = int(b * SR)
        m = int(0.3 * SR)
        if i0 + m > n:
            break
        tt = np.arange(m) / SR
        hit = (np.sin(2 * np.pi * 95 * tt) * np.exp(-tt * 20) * 0.4 +
               rng.standard_normal(m).astype(np.float32) * np.exp(-tt * 40) * 0.2)
        out[i0:i0 + m] += hit.astype(np.float32)
    out = loop_seamless(out, 1.0)
    out /= (np.max(np.abs(out)) + 1e-9)
    return out * 0.85


# ------------------------------------------------------------------ main
def main():
    amb = ensure("Ambience")
    veh = ensure("Vehicles")
    plr = ensure("Player")
    ui = ensure("UI")
    msn = ensure("Missions")
    rad = ensure("Radio")

    write_wav(os.path.join(amb, "street_day.wav"), amb_street_day())
    write_wav(os.path.join(amb, "market.wav"), amb_market())
    write_wav(os.path.join(amb, "night.wav"), amb_night())
    write_wav(os.path.join(amb, "nile.wav"), amb_nile())
    write_wav(os.path.join(amb, "cafe.wav"), amb_cafe())

    write_wav(os.path.join(veh, "engine_low.wav"), engine_loop(6.0, 44, seed=3, growl=1.1))
    write_wav(os.path.join(veh, "engine_mid.wav"), engine_loop(6.0, 64, seed=4, growl=0.9))
    write_wav(os.path.join(veh, "engine_high.wav"), engine_loop(6.0, 92, seed=6, growl=0.7))
    write_wav(os.path.join(veh, "engine_start.wav"), one_shot_engine_start())
    write_wav(os.path.join(veh, "horn.wav"), horn())
    write_wav(os.path.join(veh, "skid.wav"), tire_skid())
    write_wav(os.path.join(veh, "crash_soft.wav"), crash_soft())
    write_wav(os.path.join(veh, "door_open.wav"), door(closing=False))
    write_wav(os.path.join(veh, "door_close.wav"), door(closing=True))

    for i in range(4):
        write_wav(os.path.join(plr, f"step_{i + 1}.wav"), footstep(seed=23 + i * 7,
                  surface="gravel" if i % 2 else "concrete"))
    write_wav(os.path.join(plr, "land.wav"), footstep(dur=0.4, seed=99))

    write_wav(os.path.join(ui, "click.wav"), ui_click())
    write_wav(os.path.join(ui, "back.wav"), ui_back())
    write_wav(os.path.join(ui, "success.wav"), ui_success())
    write_wav(os.path.join(ui, "fail.wav"), ui_fail())
    write_wav(os.path.join(ui, "money.wav"), ui_money())
    write_wav(os.path.join(ui, "notification.wav"), notification())
    write_wav(os.path.join(ui, "whoosh.wav"), whoosh())

    write_wav(os.path.join(msn, "sting_success.wav"), sting_success())
    write_wav(os.path.join(msn, "sting_dramatic.wav"), sting_dramatic())
    write_wav(os.path.join(msn, "sting_fail.wav"), ui_fail(dur=1.2, seed=101))

    write_wav(os.path.join(rad, "radio_shaabi.wav"), radio_shaabi())
    write_wav(os.path.join(rad, "radio_pop.wav"), radio_pop())
    write_wav(os.path.join(rad, "radio_maqam.wav"), radio_maqam())
    write_wav(os.path.join(rad, "menu_theme.wav"), menu_theme())

    print("AUDIO DONE ->", OUT)


if __name__ == "__main__":
    main()
