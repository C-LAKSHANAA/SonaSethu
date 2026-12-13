#!/bin/sh
# one clip per scene (held still, fade in/out inside the clip), identical settings, then concat with -c copy
set -e
OUT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "${VIDEO_WORK:-/tmp/sonasetu-video}"
mkdir -p clips
dur() { case "$1" in 00) echo 5;; 01) echo 7;; 02) echo 7;; 03) echo 9;; 04) echo 7;; 05) echo 9;; 06) echo 6;;
  07) echo 9;; 08) echo 10;; 09) echo 7;; 10) echo 8;; 11) echo 10;; 12) echo 8;; 13) echo 8;; 14) echo 8;; 15) echo 5;; esac; }
: > list.txt
for f in frames/*.png; do
  k=$(basename "$f" .png); d=$(dur "$k"); out="clips/$k.mp4"; tmp="clips/$k.part.mp4"
  ffmpeg -y -loglevel error -framerate 30 -i "$f" \
    -vf "format=yuv420p,loop=-1:1,trim=duration=$d,fade=t=in:st=0:d=0.4,fade=t=out:st=$(echo "$d - 0.4" | bc):d=0.4" \
    -c:v libx264 -crf 18 -preset veryfast -pix_fmt yuv420p -r 30 "$tmp" && mv "$tmp" "$out"
  echo "file '$out'" >> list.txt
done
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy sonasetu-demo-backup.part.mp4 && mv sonasetu-demo-backup.part.mp4 "$OUT_DIR/sonasetu-demo-backup.mp4"
