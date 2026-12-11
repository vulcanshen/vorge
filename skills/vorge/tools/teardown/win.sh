#!/bin/sh
# win.sh <video> <out.jpg> <fps> <cols> <tile_w> <start> <dur> [<start> <dur> ...]  : several windows on one sheet, each starting a new row
V=$1; O=$2; FPS=$3; COLS=$4; TW=$5; shift 5
T=$(mktemp -d); i=0
while [ $# -ge 2 ]; do
  ffmpeg -v error -y -ss "$1" -t "$2" -i "$V" -vf "fps=$FPS,scale=$TW:-2,tile=${COLS}x1:padding=3:color=0x666666" -q:v 4 "$T/r$(printf %02d $i)_%02d.jpg"
  i=$((i+1)); shift 2
done
N=$(ls "$T" | wc -l | tr -d ' ')
ffmpeg -v error -y -pattern_type glob -i "$T/r*.jpg" -vf "tile=1x$N" -frames:v 1 -q:v 4 "$O"
rm -rf "$T"
