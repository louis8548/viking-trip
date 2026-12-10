"""Original Sicilian-flavoured 6/8 waltz, composed procedurally (no third-party music).
Usage: python3 music.py out.mid seconds seed key_shift
"""
import sys, random, mido

out, secs, seed, shift = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
rnd = random.Random(seed)
TPB = 480                      # ticks per quarter
E = TPB // 2                   # eighth
BAR = 6 * E                    # 6/8 bar
BPM_Q = 132                    # quarter = 132 -> dotted quarter = 88 -> bar ~1.36s
bar_s = 6 * 0.5 * 60 / BPM_Q
nbars = int(secs / bar_s)

NOTE = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def chord(name):
    root = NOTE[name[0]]; rest = name[1:]
    if rest.startswith('m') : tri = [0,3,7]
    else: tri = [0,4,7]
    if '7' in rest: tri = tri + [10]
    return root, tri

A = ['Am','Dm','G','C','F','Dm','E7','Am']
B = ['F','G','C','Am','Dm','G','C','E7']
C = ['Am','F','C','G','Am','F','E7','E7']
form = ['I','A','B','A','C','B','A','O']
while len(form) * 8 > nbars + 8: form.pop(-2)
while len(form) * 8 < nbars - 4: form.insert(-1, rnd.choice('ABC'))

tracks = {}
def tr(name, prog, ch, vol=100, pan=64, rev=60):
    t = mido.MidiTrack(); t.append(mido.MetaMessage('track_name', name=name))
    t.append(mido.Message('program_change', program=prog, channel=ch))
    for cc, v in ((7, vol), (10, pan), (91, rev), (93, 30)):
        t.append(mido.Message('control_change', control=cc, value=v, channel=ch))
    tracks[name] = (t, ch, [])
    return name
tr('guitar', 24, 0, 105, 50, 70)    # nylon guitar
tr('melody', 21, 1, 88, 74, 80)     # accordion
tr('strings', 48, 2, 70, 64, 100)   # string ensemble
tr('bass', 32, 3, 95, 64, 40)       # acoustic bass
tr('pizz', 45, 4, 80, 90, 70)       # pizzicato
tr('flute', 73, 5, 80, 40, 90)      # flute (alt melody)
tr('perc', 0, 9, 70, 64, 40)

def add(name, start, dur, note, vel):
    t, ch, ev = tracks[name]
    ev.append((start, 'on', note + shift, vel, ch)); ev.append((start + dur, 'off', note + shift, 0, ch))

bar = 0
prev_mel = 69
for sec_i, sec in enumerate(form):
    prog = {'I': A, 'A': A, 'B': B, 'C': C, 'O': A}[sec]
    lvl = {'I': 0, 'O': 1}.get(sec, 1 + min(sec_i, 4) // 2)
    for bi, cn in enumerate(prog):
        if bar >= nbars: break
        t0 = bar * BAR
        root, tri = chord(cn)
        last_bar = (sec == 'O' and bi == 7) or bar == nbars - 1
        # guitar: 6/8 arpeggio  root - 5th - 3rd(oct) - 5th(oct) - 3rd(oct) - 5th
        base = 40 + ((root - 4) % 12)  # around E2..D#3
        pat = [base, base + tri[2], base + 12 + tri[1], base + 12 + tri[2], base + 12 + tri[1], base + tri[2]]
        if last_bar:
            for k, n in enumerate([base, base + tri[2], base + 12, base + 12 + tri[1], base + 12 + tri[2], base + 24]):
                add('guitar', t0 + k * 20, BAR * 3, n, 80 - k * 4)
        else:
            for k, n in enumerate(pat):
                add('guitar', t0 + k * E, E * 2, n, (78 if k in (0, 3) else 62) + rnd.randint(-4, 4))
        # bass on 1 and 4
        if sec != 'I':
            add('bass', t0, E * 3, 28 + ((root - 4) % 12), 90)
            if not last_bar: add('bass', t0 + 3 * E, E * 3, 28 + ((root - 4) % 12) + tri[2] - 12 if tri[2] > 6 else 28 + ((root - 4) % 12) + tri[2], 75)
        # strings pad from level 2
        if lvl >= 2 or sec == 'O':
            for k, iv in enumerate(tri[:3]):
                add('strings', t0, BAR * (3 if last_bar else 1), 57 + ((root + iv - 9) % 12), 52)
        # percussion (tambourine + soft frame drum) on main sections
        if sec in 'BC' or (sec == 'A' and lvl >= 2):
            add('perc', t0, E, 45, 60); add('perc', t0 + 3 * E, E, 45, 48)
            for k in (0, 2, 3, 5):
                add('perc', t0 + k * E, E, 54, 34 + rnd.randint(0, 10))
        # melody
        if sec != 'I' and not last_bar:
            inst = 'flute' if sec == 'C' else 'melody'
            tones = sorted({60 + ((root + iv) % 12) for iv in tri} | {72 + ((root + iv) % 12) for iv in tri})
            tones = [x for x in tones if 62 <= x <= 81]
            pcs = {0,2,4,5,7,9,11} if cn != 'E7' else {0,2,4,5,8,9,11}
            scale = [x for x in range(60, 84) if x % 12 in pcs]
            # rhythm templates (in eighths); alternate per bar within phrase
            rhythms = [[3, 1, 2], [2, 1, 3], [1, 1, 1, 3], [3, 3], [2, 1, 1, 2], [6]]
            r = rhythms[(bi * 2 + sec_i) % 4] if bi % 4 != 3 else rhythms[3 if bi != 7 else 5]
            t = t0
            for j, d in enumerate(r):
                if j == 0 or d >= 3:
                    tgt = min(tones, key=lambda x: abs(x - prev_mel) + rnd.random() * 3)
                else:
                    step = rnd.choice([-2, -1, 1, 2])
                    cand = [x for x in scale if 0 < abs(x - prev_mel) <= 2 and (x - prev_mel) * step > 0] or [prev_mel]
                    tgt = cand[0]
                tgt = max(64, min(81, tgt))
                add(inst, t, d * E - 10, tgt, 70 + (12 if j == 0 else 0) + rnd.randint(-5, 5))
                if lvl >= 3 and inst == 'melody' and d >= 3:
                    add('pizz', t + E, E, tgt - 12, 50)
                prev_mel = tgt; t += d * E
        bar += 1

mid = mido.MidiFile(ticks_per_beat=TPB)
meta = mido.MidiTrack(); meta.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(BPM_Q)))
meta.append(mido.MetaMessage('time_signature', numerator=6, denominator=8)); mid.tracks.append(meta)
for name, (t, ch, ev) in tracks.items():
    ev.sort(key=lambda e: (e[0], e[1] == 'on'))
    now = 0
    for at, kind, n, v, c in ev:
        t.append(mido.Message('note_on' if kind == 'on' else 'note_off', note=n, velocity=v, channel=c, time=at - now)); now = at
    mid.tracks.append(t)
mid.save(out)
print('bars', bar, 'bar_s', round(bar_s, 3), 'form', ''.join(form))
