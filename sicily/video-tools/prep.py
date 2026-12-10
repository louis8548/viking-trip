"""Download a day's media and make a numbered contact sheet.
usage: prep.py 2026-06-19
"""
import json, os, subprocess, sys, datetime, zoneinfo
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageOps
day = sys.argv[1]; tag = day[5:].replace('-', '')
z = zoneinfo.ZoneInfo('Europe/Rome')
d = json.load(open('/home/user/viking-trip/sicily/drive-photos.json'))
vs = sorted([v for v in d.values() if v['day'] == day], key=lambda v: (not v['cap'].startswith('DJI'), v['at']))
mdir = f'/home/user/media/d{tag}'; os.makedirs(mdir, exist_ok=True)
def dl(v):
    p = os.path.join(mdir, v['d'])
    if os.path.exists(p) and os.path.getsize(p) > 1000: return
    subprocess.run(['curl', '-sSL', '--retry', '3', '--max-time', '1200', '-o', p,
                    f"https://drive.usercontent.google.com/download?id={v['d']}&export=download&confirm=t"])
with ThreadPoolExecutor(6) as ex: list(ex.map(dl, vs))
rows = []
def thumb(i_v):
    i, v = i_v; p = os.path.join(mdir, v['d']); t = f'/tmp/th_{tag}_{i}.jpg'
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,format_name', '-of', 'json', p],
                                  capture_output=True, text=True).stdout or '{}')
    dur = float(j.get('format', {}).get('duration') or 0)
    isv = 'mov' in j.get('format', {}).get('format_name', '') or dur > 1.0
    if isv:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{dur/2:.1f}', '-i', p, '-frames:v', '1', '-update', '1', '-vf', 'scale=320:-2', t])
        im = Image.open(t)
    else:
        try:
            im = ImageOps.exif_transpose(Image.open(p)); im.draft('RGB', (640, 640)); im = im.convert('RGB'); im.thumbnail((320, 320))
        except Exception:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-vf', 'scale=320:-2', t]); im = Image.open(t)
    return i, v, isv, dur, im
with ThreadPoolExecutor(4) as ex: res = list(ex.map(thumb, enumerate(vs)))
cols = 8; cw, ch = 320, 200
sheet = Image.new('RGB', (cols * cw, ((len(res) + cols - 1) // cols) * ch), (30, 30, 30))
dr = ImageDraw.Draw(sheet); f = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 20, index=3)
info = []
for i, v, isv, dur, im in res:
    x, y = (i % cols) * cw, (i // cols) * ch
    im = ImageOps.fit(im.convert('RGB'), (cw - 4, ch - 4)); sheet.paste(im, (x + 2, y + 2))
    hm = datetime.datetime.fromtimestamp(v['at'] / 1000, z).strftime('%H:%M') if v['cap'].startswith('DJI') else ''
    lab = f"{i} {'V%ds' % dur if isv else 'P'} {hm}"
    dr.rectangle((x + 2, y + 2, x + 150, y + 28), fill=(0, 0, 0)); dr.text((x + 6, y + 3), lab, font=f, fill=(255, 230, 0))
    info.append(dict(i=i, id=v['d'], video=isv, dur=round(dur, 1), cap=v['cap'], t=hm, w=im.width))
sheet.save(f'/home/user/out/sheet{tag}.jpg', quality=80)
json.dump(info, open(f'/home/user/out/info{tag}.json', 'w'), ensure_ascii=False, indent=0)
for x in info: print(x['i'], 'V' if x['video'] else 'P', x['dur'], x['t'], x['cap'] if not x['cap'].startswith('DJI') else '')
