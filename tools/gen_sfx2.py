#!/usr/bin/env python3
"""WANTED: CAIRO — extra SFX: combat, phone ring, pickups, camera, ambience extras."""
import os
import wave

import numpy as np

SR = 22050
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Audio")


def w(path, x):
    p = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    x = np.clip(x, -1, 1)
    with wave.open(p, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype(np.int16).tobytes())
    print("WAV", path, f"{os.path.getsize(p)//1024} KB")


def t(dur):
    return np.arange(int(dur * SR)) / SR


def norm(x, peak=0.95):
    return x / (np.abs(x).max() + 1e-9) * peak


def punch_whoosh(dur=0.35, seed=2):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    tt = t(dur)
    # band sweep
    X = np.fft.rfft(noise)
    fr = np.fft.rfftfreq(n, 1 / SR)
    band = ((fr > 400) & (fr < 2600)).astype(float)
    X *= band
    sw = np.fft.irfft(X, n).astype(np.float32)
    env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 2
    return norm(sw * env * 0.9)


def punch_hit(dur=0.4, seed=3):
    rng = np.random.default_rng(seed)
    tt = t(dur)
    thud = np.sin(2 * np.pi * (110 * np.exp(-tt * 14) + 55) * tt) * np.exp(-tt * 18)
    slap = rng.standard_normal(len(tt)).astype(np.float32) * np.exp(-tt * 45)
    X = np.fft.rfft(slap); fr = np.fft.rfftfreq(len(tt), 1 / SR)
    X *= ((fr > 700) & (fr < 5000))
    slap = np.fft.irfft(X, len(tt)).astype(np.float32)
    return norm((thud * 0.8 + slap * 0.55).astype(np.float32))


def pickup(dur=0.35, seed=5):
    tt = t(dur)
    f = 660 * np.exp(tt * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 7)
    x += np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.4 * np.exp(-tt * 9)
    return norm(x.astype(np.float32) * 0.8)


def checkpoint(dur=0.45, seed=6):
    tt = t(dur)
    x = np.sin(2 * np.pi * 880 * tt) * (tt < 0.08) + np.sin(2 * np.pi * 1320 * tt) * (tt > 0.1) * (tt < 0.25)
    return norm((x * np.minimum(1, tt * 40) * 0.7).astype(np.float32))


def shutter(dur=0.22, seed=7):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    click = rng.standard_normal(n).astype(np.float32) * np.exp(-t(dur) * 60)
    X = np.fft.rfft(click); fr = np.fft.rfftfreq(n, 1 / SR)
    X *= ((fr > 1500) & (fr < 9000))
    click = np.fft.irfft(X, n).astype(np.float32)
    # second click (mirror)
    out = np.zeros(n + int(0.06 * SR), dtype=np.float32)
    out[:n] += click
    out[int(0.06 * SR):int(0.06 * SR) + n] += click * 0.7
    return norm(out)


def ringtone(dur=2.4, seed=8):
    """Egyptian-style dual-tone ring"""
    tt = t(dur)
    seq = [(1556, 0.0, 0.4), (1760, 0.4, 0.4), (1556, 0.9, 0.4), (1760, 1.3, 0.4),
           (1556, 1.8, 0.3), (1760, 2.1, 0.3)]
    out = np.zeros(len(tt), dtype=np.float32)
    for f, s, ln in seq:
        i0, i1 = int(s * SR), int((s + ln) * SR)
        seg = np.sin(2 * np.pi * f * tt[: i1 - i0]) * 0.5
        seg += np.sin(2 * np.pi * f * 1.5 * tt[: i1 - i0]) * 0.25
        env = np.minimum(1, tt[: i1 - i0] * 30)
        out[i0:i1] += (seg * env).astype(np.float32)
    return norm(out * 0.85)


def msg_tone(dur=0.6, seed=9):
    tt = t(dur)
    x = np.sin(2 * np.pi * 988 * tt) * np.exp(-tt * 9) + \
        np.sin(2 * np.pi * 1319 * (tt - 0.12).clip(0)) * np.exp(-(tt - 0.12).clip(0) * 9) * (tt > 0.12)
    return norm(x.astype(np.float32) * 0.8)


def cash_register(dur=0.7, seed=10):
    rng = np.random.default_rng(seed)
    tt = t(dur)
    ding = np.sin(2 * np.pi * 2093 * tt) * np.exp(-tt * 6) * 0.6
    drawer = rng.standard_normal(len(tt)).astype(np.float32) * np.exp(-tt * 12) * 0.4
    X = np.fft.rfft(drawer); fr = np.fft.rfftfreq(len(tt), 1 / SR)
    X *= ((fr > 500) & (fr < 4000))
    drawer = np.fft.irfft(X, len(tt)).astype(np.float32)
    clack = rng.standard_normal(int(0.05 * SR)).astype(np.float32)
    clack *= np.exp(-np.linspace(0, 10, len(clack))) * 0.7
    out = (ding + drawer).astype(np.float32)
    out[: len(clack)] += clack
    return norm(out)


