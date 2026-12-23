"""Render a beat-aligned plan. usage: build.py plan.json music.wav out  (out = file.mp4, a folder for two-level HLS, or stills:sheet.jpg)"""
import json, os, re, subprocess, sys, io
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageCms
import pillow_heif; pillow_heif.register_heif_opener(); cv2.setNumThreads(1)
P = json.load(open(sys.argv[1])); MUS, OUT = sys.argv[2], sys.argv[3]; STILL = OUT.startswith('stills:')
W, H, FPS = 1280, 720, 30; RAW = '/home/user/media/raw/'; CACHE = '/home/user/media/cache/'; os.makedirs(CACHE, exist_ok=True)
bs = 60 / P['bpm']; fr = lambda beat: round(beat * bs * FPS); TOTAL = fr(P['beats'])
CIN = '/home/user/fonts/c/package/files/cinzel-latin-%d-normal.woff'; CINX = CIN.replace('latin-', 'latin-ext-')
def cjk(sz, bold=True): return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc' % ('Bold' if bold else 'Regular'), sz, index=3)
SRGB = ImageCms.createProfile('sRGB')
def photo(i):
    c = CACHE + i + '.jpg'
    if not os.path.exists(c):
        im = Image.open(RAW + i); icc = im.info.get('icc_profile'); im = ImageOps.exif_transpose(im).convert('RGB')
        s = max(1536 / im.width, 864 / im.height); s = min(1, s)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS, reducing_gap=2)
        if icc:
            try: im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), SRGB, outputMode='RGB')
            except Exception as e: print('icc', i, e)
        im.save(c + f'.{os.getpid()}', 'JPEG', quality=95, subsampling=0); os.rename(c + f'.{os.getpid()}', c)
    return cv2.cvtColor(cv2.imread(c, cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION), cv2.COLOR_BGR2RGB)
