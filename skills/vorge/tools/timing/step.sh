#!/bin/sh
# 跑一步、記下花了多久:印出開始、結束、秒數,並在紀錄檔加一行。估時要的「每一步實際花多久」從這裡來。
#
# 用法:sh step.sh <步驟名稱> <指令> [參數 …]
#   紀錄檔:環境變數 VORGE_TIMING 指的檔案(預設目前資料夾的 timing.tsv)。
#   一行一步,tab 分開:開始(ISO 時間)、結束、秒數、結束碼、步驟名稱、指令。
#   步驟名稱用固定的幾個,才比得起來:record-browser、record-terminal、schedule、render、mix、speed、music、
#   lines、dictate、checklist;別的自己取,但同一件事每次用同一個名字。
# 結束碼照原樣傳回來。
[ $# -ge 2 ] || { sed -n '2,9p' "$0"; exit 64; }
name=$1; shift
log=${VORGE_TIMING:-timing.tsv}
s=$(date +%s); si=$(date +%Y-%m-%dT%H:%M:%S)
echo "[步驟] $name 開始 $si"
"$@"; rc=$?
e=$(date +%s); ei=$(date +%Y-%m-%dT%H:%M:%S)
echo "[步驟] $name 結束 $ei,花 $((e - s)) 秒,結束碼 $rc"
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$si" "$ei" "$((e - s))" "$rc" "$name" "$*" >> "$log"
exit $rc
