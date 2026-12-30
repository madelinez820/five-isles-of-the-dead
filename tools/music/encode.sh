#!/bin/sh
# encode.sh WORKDIR OUTDIR : every master to .ogg (Vorbis) and .m4a (AAC)
for f in isle sea wind step1 step2 step3 step4 step5 step6 stone1 stone2 stone3 stone4 knock; do
  r=112k; [ $f = isle ] && r=160k
  ffmpeg -v error -y -i "$1/$f.wav" -map_metadata -1 -c:a libvorbis -b:a $r "$2/$f.ogg"
  ffmpeg -v error -y -i "$1/$f.wav" -map_metadata -1 -c:a aac -b:a $r -movflags +faststart "$2/$f.m4a"
done
P="$(dirname "$0")"
for f in isle sea wind; do r=112k; [ $f = isle ] && r=160k; "$P/../.venv/bin/python" "$P/loop_m4a.py" "$1/$f.wav" "$2/$f.m4a" $r
  "$P/../.venv/bin/python" "$P/loop_ogg.py" "$1/$f.wav" "$2/$f.ogg" 6 8; done