def cover(a, w, h):
    s = max(w / a.shape[1], h / a.shape[0]); b = cv2.resize(a, (max(w, round(a.shape[1] * s)), max(h, round(a.shape[0] * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y, x = int((b.shape[0] - h) * .5), (b.shape[1] - w) // 2; return b[y:y + h, x:x + w]
def blurbg(a, w, h):
    b = cover(cv2.resize(a, (a.shape[1] // 6 + 1, a.shape[0] // 6 + 1), interpolation=cv2.INTER_AREA), w // 8, h // 8)
    b = cv2.GaussianBlur(b, (0, 0), 5); return cv2.convertScaleAbs(cv2.resize(b, (w, h), interpolation=cv2.INTER_CUBIC), alpha=.55)
def still(shot):
    a = [photo(s['id']) for s in shot['src']]; CW, CHh = 1536, 864
    if len(a) == 1:
        a = a[0]; r = a.shape[1] / a.shape[0]
        if r >= 1.2: return cover(a, CW, max(CHh, round(CW / r)))
        bg = blurbg(a, CW, CHh); w = round(CHh * r); bg[:, (CW - w) // 2:(CW - w) // 2 + w] = cover(a, w, CHh); return bg
    n = len(a); g = 10; w = (CW - g * (n - 1)) // n; c = np.full((CHh, CW, 3), 14, np.uint8)
    for k, x in enumerate(a): c[:, k * (w + g):k * (w + g) + w] = cover(x, w, CHh)
    return c
# HLG is SDR-compatible by design: showing it as BT.709 keeps skies neutral, where a filmic tone map turned them cyan
TM = 'setparams=color_trc=bt2020-10,zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p,eq=saturation=1.08'
def vframes(shot, n, lead):
    s = shot['src'][0]; m = json.load(open('/home/user/media/meta/' + s['id'])); por = (m['w'] < m['h']) ^ (abs(int(m.get('rot') or 0)) == 90)
    need = n / FPS; st = shot['start'] if shot['start'] is not None else max(0, (s['dur'] - need) / 2); slow = ''
    if s['dur'] < need + .1: slow = f"setpts=PTS*{(need + .15) / s['dur']:.4f},"; st = 0
    st = max(0, st - lead / FPS) if not slow else 0
    w = round(H * min(m['w'], m['h']) / max(m['w'], m['h']) / 2) * 2 if por else W
    size = f'scale={w}:{H}:flags=area' if por else f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=area,crop={W}:{H}'
    vf = slow + f"fps={FPS},{size}" + (',' + TM if s.get('trc') == 'arib-std-b67' else '')
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-threads', '2', '-ss', f'{st:.3f}', '-i', RAW + s['id'], '-an', '-vf', vf, '-frames:v', str(n), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    last = None
    for i in range(n):
        b = pr.stdout.read(w * H * 3)
        if len(b) == w * H * 3:
            f = np.frombuffer(b, np.uint8).reshape(H, w, 3)
            if por:
                g = blurbg(f, W, H); g[:, (W - w) // 2:(W - w) // 2 + w] = f; f = g
            last = f
        assert last is not None, s
        yield last
    pr.kill()
S = P['shots']; N = len(S); gstart = {g['beat'] for g in P['groups'][1:]}
F0 = [fr(s['beat']) for s in S] + [TOTAL]
PRE, POST = [], []          # dissolve window around each boundary: mostly before the beat, new picture is full just after it
for k, s in enumerate(S):
    quick = s['beats'] <= 2 or (k and S[k - 1]['beats'] <= 2); PRE.append(0 if k == 0 else 2 if quick else 8); POST.append(0 if k == 0 else 1 if quick else 2)
class Shot:
    def __init__(self, k):
        s = S[k]; self.k = k; self.a = F0[k] - PRE[k]; self.b = F0[k + 1] + (POST[k + 1] if k + 1 < N else 0); self.n = self.b - self.a; self.s = s
        self.vid = s['src'][0]['video']; self.punch = s['beat'] in gstart or (s['beats'] <= 2)
        if self.vid: self.it = vframes(s, self.n, PRE[k])
        else: self.im = still(s)
    def frame(self, f):
        t = (f - self.a) / max(1, self.n - 1); hit = f - F0[self.k]; z = 1 + (.05 * np.exp(-hit / 5) if self.punch and hit >= 0 else 0)
        if self.vid:
            im = next(self.it)
            if z > 1.003:
                M = np.float32([[1 / z, 0, W / 2 * (1 - 1 / z)], [0, 1 / z, H / 2 * (1 - 1 / z)]]); im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            return im
        h, w = self.im.shape[:2]; amt = min(.10, .028 * self.n / FPS); u = t if self.k % 2 == 0 else 1 - t
        vw = w / (1.02 + amt * u) / z; vh = vw * H / W
        px = [0, .5, -.5][self.k % 3] * (t - .5); py = [.22, -.22][self.k // 2 % 2] * (t - .5)
        x = np.clip(w / 2 + px * (w - vw) - vw / 2, 0, w - vw); y = np.clip((h - vh) * (.5 + py), 0, max(0, h - vh))
        M = np.float32([[vw / W, 0, x], [0, vh / H, y]])
        return cv2.warpAffine(self.im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
# ---- text
GOLD = (190, 222, 235, 255); WHITE = (255, 255, 255, 255)
class Cin:      # Cinzel with latin-ext fallback for þ ð and accented capitals
    def __init__(self, sz, w=600): self.a = ImageFont.truetype(CIN % w, sz); self.b = ImageFont.truetype(CINX % w, sz)
def ctext(d, x, y, t, f, fill, sh=2, anchor='m'):
    w = d.textlength(t, font=f.a); x = x - w / 2 if anchor == 'm' else x
    d.text((x + sh, y + sh), t, font=f.a, fill=(0, 0, 0, 170), anchor='lm'); d.text((x, y), t, font=f.a, fill=fill, anchor='lm')
def ztext(d, x, y, t, f, fill=WHITE, sh=2, anchor='mm'):
    d.text((x + sh, y + sh), t, font=f, fill=(0, 0, 0, 170), anchor=anchor); d.text((x, y), t, font=f, fill=fill, anchor=anchor)
def layer(): im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); return im
def title_png():
    T = P['title']; g = Image.new('L', (1, H))
    for y in range(H): g.putpixel((0, y), int(185 * min(1, max(0, (y - 210) / 260))))
    im = layer(); im.paste((8, 16, 28, 255), (0, 0, W, H), g.resize((W, H))); lay = layer(); d = ImageDraw.Draw(lay)
    if T['top']: ctext(d, W / 2, 432, T['top'], Cin(30), GOLD)
    else: ztext(d, W / 2, 405, T['chapter'], cjk(28), GOLD)
    d.line((W / 2 - 150, 462, W / 2 + 150, 462), fill=GOLD, width=2)
    ztext(d, W / 2, 505, T['zh'], cjk(56), sh=3); ctext(d, W / 2, 566, T['place'], Cin(24, 500), (238, 240, 244, 255))
    if not T['top']: ctext(d, W / 2, 606, T['date'], Cin(22, 500), GOLD)
    return Image.alpha_composite(im, lay)
def place_png(g):
    im = layer(); d = ImageDraw.Draw(im); fz = cjk(36); fe = Cin(20); w = int(max(d.textlength(g['zh'], font=fz), d.textlength(g['en'].upper(), font=fe.a))) + 70
    bx = Image.new('RGBA', (w + 40, 146), (0, 0, 0, 0)); ImageDraw.Draw(bx).rounded_rectangle((10, 10, w + 28, 134), 12, fill=(10, 18, 30, 135)); im.alpha_composite(bx.filter(ImageFilter.GaussianBlur(2)), (38, H - 200))
    d.rectangle((66, H - 172, 70, H - 82), fill=GOLD); ctext(d, 88, H - 154, g['en'].upper(), fe, GOLD, anchor='l'); ztext(d, 86, H - 106, g['zh'], fz, anchor='lm'); return im
def end_png():
    im = Image.new('RGBA', (W, H), (8, 16, 28, 140)); d = ImageDraw.Draw(im)
    ctext(d, W / 2, 310, P['end']['en'], Cin(46), GOLD); ztext(d, W / 2, 386, P['end']['zh'], cjk(42)); ztext(d, W / 2, 450, '冰火之島 · 2023', cjk(22, False), (230, 232, 238, 255)); return im
class Ov:
    def __init__(self, im, a, b):
        bb = im.getbbox(); self.bb = bb; q = np.asarray(im.crop(bb)); al = q[..., 3:4].astype(np.uint16); self.al = np.repeat(al, 3, 2); self.pre = q[..., :3].astype(np.uint16) * al; self.a, self.b = a, b
    def put(self, fr_, f):
        k = min(1, (f - self.a) / 14, (self.b - f) / 16)
        if k <= 0: return
        k = int(k * 256); x0, y0, x1, y1 = self.bb; r = fr_[y0:y1, x0:x1]
        r[:] = ((r.astype(np.uint32) * (65280 - self.al.astype(np.uint32) * k) + self.pre.astype(np.uint32) * k) // 65280).astype(np.uint8)
ov = [Ov(title_png(), 8, min(F0[1], round(6 * FPS)) if S[0]['beats'] >= 8 else F0[2])]
for i, g in enumerate(P['groups']):
    if i and g['zh']:
        e = P['groups'][i + 1]['beat'] if i + 1 < len(P['groups']) else P['beats']; a = fr(g['beat']) - 2
        lim = fr(e) - 6
        if i + 1 == len(P['groups']) and P['end']: lim = min(lim, F0[-2] - 4) if S[-1]['beat'] > g['beat'] else lim
        ov.append(Ov(place_png(g), a, min(a + round(4.6 * FPS), lim)))
if P['end']: ov.append(Ov(end_png(), max(F0[-2] + 24, TOTAL - round(6.2 * FPS)), TOTAL + 40))
def compose(f, act):
    fs = [(s, s.frame(f)) for s in act]; im = fs[0][1]
    if len(fs) > 1:
        s2 = fs[1][0]; k = s2.k; t = (f - s2.a + 1) / (PRE[k] + POST[k] + 1); im = cv2.addWeighted(im, 1 - t, fs[1][1], t, 0)
    im = np.array(im)
    for o in ov:
        if o.a < f < o.b: o.put(im, f)
    v = min(1, (f + 1) / 20, (TOTAL - f) / 40)
    return cv2.convertScaleAbs(im, alpha=v) if v < 1 else im
if STILL:
    tiles = []
    for k, s in enumerate(S):
        sh = Shot(k); f = (sh.a + sh.b) // 2
        if sh.vid:
            for _ in range(sh.n // 2): im = next(sh.it)
            im = np.array(im)
        else: im = np.array(sh.frame(f))
        for o in ov:
            if o.a < f < o.b: o.put(im, f)
        im = cv2.resize(im, (400, 225), interpolation=cv2.INTER_AREA); cv2.putText(im, f"{k} {s['tok']}{' V' if sh.vid else ''}", (4, 14), 0, .45, (255, 240, 0), 1, cv2.LINE_AA); tiles.append(im)
    while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)]); Image.fromarray(sheet).save(OUT[7:], quality=85); sys.exit()
# ---- encode
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', MUS, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; lufs = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
D = TOTAL / FPS; af = f'atrim=0:{D:.3f},volume={-16 - lufs:.2f}dB,alimiter=limit=0.84:level=0:latency=1,afade=t=out:st={D - 1.5:.2f}:d=1.5'
src = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', MUS]
CSC = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv'
# rate caps keep the whole repo under the 1 GB GitHub Pages limit
X = ['-c:v', 'libx264', '-preset', 'slower', '-c:a', 'aac', '-ar', '44100']
if OUT.endswith('.mp4'):
    cmd = src + ['-filter_complex', f'[0:v]{CSC}[v];[1:a]{af}[a]', '-map', '[v]', '-map', '[a]'] + X + ['-crf', '28', '-maxrate', '780k', '-bufsize', '2300k', '-g', '150', '-b:a', '80k', '-movflags', '+faststart', OUT]
else:
    for q in ('432', '720'): os.makedirs(f'{OUT}/{q}', exist_ok=True)
    h = lambda q: ['-force_key_frames', 'expr:gte(t,n_forced*4)', '-sc_threshold', '0', '-g', '120', '-f', 'hls', '-hls_time', '4', '-hls_playlist_type', 'vod', '-hls_flags', 'independent_segments', '-hls_segment_filename', f'{OUT}/{q}/s%03d.ts', f'{OUT}/{q}/p.m3u8']
    cmd = src + ['-filter_complex', f'[0:v]{CSC},split[v][w];[w]scale=768:432:flags=lanczos[s];[1:a]{af},asplit[a][b]'] + \
        ['-map', '[s]', '-map', '[a]'] + X + ['-crf', '28', '-maxrate', '330k', '-bufsize', '990k', '-b:a', '64k'] + h('432') + \
        ['-map', '[v]', '-map', '[b]'] + X + ['-crf', '27.5', '-maxrate', '800k', '-bufsize', '2400k', '-b:a', '96k'] + h('720')
pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); act = []; nx = 0; post = OUT[:-4] + '.jpg' if OUT.endswith('.mp4') else OUT + '.jpg'
for f in range(TOTAL):
    while nx < N and F0[nx] - PRE[nx] <= f: act.append(Shot(nx)); nx += 1
    act = [s for s in act if f < s.b]; im = compose(f, act[-2:]); pr.stdin.write(im.data)
    if f == 75: Image.fromarray(im).resize((960, 540), Image.LANCZOS).save(post, quality=68, optimize=True, progressive=True)
pr.stdin.close(); assert pr.wait() == 0; print('done', OUT, round(D, 2))
