#!/bin/bash
# usage: render.sh 2026-06-19   (after prep.py + spec file /home/user/out/specMMDD.txt)
set -e
DAY=$1; TAG=$(echo ${DAY:5} | tr -d -); S=/home/user/scripts; O=/home/user/out
python3 $S/autoplan.py $DAY $O/spec$TAG.txt
OUT=$(python3 -c "import json;print(json.load(open('$O/plan$TAG.json'))['out'])")
TGT=$(python3 -c "import json;print(json.load(open('$O/plan$TAG.json'))['target'])")
python3 $S/music.py $O/m$TAG.mid $(python3 -c "print($TGT+4)") $TAG 0
fluidsynth -ni -g 0.6 -r 48000 -F $O/m$TAG.wav /usr/share/sounds/sf2/FluidR3_GM.sf2 $O/m$TAG.mid >/dev/null 2>&1
python3 $S/build.py $O/plan$TAG.json | grep -v '^seg'
V=/home/user/viking-trip/sicily/videos; mkdir -p $V
ffmpeg -v error -y -i $OUT -vf scale=1280:720 -c:v libx264 -preset slow -crf 27 -maxrate 2.5M -bufsize 5M -c:a aac -b:a 128k -movflags +faststart $V/$DAY.mp4
ffmpeg -v error -y -ss 8 -i $V/$DAY.mp4 -frames:v 1 -update 1 -q:v 4 $V/$DAY.jpg
mkdir -p /mnt/project-files/videos/ && cp $OUT /mnt/project-files/videos/
ls -la $V/$DAY.mp4 $OUT
