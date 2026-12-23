"""Turn a spec (specs/*.txt) into a beat-aligned plan JSON.
usage: plan.py specs/d0818.txt out_dir
spec lines: Local label | 中文地點 | 18.10:8 a16 17.56+17.57+17.58:4    (source.index[:beats][@start seconds]; default 4 beats = 1 bar)
Shots last whole beats, so every picture change falls on a beat, and every place starts on a bar line.
"""
import json, os, re, sys
O = '/home/user/out'
IDX = json.load(open(f'{O}/idx.json')); XA = json.load(open(f'{O}/XA.json')); XB = json.load(open(f'{O}/XB.json'))
def look(tok):
    if tok[0] in 'ab': return (XA if tok[0] == 'a' else XB)[int(tok[1:])]
    d, i = tok.split('.'); return IDX[f'2023-08-{d}'][int(i)]
spec, out = sys.argv[1], sys.argv[2]; name = os.path.basename(spec)[:-4]
opt = {'END_EN': 'Góða nótt, Ísland', 'END_ZH': '明天見，冰島'}; shots = []; groups = []; beat = 0
for line in open(spec, encoding='utf-8'):
    line = line.strip()
    m = re.match(r'([A-Z_]+): (.*)', line)
    if m: opt[m[1]] = m[2]; continue
    if not line: continue
    en, zh, items = [x.strip() for x in line.split('|')]
    assert beat % 4 == 0, (name, en, beat)
    groups.append({'en': en, 'zh': zh, 'beat': beat})
    for tok in items.split():
        tok, _, st = tok.partition('@'); tok, _, n = tok.partition(':'); n = int(n or 4)
        src = [look(t) for t in tok.split('+')]
        shots.append({'src': [{k: s.get(k) for k in ('id', 'video', 'dur', 'trc')} for s in src], 'tok': tok, 'beat': beat, 'beats': n,
                      'start': float(st) if st else None, 'group': len(groups) - 1})
        beat += n
assert beat % 4 == 0, (name, 'end', beat)
bpm, key, lead, seed = opt['STYLE'].split()
if opt['DATE'].startswith('2023'):
    day = int(opt['DATE'][-2:]); html = open('/home/user/viking-trip/iceland/index.html', encoding='utf-8').read()
    zh = re.search(r"day\('%s','([^']*)'" % opt['DATE'], html)[1]
    title = {'top': f'DAY {day-14}  ·  {day} ÁGÚST 2023', 'zh': zh, 'place': opt['PLACE']}
else:
    title = {'top': None, 'chapter': opt['DATE'], 'date': opt['EN'], 'zh': opt['ZH'], 'place': opt['PLACE']}
p = dict(name=name, bpm=float(bpm), key=int(key), lead=lead, seed=int(seed), beats=beat, title=title,
         end={'en': opt['END_EN'], 'zh': opt['END_ZH']} if name not in ('r1', 'r2', 'r3', 'r4') else None, groups=groups, shots=shots)
os.makedirs(out, exist_ok=True); json.dump(p, open(f'{out}/{name}.json', 'w'), ensure_ascii=False, indent=1)
print(name, 'shots', len(shots), 'bars', beat // 4, 'sec', round(beat * 60 / p['bpm'], 1))
