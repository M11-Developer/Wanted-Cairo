#!/usr/bin/env python3
"""WANTED: CAIRO — voice post-processing: distinct character timbre + polish.
Reads tools/tts/raw/*.wav (eSpeak-NG Arabic), writes Assets/Game/Resources/Audio/Voices/*.wav
Profiles give each character a different EQ/compression/reverb so NPCs never sound alike.
"""
import glob
import os
import re
import wave

import numpy as np

SR = 22050
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Game", "Resources", "Audio", "Voices")
RAW = os.path.join(os.path.dirname(__file__), "raw")

# ------------------------------------------------------------------ filters (RBJ)
def _biquad(b, a, x):
    y = np.empty_like(x)
    x1 = x2 = y1 = y2 = 0.0
    b0, b1, b2 = b
    a1, a2 = a
    for i in range(len(x)):
        xi = x[i]
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        y[i] = yi
        x2, x1 = x1, xi
        y2, y1 = y1, yi
    return y


def _rbj(kind, f0, gain_db, q=0.707, sr=SR):
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / sr
    cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / (2 * q)
    if kind == "peak":
        b0, b1, b2 = 1 + alpha * A, -2 * cw, 1 - alpha * A
        a0, a1, a2 = 1 + alpha / A, -2 * cw, 1 - alpha / A
    elif kind == "lowshelf":
        s = 2 * np.sqrt(A) * alpha
        b0 = A * ((A + 1) - (A - 1) * cw + s)
        b1 = 2 * A * ((A - 1) - (A + 1) * cw)
        b2 = A * ((A + 1) - (A - 1) * cw - s)
        a0 = (A + 1) + (A - 1) * cw + s
        a1 = -2 * ((A - 1) + (A + 1) * cw)
        a2 = (A + 1) + (A - 1) * cw - s
    elif kind == "highshelf":
        s = 2 * np.sqrt(A) * alpha
        b0 = A * ((A + 1) + (A - 1) * cw + s)
        b1 = -2 * A * ((A - 1) + (A + 1) * cw)
        b2 = A * ((A + 1) + (A - 1) * cw - s)
        a0 = (A + 1) - (A - 1) * cw + s
        a1 = 2 * ((A - 1) - (A + 1) * cw)
        a2 = (A + 1) - (A - 1) * cw - s
    elif kind == "highpass":
        b0, b1, b2 = (1 + cw) / 2, -(1 + cw), (1 + cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    elif kind == "lowpass":
        b0, b1, b2 = (1 - cw) / 2, 1 - cw, (1 - cw) / 2
        a0, a1, a2 = 1 + alpha, -2 * cw, 1 - alpha
    else:
        raise ValueError(kind)
    return (b0 / a0, b1 / a0, b2 / a0), (a1 / a0, a2 / a0)


def eq(x, chain):
    """chain: list of (kind, f0, gain, q)"""
    for kind, f0, gain, q in chain:
        b, a = _rbj(kind, f0, gain, q)
        x = _biquad(b, a, x)
    return x


def trim(x, thresh_ratio=0.012, pad=0.04):
    thr = max(np.abs(x).max() * thresh_ratio, 1e-4)
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    pad_n = int(pad * SR)
    a = max(0, idx[0] - pad_n)
    b = min(len(x), idx[-1] + pad_n)
    return x[a:b]


def compress(x, thresh=0.25, ratio=3.5, attack=0.004, release=0.12):
    env = np.zeros_like(x)
    a_c = np.exp(-1 / (attack * SR))
    r_c = np.exp(-1 / (release * SR))
    e = 0.0
    ax = np.abs(x)
    for i in range(len(x)):
        c = a_c if ax[i] > e else r_c
        e = c * e + (1 - c) * ax[i]
        env[i] = e
    over = env > thresh
    gain = np.ones_like(x)
    gain[over] = (thresh + (env[over] - thresh) / ratio) / env[over]
    return x * gain


def reverb(x, seconds=0.34, mix=0.13, seed=5):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-np.linspace(0, 6.5, n))
    ir[0] += 1.0
    ir /= np.abs(ir).sum() / 6.0
    wet = np.convolve(x, ir, mode="full")[: len(x)]
    return (1 - mix) * x + mix * wet


def normalize(x, peak_db=-1.5):
    p = np.abs(x).max() + 1e-9
    return x * (10 ** (peak_db / 20) / p)