def thug_laugh(dur=1.0, seed=11):
    """gruff rhythmic ha-ha (non-speech vocalization)"""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(dur * SR), dtype=np.float32)
    for i, s in enumerate((0.0, 0.22, 0.46)):
        i0 = int(s * SR)
        n = int(0.16 * SR)
        tt = t(0.16)
        f0 = 95 - i * 8
        vib = 1 + 0.08 * np.sin(2 * np.pi * 6 * tt)
        x = np.sin(2 * np.pi * f0 * tt * vib) * 0.7
        x += np.sin(2 * np.pi * f0 * 2 * tt * vib) * 0.3
        noise = rng.standard_normal(n).astype(np.float32) * 0.25
        seg = ((x + noise) * np.exp(-tt * 9)).astype(np.float32)
        out[i0:i0 + n] += seg
    return norm(out * 0.8)


def market_shout(dur=1.4, seed=12):
    """vendor melodic call (non-lexical, matches vend cries)"""
    rng = np.random.default_rng(seed)
    tt = t(dur)
    # melody: D F G A G F D (maqam-ish)
    notes = [293.7, 349.2, 392.0, 440.0, 392.0, 349.2, 293.7]
    out = np.zeros(len(tt), dtype=np.float32)
    seg = dur / len(notes)
    for i, f in enumerate(notes):
        i0 = int(i * seg * SR)
        n = int(seg * SR)
        t2 = np.arange(n) / SR
        vib = 1 + 0.03 * np.sin(2 * np.pi * 5 * t2)
        x = np.sin(2 * np.pi * f * t2 * vib) * 0.5
        x += np.sin(2 * np.pi * f * 2 * t2 * vib) * 0.2
        form = np.sin(2 * np.pi * 750 * t2) * 0.15 + np.sin(2 * np.pi * 1250 * t2) * 0.1
        env = np.minimum(1, t2 * 25) * np.minimum(1, (seg - t2) * 25)
        chunk = ((x + form) * env).astype(np.float32)
        m = min(len(chunk), len(out) - i0)
        out[i0:i0 + m] += chunk[:m]
    breath = rng.standard_normal(len(tt)).astype(np.float32) * 0.03
    return norm((out + breath) * 0.85)


def mission_start(dur=1.6, seed=13):
    """short mission gong + oud pluck"""
    rng = np.random.default_rng(seed)
    tt = t(dur)
    gong = (np.sin(2 * np.pi * 196 * tt) + 0.6 * np.sin(2 * np.pi * 294 * tt) +
            0.4 * np.sin(2 * np.pi * 392.5 * tt))
    gong *= np.exp(-tt * 2.2)
    # plucked note
    n = int(0.9 * SR)
    period = max(2, int(SR / 587.3))
    buf = rng.standard_normal(period).astype(np.float32)
    pluck = np.zeros(n, dtype=np.float32)
    idx = 0
    for i in range(n):
        cur = buf[idx]; nxt = buf[(idx + 1) % period]
        buf[idx] = 0.995 * 0.5 * (cur + nxt)
        pluck[i] = cur
        idx = (idx + 1) % period
    pluck *= np.exp(-np.linspace(0, 5, n)).astype(np.float32)
    out = (gong * 0.5).astype(np.float32)
    out[int(0.15 * SR):int(0.15 * SR) + n] += norm(pluck) * 0.5
    return norm(out)


def swim_splash(dur=0.8, seed=14):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.standard_normal(n).astype(np.float32)
    X = np.fft.rfft(noise); fr = np.fft.rfftfreq(n, 1 / SR)
    X *= ((fr > 300) & (fr < 6000)) * np.exp(-fr / 4000)
    x = np.fft.irfft(X, n).astype(np.float32) * np.exp(-t(dur) * 5)
    return norm(x)


def main():
    w("Player/punch_whoosh.wav", punch_whoosh())
    w("Player/punch_hit.wav", punch_hit())
    w("Player/pickup.wav", pickup())
    w("Player/checkpoint.wav", checkpoint())
    w("Player/splash.wav", swim_splash())
    w("UI/shutter.wav", shutter())
    w("UI/ring.wav", ringtone())
    w("UI/msg_tone.wav", msg_tone())
    w("UI/cash.wav", cash_register())
    w("UI/mission_start.wav", mission_start())
    w("Voices/thug_laugh.wav", thug_laugh())
    w("Ambience/vendor_call.wav", market_shout())
    print("SFX2 DONE")


if __name__ == "__main__":
    main()
