"""Original Nordic-flavoured score, composed from the edit plan (no third-party music).
usage: music.py plan.json out.wav
Bars follow the plan's beat grid. Every new place gets a downbeat accent (low drum + cymbal swell leading into it).
"""
import json, random, subprocess, sys
import mido, numpy as np
from scipy.io import wavfile
P = json.load(open(sys.argv[1])); out = sys.argv[2]
rnd = random.Random(P['seed']); TPB = 480; bars = P['beats'] // 4; bs = 60 / P['bpm']; key = P['key']
starts = [g['beat'] // 4 for g in P['groups']]
# ---- form: 4-bar phrases, energy curve 0..3
def energy(b):
    x = b / bars
    if b < 2: return 0
    if b >= bars - 3: return 0
    e = 1 if x < .18 else 2 if x < .42 else 1 if x < .52 else 2 if x < .68 else 3 if x < .9 else 1
    return e
CH = {'Dm': (2, [0, 3, 7]), 'Bb': (10, [0, 4, 7]), 'F': (5, [0, 4, 7]), 'C': (0, [0, 4, 7]), 'Gm': (7, [0, 3, 7]), 'Am': (9, [0, 3, 7]),
      'D5': (2, [0, 7, 12]), 'G': (7, [0, 4, 7])}
A = [['Dm', 'Bb', 'F', 'C'], ['Dm', 'C', 'Gm', 'Dm'], ['Dm', 'G', 'Bb', 'C'], ['Dm', 'F', 'C', 'Gm']]
B = [['Bb', 'F', 'C', 'Dm'], ['Gm', 'Bb', 'F', 'C'], ['Bb', 'C', 'Dm', 'F']]
pa, pb = rnd.choice(A), rnd.choice(B)
prog = []
for b in range(bars):
    ph = b // 4; prog.append((pb if ph % 4 in (2, 3) else pa)[b % 4])
prog[0] = 'D5'; prog[1] = 'D5' if P['seed'] % 2 else prog[1]
prog[-1] = 'D5'; prog[-2] = 'D5'; prog[-3] = 'C' if P['seed'] % 2 else 'Bb'
T = {}
def tr(name, pgm, ch, vol, pan, rev):
    t = mido.MidiTrack(); t.append(mido.Message('program_change', program=pgm, channel=ch))
    for cc, v in ((7, vol), (10, pan), (91, rev), (93, 20)): t.append(mido.Message('control_change', control=cc, value=v, channel=ch))
    T[name] = (t, ch, [])
LEAD = {'cello': 42, 'horn': 60, 'flute': 73, 'harp': 40}[P['lead']]
tr('harp', 46, 0, 100, 46, 90); tr('lead', LEAD, 1, 104, 70, 95); tr('pad', 48, 2, 78, 64, 110); tr('drone', 43, 3, 92, 60, 60)
tr('ost', 45, 4, 84, 84, 80); tr('bell', 9, 5, 62, 40, 110); tr('choir', 52, 6, 66, 64, 115); tr('timp', 47, 7, 108, 64, 80); tr('taiko', 116, 8, 110, 58, 70)
def add(n, beat, dur, note, vel):
    ev = T[n][2]; ev.append((round(beat * TPB), 1, note, int(max(1, min(127, vel))))); ev.append((round((beat + dur) * TPB), 0, note, 0))
def near(pc, c): return min((n for n in range(c - 12, c + 13) if n % 12 == pc % 12), key=lambda n: abs(n - c))
SC = [2, 4, 5, 7, 9, 10, 0]
rh = rnd.sample([[(0, 3), (3, 1)], [(0, 1.5), (1.5, .5), (2, 2)], [(0, 2), (2, 1), (3, 1)], [(0, 1), (1, 1), (2, 2)], [(0, 1), (1, .5), (1.5, .5), (2, 2)]], 3)
rhy = [rh[0], rh[1], rh[0], [(0, 4)]]
mot = [rnd.choice([-1, 1, 2, -2, 1, -1]) for _ in range(24)]
last = 69 if P['lead'] != 'cello' else 62; cen = last
for b in range(bars):
    t0 = b * 4; e = energy(b); root, tri = CH[prog[b]]; r = root + key; end = b >= bars - 2; hit = b in starts and b > 0
    acc = 14 if hit else 0
    # low drone: open fifth
    add('drone', t0, 4 if not end else 8, near(r, 38), 62 + e * 8 + acc); add('drone', t0, 4, near(r + 7, 45), 46 + e * 6)
    # harp arpeggio in eighths (accent on beats 1 and 3)
    base = near(r, 50); pat = [0, tri[2], 12, 12 + tri[1], 12 + tri[2], 12 + tri[1], 12, tri[2]]
    if b == bars - 1:
        for k, n in enumerate([0, tri[1] or 7, 12, 19, 24]): add('harp', t0 + k * .06, 4, base + n, 84 - 4 * k)
    else:
        step = 1 if e == 0 else .5
        for k in range(int(4 / step)):
            add('harp', t0 + k * step, step * 2.2, base + pat[k % 8], (80 if k * step % 2 == 0 else 60) + acc * (k == 0) + rnd.randint(-4, 4) - (10 if e == 0 else 0))
    # pad
    if e >= 1 or b >= 1:
        for iv in tri: add('pad', t0, 4.05, near(r + iv, 60), 40 + e * 13)
        if e >= 3:
            for iv in tri: add('choir', t0, 4.05, near(r + iv, 69), 66)
    # pizzicato pulse
    if e >= 2 and not end:
        for k in range(8 if e == 2 else 16):
            s = .5 if e == 2 else .25
            add('ost', t0 + k * s, s, near(r + (0 if k % 4 else 12), 62) + (7 if k % 4 == 2 else 0), (88 if k * s % 1 == 0 else 60) + rnd.randint(-5, 5))
    # drums, always on the grid
    if hit or (b == bars - 2): add('timp', t0, 3, near(r, 38), 112); add('taiko', t0, 2, 43, 118)
    if e >= 2 and not end:
        for bt, v in ([(0, 96), (2, 78)] if e == 2 else [(0, 108), (1, 62), (1.5, 74), (2, 98), (3, 66), (3.5, 82)]): add('taiko', t0 + bt, 1, 45 if bt % 2 == 0 else 52, v)
    # bell sparkle on phrase tops
    if b % 2 == 0 and not end:
        for k, iv in enumerate((tri[2], 12, tri[1] + 12)): add('bell', t0 + [0, 1, 2][k], 2, near(r, 74) + iv, 62 - 6 * k)
    # melody
    if (e >= 1 and b >= 4 and (b // 4) % 5 != 4) or b == bars - 3:
        ct = [n for n in range(cen - 6, cen + 13) if (n - r) % 12 in [i % 12 for i in tri]]; sc = [n for n in range(cen - 7, cen + 15) if (n - key) % 12 in SC]
        for j, (o, d) in enumerate(rhy[b % 4] if b != bars - 3 else [(0, 4)]):
            m = mot[(b % 8) * 3 + j]
            if o in (0, 2): n = min(ct, key=lambda x: abs(x - (last + m)) + (abs(x - cen - 3) * .15))
            else: q = min(range(len(sc)), key=lambda i: abs(sc[i] - last)); n = sc[max(0, min(len(sc) - 1, q + (1 if m > 0 else -1)))]
            add('lead', t0 + o, d * .97, n, 78 + e * 9 + (8 if o == 0 else 0)); last = n
            if e >= 3: add('pad', t0 + o, d, n + (12 if cen < 66 else 0), 60)
mid = mido.MidiFile(ticks_per_beat=TPB); m0 = mido.MidiTrack(); m0.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(P['bpm']))); mid.tracks.append(m0)
for t, ch, ev in T.values():
    now = 0
    for at, on, n, v in sorted(ev): t.append(mido.Message('note_on' if on else 'note_off', note=n, velocity=v, channel=ch, time=at - now)); now = at
    mid.tracks.append(t)
mf = out[:-4] + '.mid'; mid.save(mf)
subprocess.run(['fluidsynth', '-ni', '-g', '0.55', '-r', '48000', '-F', out + '.raw.wav', '/usr/share/sounds/sf2/FluidR3_GM.sf2', mf], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
sr, x = wavfile.read(out + '.raw.wav'); N = int((P['beats'] * bs + .5) * sr); x = x.astype(np.float32) / 32768
x = np.vstack([x, np.zeros((max(0, N - len(x)), 2), np.float32)])[:N]
g = np.random.default_rng(P['seed'])
def put(sig, t):
    i = int(t * sr); a = max(0, -i); i = max(0, i); n = min(len(sig) - a, N - i)
    if n > 0: x[i:i + n] += sig[a:a + n]
# deep boom on each new place, with a noise swell that peaks exactly on that downbeat
tt = np.arange(int(1.8 * sr)) / sr; boom = np.sin(2 * np.pi * (44 * tt + 5 * (1 - np.exp(-tt * 18)))) * np.exp(-tt * 3.2) * .42
L = int(1.5 * bs * sr); up = (np.arange(L) / L) ** 3; dn = np.exp(-np.arange(int(1.6 * sr)) / sr * 3.6); env = np.concatenate([up, dn])
for s in starts[1:]:
    t = s * 4 * bs; put(np.stack([boom, boom], 1).astype(np.float32), t)
    w = np.stack([np.diff(g.normal(size=len(env) + 1)) for _ in range(2)], 1) * env[:, None] * .035; put(w.astype(np.float32), t - 1.5 * bs)
# soft wind bed under the opening and the ending
w = g.normal(size=(N, 2)); from scipy.signal import butter, sosfilt
w = sosfilt(butter(2, [180, 700], 'band', fs=sr, output='sos'), w, axis=0); tm = np.arange(N) / sr; D = N / sr
x += (w * ((np.clip(1 - tm / 9, 0, 1) + np.clip((tm - D + 9) / 9, 0, 1)) * (.6 + .4 * np.sin(tm * .9)) * .05)[:, None]).astype(np.float32)
x *= np.clip((D - tm) / 2.5, 0, 1)[:, None]
x = np.tanh(x / np.abs(x).max() * 1.15) * .85
wavfile.write(out, sr, (x * 32767).astype(np.int16)); print(P['name'], round(D, 1), 's', 'starts', starts)
