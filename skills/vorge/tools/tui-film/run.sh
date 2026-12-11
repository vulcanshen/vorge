#!/bin/sh
# A whole film from its cues, in order. Run from the film's folder (film.json, cues, handoff.json):
#   VERSION=vN sh <this folder>/run.sh [narration ids to make again, e.g. 1-5 2-1]   (no ids: keep every line that exists)
#   VERSION=vN sh <this folder>/run.sh --picture     only from the page on (post.py build to the end), the take kept
# Stops at the first step that fails, and when VERSION is not given. Writes only under work/ and out/; the user's own
# files named in film.json guard are hashed before and after.
set -e
set -o pipefail 2>/dev/null || true
A="$(cd "$(dirname "$0")" && pwd)"
[ -n "$VERSION" ] || { echo "VERSION is not set: run with VERSION=vN"; exit 1; }
PY="${VORGE_PY:?VORGE_PY is not set}"
TTSPY="${VORGE_TTS_PY:?VORGE_TTS_PY is not set}"
eval "$($PY -I "$A/cfg.py" env)"  # VORGE_* with their defaults, and the film's name
HF="$VORGE_HYPERFRAMES"
V="$VERSION"
N="$VORGE_FILM_NAME"
# the fonts the look names must be installed: the recording and the page take them by name and would quietly use
# another one
$PY -I "$A/cfg.py" fonts $1
before=$($PY -I "$A/cfg.py" guard)

if [ "$1" != "--picture" ]; then
  $PY -I "$A/film.py" tts
  if [ $# -gt 0 ]; then
    NARRATE=$($PY -I "$A/cfg.py" narrate)
    [ -n "$NARRATE" ] || { echo "no narrator: handoff.json spec.narrate, or VORGE_NARRATE"; exit 1; }
    sh "$NARRATE" work/tts "$@"
  fi
  $PY -I "$A/film.py" plan
  $PY -I "$A/film.py" script
  vhs work/take.tape > work/take/vhs.log 2>&1
  $PY -I "$A/film.py" measure | sed -n "1p;/NOT/p"
  $PY -I "$A/film.py" retime | grep -v "^ *[0-9.]*  plan "
  $PY -I "$A/film.py" timeline
  $PY -I "$A/layout.py" replay
  $PY -I "$A/post.py" grid
  $PY -I "$A/cards.py" work/take/take.mp4 10 > /dev/null
fi
$PY -I "$A/post.py" build
(cd work/hf-draft && $HF render -o "../../out/$N-draft-$V-picture.mp4" 2>&1 | grep -E "MB ·|rror" || true)
$TTSPY -I "$A/mix.py" "out/$N-draft-$V-picture.mp4" "out/$N-draft-$V.mp4" | sed -n "1p;/^accents/,\$p"
$PY -I "$A/upload.py"
$PY -I "$A/post.py" check > work/check/zoom.txt
$PY -I "$A/post.py" report > /dev/null
after=$($PY -I "$A/cfg.py" guard)
[ "$before" = "$after" ] && echo "the user's files in film.json guard are unchanged" || { echo "A GUARDED FILE CHANGED"; echo "$before"; echo "$after"; exit 1; }
tmux -L "vorge-$N-layout" ls > /dev/null 2>&1 && { echo "the layout tmux is still running"; exit 1; } || echo "the layout tmux is closed"
$PY -I "$A/realdata.py" "$(hostname -s)" "$(id -un)"
