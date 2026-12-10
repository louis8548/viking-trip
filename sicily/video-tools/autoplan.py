"""Make a build.py plan from a contact-sheet info file and a group spec.
usage: autoplan.py 2026-06-19 spec.txt
spec lines:  English label | 中文地點 | 8 26:5 27 9      (index or index:seconds; videos default 4s, photos fill)
Optional first lines:  TITLE_PLACE: Catania – Ragusa – Modica   /  END_EN: ...  / END_ZH: ...
"""
import json, re, sys, datetime
day, spec = sys.argv[1], sys.argv[2]; tag = day[5:].replace('-', '')
info = json.load(open(f'/home/user/out/info{tag}.json'))
html = open('/home/user/viking-trip/sicily/index.html', encoding='utf-8').read()
m = re.search(r"day\('%s','([^']*)'" % day, html); zh_title = m.group(1) if m else ''
n = (datetime.date.fromisoformat(day) - datetime.date(2026, 6, 17)).days + 1
MESI = ['', 'GENNAIO', 'FEBBRAIO', 'MARZO', 'APRILE', 'MAGGIO', 'GIUGNO', 'LUGLIO']
dd = datetime.date.fromisoformat(day)
opts = {'TITLE_PLACE': 'Sicilia', 'END_EN': 'A Domani, Sicilia', 'END_ZH': '明天見，西西里', 'TARGET': '180'}
groups = []
for line in open(spec, encoding='utf-8'):
    line = line.strip()
    if not line or line.startswith('#'): continue
    k = line.split(':', 1)[0]
    if k in opts: opts[k] = line.split(':', 1)[1].strip(); continue
    en, zh, idx = [x.strip() for x in line.split('|')]
    items = []
    for tok in idx.split():
        i, _, s = tok.partition(':'); it = info[int(i)]
        sec = float(s) if s else (min(4.0, it['dur'] - 0.2) if it['video'] else None)
        items.append([it['id'], sec])
    groups.append({'en': en, 'zh': zh, 'items': items})
plan = {'media': f'/home/user/media/d{tag}', 'out': f'/home/user/out/day{n:02d}-{tag}.mp4',
        'music': f'/home/user/out/m{tag}.wav', 'target': float(opts['TARGET']),
        'title': {'day': f'DAY {n}', 'date': f'{dd.day} {MESI[dd.month]} 2026', 'zh': zh_title, 'place': opts['TITLE_PLACE']},
        'end': {'en': opts['END_EN'], 'zh': opts['END_ZH']}, 'groups': groups}
json.dump(plan, open(f'/home/user/out/plan{tag}.json', 'w'), ensure_ascii=False, indent=1)
print(f'/home/user/out/plan{tag}.json', plan['out'], 'items', sum(len(g['items']) for g in groups))
