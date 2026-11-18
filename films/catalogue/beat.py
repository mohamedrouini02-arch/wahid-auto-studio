"""Upbeat 120 BPM house/afro-pop bed for the car videos, so cuts can land on the beat (0.5 s).
python beat.py out.wav seconds [break_at]   break_at = time of the price card: one bar drops to a filtered pad, then a hit."""
import sys, wave, numpy as np
out, dur = sys.argv[1], float(sys.argv[2]); brk = float(sys.argv[3]) if len(sys.argv) > 3 else None
SR = 44100; n = int(SR * dur) + SR; BEAT = 0.5; BAR = 4 * BEAT
rng = np.random.default_rng(7); L = np.zeros(n); R = np.zeros(n)
f = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(sig, t0, g=1.0, pan=0.5):
    i = int(t0 * SR)
    if i >= n or i + len(sig) <= 0: return
    s = sig[max(0, -i):min(len(sig), n - i)]; i = max(0, i)
    L[i:i + len(s)] += s * g * (1 - pan) * 2 ** .5; R[i:i + len(s)] += s * g * pan * 2 ** .5
def env(d, a=0.003, k=8.0):
    t = np.arange(int(d * SR)) / SR; return np.clip(t / a, 0, 1) * np.exp(-t * k), t
def kick():
    e, t = env(0.42, 0.001, 9); ph = 2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 32)) / SR
    return np.tanh(2.2 * np.sin(ph) * e)
def clap():
    e, t = env(0.22, 0.001, 20); nz = rng.standard_normal(len(t))
    nz = np.convolve(nz, np.ones(3) / 3, 'same') - np.convolve(nz, np.ones(25) / 25, 'same')
    bursts = sum(np.exp(-np.clip(t - d, 0, None) * 140) * (t >= d) for d in (0, 0.011, 0.022))
    return nz * (e + 0.6 * bursts) * 0.3
def hat(open_=False):
    e, t = env(0.25 if open_ else 0.05, 0.001, 14 if open_ else 70); nz = rng.standard_normal(len(t))
    nz = nz - np.convolve(nz, np.ones(4) / 4, 'same'); return nz * e * (0.07 if open_ else 0.045)
def bass(m, d):
    e, t = env(d, 0.005, 3.5); ph = 2 * np.pi * f(m) * t
    return np.tanh(1.6 * (np.sin(ph) + 0.35 * np.sin(2 * ph))) * e * 0.5
def pluck(m, d=0.35):
    e, t = env(d, 0.002, 9); ph = 2 * np.pi * f(m) * t
    return (np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) * np.exp(-t * 14) + 0.2 * np.sin(3 * ph)) * e * 0.45
def stab(ms, d=0.28):
    e, t = env(d, 0.004, 7); return sum(np.sin(2 * np.pi * f(m) * t) + 0.3 * np.sign(np.sin(2 * np.pi * f(m) * 1.003 * t)) for m in ms) * e * 0.13
def pad(ms, d):
    t = np.arange(int(d * SR)) / SR; e = np.clip(t / 0.3, 0, 1) * np.clip((d - t) / 0.3, 0, 1)
    return sum(np.sin(2 * np.pi * f(m) * t) + np.sin(2 * np.pi * f(m) * 1.004 * t) for m in ms) * e * 0.05
CH = [(45, [57, 60, 64]), (41, [57, 60, 65]), (48, [55, 60, 64]), (43, [55, 59, 62])]   # Am  F  C  G
ARP = [0, 2, 1, 2, 0, 2, 1, 2]
K = kick()
for b in range(int(dur / BAR) + 2):
    t0 = b * BAR; root, ch = CH[b % 4]
    inbreak = brk is not None and brk - BAR <= t0 + 1e-6 < brk
    if inbreak:
        add(pad([m + 12 for m in ch] + ch, BAR), t0, 1.4); add(bass(root, BAR * 0.95) * 0.5, t0)
        # riser of claps on the last beat into the price
        for k in range(8): add(clap() * (0.3 + k * 0.1), t0 + 3 * BEAT + k * BEAT / 8)
        continue
    for k in range(4):
        tb = t0 + k * BEAT
        add(K, tb, 0.9)
        if k % 2: add(clap(), tb, 1.0, 0.48)
        add(hat(True), tb + BEAT / 2, 1.0, 0.62)
        for s in range(4):
            if s != 2: add(hat(), tb + s * BEAT / 4, 0.8 if s else 1.0, 0.38)
        add(bass(root, BEAT * 0.42), tb + BEAT / 2)                    # off-beat house bass
        if k == 3: add(bass(root + 12, BEAT * 0.2), tb + BEAT * 0.75, 0.6)
    for s in range(8):
        add(pluck(ch[ARP[s]] + 12), t0 + s * BEAT / 2, 1.0, 0.3 + 0.4 * (s % 2))
    for tb in (t0 + BEAT * 0.75, t0 + BEAT * 2.25):
        add(stab(ch), tb, 1.0, 0.55)
if brk is not None:
    e, t = env(1.2, 0.001, 3); boom = np.sin(2 * np.pi * np.cumsum(40 + 60 * np.exp(-t * 20)) / SR) * e
    add(boom * 0.9 + kick() * 0.4 if False else boom * 0.9, brk)
x = np.stack([L, R], 1)[:int(SR * dur)]
x = np.tanh(x / (np.abs(x).max() + 1e-9) * 1.6) * 0.62
t = np.arange(len(x)) / SR; x *= (np.clip(t / 0.05, 0, 1) * np.clip((dur - t) / 1.8, 0, 1))[:, None]
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