# ------------------------------------------------------------------ profiles
# id pattern -> processing chain
PROFILES = [
    (r"^(greet_m1|uh_m1|adel|elder|job_taxi_boss|m3_adel|m3_adel2|m6_adel)$",
     [("lowshelf", 170, 4.0, 0.8), ("peak", 950, -1.5, 1.0), ("highshelf", 3400, -3.0, 0.7)],   # old man
     dict(rev=0.16, seed=11)),
    (r"^(greet_m3|thug|m8_thug|uh_m3|uh3)$",
     [("lowshelf", 200, 3.0, 0.8), ("peak", 1400, 2.5, 1.2), ("highshelf", 5200, -5.0, 0.7)],   # rough
     dict(rev=0.10, drive=1.7, seed=12)),
    (r"^(greet_f1|nadia|contact_nadia|contact_nadia2|phone_msg|dj_pop|vend4|uh_f1|uh4)$",
     [("highpass", 170, 0, 0.7), ("highshelf", 3800, 4.5, 0.7), ("lowshelf", 320, 1.5, 0.8)],   # women
     dict(rev=0.15, seed=13)),
    (r"^(greet_f2|uh_f2)$",
     [("highpass", 220, 0, 0.7), ("highshelf", 4200, 5.5, 0.7)],                               # girl
     dict(rev=0.15, seed=14)),
    (r"^(greet_m2|zain|m1_zain|m3_zain|m6_no|m6_yes|m8_zain|uh_m2|uh1)$",
     [("lowshelf", 190, 2.5, 0.8), ("peak", 2600, 2.0, 1.0)],                                  # hero
     dict(rev=0.11, seed=15)),
    (r"^(mina|m5_mina|m7_mina|m9_mina|job_deliver|m2_driver|driver|job_taxi_done|job_deliver_done)$",
     [("lowshelf", 210, 1.5, 0.8), ("peak", 3000, 2.5, 1.0)],                                  # young friends
     dict(rev=0.12, seed=16)),
    (r"^(vendor|dj_shaabi|m4_vendor|vend1|vend2|vend3)$",
     [("lowshelf", 230, 2.0, 0.8), ("peak", 1800, 3.0, 1.1), ("highshelf", 6000, -2.0, 0.7)],   # vendors
     dict(rev=0.18, seed=17)),
    (r"^(narr|end_|dj_maqam|m10_elder)$",
     [("lowshelf", 160, 3.5, 0.8), ("peak", 1100, -1.0, 1.0), ("highshelf", 4000, -2.0, 0.7)],  # narrator
     dict(rev=0.22, seed=18)),
]
DEFAULT = ([("lowshelf", 200, 2.0, 0.8), ("peak", 2800, 1.5, 1.0)], dict(rev=0.12, seed=19))


def profile_for(name):
    for pat, chain, opts in PROFILES:
        if re.match(pat, name):
            return chain, opts
    return DEFAULT


def process(path_in, path_out):
    name = os.path.splitext(os.path.basename(path_in))[0]
    with wave.open(path_in, "rb") as w:
        assert w.getframerate() == SR and w.getnchannels() == 1, path_in
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    x = trim(x)
    chain, opts = profile_for(name)
    x = eq(x, chain)
    if opts.get("drive"):
        x = np.tanh(x * opts["drive"]) / np.tanh(opts["drive"])
    x = compress(x)
    x = reverb(x, mix=opts.get("rev", 0.12), seed=opts.get("seed", 7))
    x = normalize(x)
    # tiny fades
    f = int(0.004 * SR)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    with wave.open(path_out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    # gender/timbre sanity: spectral centroid
    spec = np.abs(np.fft.rfft(x))
    freqs = np.fft.rfftfreq(len(x), 1 / SR)
    cent = float((spec * freqs).sum() / (spec.sum() + 1e-9))
    return name, len(x) / SR, cent


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(RAW, "*.wav")))
    rows = []
    for f in files:
        rows.append(process(f, os.path.join(OUT, os.path.basename(f))))
    print(f"processed {len(rows)} voices -> {OUT}")
    # report: verify male vs female centroid separation
    female = [r for r in rows if re.match(r"^(greet_f|uh_f|nadia|contact_nadia|phone_msg|dj_pop|vend4)", r[0])]
    male = [r for r in rows if r not in female]
    if female and male:
        mf = np.mean([r[2] for r in female])
        mm = np.mean([r[2] for r in male])
        print(f"centroid male~{mf:.0f} Hz vs female~{mf and ''}{mf:.0f}" if False else
              f"spectral centroid: male {mm:.0f} Hz | female {mf:.0f} Hz | separation {mf - mm:+.0f} Hz")
        if mf <= mm + 80:
            print("WARN: female voices not brighter than male — check profiles")
    total = sum(r[1] for r in rows)
    print(f"total speech: {total:.1f} s")


if __name__ == "__main__":
    main()
