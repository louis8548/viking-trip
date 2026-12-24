"""Write the HLS master playlists and videos.json for rendered videos.
usage: publish.py plans_dir videos_dir   (videos_dir holds YYYY-MM-DD.mp4 and recap/recap-N/{432,720}/)"""
import glob, json, os, re, subprocess, sys
plans, vid = sys.argv[1], sys.argv[2]
mmss = lambda s: f'{int(round(s)) // 60}:{int(round(s)) % 60:02d}'
plan = lambda n: json.load(open(f'{plans}/{n}.json'))
def rates(folder):
    pl = open(f'{folder}/p.m3u8').read(); segs = re.findall(r'#EXTINF:([\d.]+),\s*\n(\S+)', pl); size = [os.path.getsize(f'{folder}/{f}') * 8 for _, f in segs]; dur = [float(d) for d, _ in segs]
    return max(s / d for s, d in zip(size, dur) if d > 1), sum(size) / sum(dur), sum(dur)
def codec(folder):
    r = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=profile,level', '-of', 'json', f'{folder}/s000.ts']))['streams'][0]
    return {'High': 'avc1.6400', 'Main': 'avc1.4d40'}[r['profile']] + f"{r['level']:02x}"
out = {}
for n in range(16, 28):
    d = f'2023-08-{n}'; assert os.path.exists(f'{vid}/{d}.mp4') and os.path.exists(f'{vid}/{d}.jpg'), d
    out[d] = {'src': d + '.mp4', 'poster': d + '.jpg', 'title': plan(f'd08{n}')['title']['zh']}
parts = []; total = 0
for n in range(1, 6):
    r = f'{vid}/recap/recap-{n}'; m = '#EXTM3U\n#EXT-X-VERSION:6\n#EXT-X-INDEPENDENT-SEGMENTS\n'
    for q, res in (('432', '768x432'), ('720', '1280x720')):    # smallest first: players start with the first level
        peak, avg, dur = rates(f'{r}/{q}'); m += f'#EXT-X-STREAM-INF:BANDWIDTH={peak:.0f},AVERAGE-BANDWIDTH={avg:.0f},RESOLUTION={res},CODECS="{codec(f"{r}/{q}")},mp4a.40.2"\n{q}/p.m3u8\n'
    open(f'{r}/index.m3u8', 'w').write(m); total += dur
    days = {1: '8/16–18', 2: '8/18–19', 3: '8/20–22', 4: '8/23–24', 5: '8/25–28'}[n]
    parts.append({'src': f'recap/recap-{n}/index.m3u8', 'poster': f'recap/recap-{n}.jpg', 'title': plan(f'r{n}')['title']['zh'] + ' ' + days, 'dur': mmss(dur)})
out['recap'] = {'title': '', 'dur': mmss(total), 'parts': parts}
json.dump(out, open(f'{vid}/videos.json', 'w'), ensure_ascii=False, indent=1); print(json.dumps(out['recap'], ensure_ascii=False, indent=1))
