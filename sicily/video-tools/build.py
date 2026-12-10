"""Build a day memory video from a plan JSON.
plan: {"media": dir, "out": path, "music": wav, "target": 180,
       "title": {"day": "DAY 2", "date": "18 JUNE 2026", "zh": "...", "place": "Catania, Sicilia"},
       "end": {"zh": "...", "en": "..."},
       "groups": [{"en": "...", "zh": "...", "items": [[id, seconds_or_null]]}]}
Photos get Ken Burns; videos use their middle part. Null seconds = flexible (photos fill to target).
"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

plan = json.load(open(sys.argv[1]))
W, H, FPS, XF = 1920, 1080, 30, 0.6
media = plan['media']
work = plan['out'] + '.work'; os.makedirs(work, exist_ok=True)
CJK_B = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 3)
CJK_R = ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 3)
CIN = '/home/user/fonts/c/package/files/cinzel-latin-%d-normal.woff'
def cjk(sz, bold=True): f, i = CJK_B if bold else CJK_R; return ImageFont.truetype(f, sz, index=i)
def cin(sz, w=600): return ImageFont.truetype(CIN % w, sz)

def probe(p):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,format_name:stream=codec_type',
                                   '-of', 'json', p], capture_output=True, text=True).stdout)
    vid = any(s['codec_type'] == 'video' for s in j['streams'])
    d = float(j['format'].get('duration') or 0)
    return ('mov' in j['format'].get('format_name', '') or d > 1.0), d

# ---- collect segments
segs = []
for gi, g in enumerate(plan['groups']):
    for k, (fid, sec) in enumerate(g['items']):
        isv, dur = probe(os.path.join(media, fid))
        if isv and dur < 1.6: print('skip short clip', fid); continue
        segs.append(dict(id=fid, video=isv, src_dur=dur, sec=sec, group=gi, first=(k == 0)))
fixed = sum(s['sec'] or 0 for s in segs)
flex = [s for s in segs if not s['sec']]
total_needed = plan['target'] + XF * (len(segs) - 1)
each = (total_needed - fixed) / max(1, len(flex))
print('segments', len(segs), 'flex', len(flex), 'flex each', round(each, 2))
for s in segs:
    if not s['sec']: s['sec'] = max(1.8, min(each, 4.5))
    if s['video']: s['sec'] = min(s['sec'], s['src_dur'] - 0.1)

# ---- render segments
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); raise SystemExit(1)

for i, s in enumerate(segs):
    out = f"{work}/s{i:03d}.mp4"; s['file'] = out
    if os.path.exists(out): continue
    src = os.path.join(media, s['id']); n = int(round(s['sec'] * FPS))
    if s['video']:
        ss = max(0.0, (s['src_dur'] - s['sec']) / 2)
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p"
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ss:.2f}', '-i', src, '-t', f"{s['sec']:.3f}", '-an', '-vf', vf,
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', out])
    else:
        im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
        im = ImageOps.fit(im, (3840, 2160), Image.LANCZOS)
        jp = f"{work}/p{i:03d}.jpg"; im.save(jp, quality=92)
        z1 = 1.10
        zin = i % 2 == 0
        zexpr = f"1+{z1-1}*on/{n}" if zin else f"{z1}-{z1-1}*on/{n}"
        drift = ['iw/2-(iw/zoom/2)', 'iw/2-(iw/zoom/2)+(iw-iw/zoom)/2*(on/%d-0.5)' % n][i % 3 == 1]
        vf = (f"zoompan=z='{zexpr}':x='{drift}':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},format=yuv420p")
        run(['ffmpeg', '-v', 'error', '-y', '-i', jp, '-vf', vf, '-frames:v', str(n),
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', out])
    print('seg', i, s['id'][:8], 'V' if s['video'] else 'P', round(s['sec'], 2), flush=True)

# ---- timeline positions
t = 0.0
for i, s in enumerate(segs):
    s['start'] = t; t += s['sec'] - XF
total = t + XF
print('total', round(total, 2))

# ---- overlays (PNG)
def shadow_text(d, xy, txt, font, fill=(255, 255, 255, 255), anchor='la', sh=3):
    x, y = xy
    d.text((x + sh, y + sh), txt, font=font, fill=(0, 0, 0, 150), anchor=anchor)
    d.text((x, y), txt, font=font, fill=fill, anchor=anchor)

GOLD = (233, 196, 106, 255)
def title_png(path):
    T = plan['title']
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    grad = Image.new('L', (1, H))
    for y in range(H): grad.putpixel((0, y), int(175 * min(1, max(0, (y - 330) / 380))))
    im.paste((10, 14, 30, 255), (0, 0, W, H), grad.resize((W, H)))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    shadow_text(d, (W // 2, 640), f"{T['day']}  ·  {T['date']}", cin(46, 600), GOLD, 'mm')
    shadow_text(d, (W // 2, 740), T['zh'], cjk(84), anchor='mm', sh=4)
    shadow_text(d, (W // 2, 840), T['place'], cin(40, 400), (240, 236, 225, 255), 'mm')
    d.line((W // 2 - 220, 690, W // 2 + 220, 690), fill=GOLD, width=2)
    im = Image.alpha_composite(im, lay); im.save(path)

def place_png(path, en, zh):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    fz, fe = cjk(54), cin(30, 600)
    wz = d.textlength(zh, font=fz); we = d.textlength(en, font=fe)
    w = int(max(wz, we)) + 80
    box = Image.new('RGBA', (w + 40, 190), (0, 0, 0, 0))
    ImageDraw.Draw(box).rounded_rectangle((0, 0, w + 40, 190), 18, fill=(12, 16, 32, 120))
    box = box.filter(ImageFilter.GaussianBlur(2))
    im.alpha_composite(box, (70, H - 280))
    d.rectangle((100, H - 250, 106, H - 120), fill=GOLD)
    shadow_text(d, (132, H - 248), en.upper(), fe, GOLD, sh=2)
    shadow_text(d, (130, H - 200), zh, fz, sh=3)
    im.save(path)

def end_png(path):
    E = plan['end']
    im = Image.new('RGBA', (W, H), (10, 14, 30, 150)); d = ImageDraw.Draw(im)
    shadow_text(d, (W // 2, 470), E['en'], cin(64, 600), GOLD, 'mm')
    shadow_text(d, (W // 2, 580), E['zh'], cjk(60), anchor='mm')
    shadow_text(d, (W // 2, 680), '西西里的千年王座 · 2026', cjk(32, False), (230, 226, 215, 255), 'mm', 2)
    im.save(path)

ovs = []
p = f"{work}/o_title.png"; title_png(p); ovs.append((p, 0.0, 6.0))
for i, s in enumerate(segs):
    if s['first'] and s['group'] > 0 or (s['first'] and s['group'] == 0 and False):
        g = plan['groups'][s['group']]
        if not g.get('zh'): continue
        p = f"{work}/o_place{s['group']}.png"; place_png(p, g['en'], g['zh'])
        ovs.append((p, s['start'] + 0.4, min(s['start'] + 5.0, total)))
p = f"{work}/o_end.png"; end_png(p); ovs.append((p, total - 6.0, total))

# ---- assemble
cmd = ['ffmpeg', '-v', 'error', '-y']
for s in segs: cmd += ['-i', s['file']]
for p, a, b in ovs: cmd += ['-loop', '1', '-t', f'{total:.3f}', '-i', p]
cmd += ['-i', plan['music']]
fc = []; last = '0:v'; acc = segs[0]['sec']
for i in range(1, len(segs)):
    off = acc - XF
    fc.append(f"[{last}][{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]")
    last = f"x{i}"; acc = off + segs[i]['sec']
base = len(segs)
for k, (p, a, b) in enumerate(ovs):
    fi = base + k
    fc.append(f"[{fi}:v]format=rgba,fade=t=in:st={a:.2f}:d=0.8:alpha=1,fade=t=out:st={b-0.8:.2f}:d=0.8:alpha=1[o{k}]")
    fc.append(f"[{last}][o{k}]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[v{k}]"); last = f"v{k}"
fc.append(f"[{last}]fade=t=in:st=0:d=1,fade=t=out:st={total-1.5:.2f}:d=1.5,format=yuv420p[vout]")
ai = base + len(ovs)
fc.append(f"[{ai}:a]atrim=0:{total:.3f},afade=t=in:d=1,afade=t=out:st={total-4:.2f}:d=4,loudnorm=I=-16:TP=-1.5[aout]")
open(f"{work}/fc.txt", 'w').write(';\n'.join(fc))
cmd += ['-filter_complex_script', f"{work}/fc.txt", '-map', '[vout]', '-map', '[aout]',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-maxrate', '6M', '-bufsize', '12M',
        '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart', plan['out']]
run(cmd)
print('done', plan['out'])
