#!/bin/sh
# 跑一步、記下花了多久:印出開始、結束、秒數,並在紀錄檔加一行。估時要的「每一步實際花多久」從這裡來。
#
# 用法:sh step.sh <步驟名稱> <指令> [參數 …]
#       sh step.sh mark <步驟名稱> <開始> <結束> [說明]
#   紀錄檔:環境變數 VORGE_TIMING 指的檔案(預設目前資料夾的 timing.tsv)。
#   一行一步,tab 分開:開始(ISO 時間)、結束、秒數、結束碼、步驟名稱、指令。
#   步驟名稱用固定的幾個,才比得起來:record-browser、record-terminal、schedule、render、mix、speed、music、
#   lines、dictate、checklist;別的自己取,但同一件事每次用同一個名字。
#   結束碼照原樣傳回來。
#   mark:不是跑一支指令的時段(等使用者回覆、讀規則、等環境啟動),只記起訖。開始、結束寫 2026-12-23T13:14:00,
#   或當天的 13:14、13:14:05;結束碼那一欄寫 -,最後一欄是說明。不要自己用 printf 寫進紀錄檔。
[ $# -ge 2 ] || { sed -n '2,12p' "$0"; exit 64; }
log=${VORGE_TIMING:-timing.tsv}

if [ "$1" = mark ]; then
  [ $# -ge 4 ] || { echo "用法:sh step.sh mark <步驟名稱> <開始> <結束> [說明]" >&2; exit 64; }
  name=$2; shift 2
  iso() {        # 13:14 → 今天的 2026-12-23T13:14:00
    case $1 in
      ????-??-??T??:??:??) echo "$1" ;;
      ??:??:??) echo "$(date +%Y-%m-%d)T$1" ;;
      ??:??) echo "$(date +%Y-%m-%d)T$1:00" ;;
      *) return 1 ;;
    esac
  }
  sec() {        # GNU date 或 macOS 內建的 date 都可以
    date -d "$1" +%s 2>/dev/null || date -j -f %Y-%m-%dT%H:%M:%S "$1" +%s 2>/dev/null
  }
  si=$(iso "$1") && ei=$(iso "$2") || { echo "時間寫成 2026-12-23T13:14:00、13:14:05 或 13:14;收到:$1 $2" >&2; exit 64; }
  s=$(sec "$si") && e=$(sec "$ei") || { echo "讀不懂時間:$si $ei" >&2; exit 64; }
  [ "$e" -ge "$s" ] || { echo "結束比開始早:$si $ei" >&2; exit 64; }
  shift 2
  echo "[步驟] ${name} ${si} 到 ${ei},花 $((e - s)) 秒(只記起訖)"
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$si" "$ei" "$((e - s))" "-" "$name" "$*" >> "$log"
  exit 0
fi

name=$1; shift
s=$(date +%s); si=$(date +%Y-%m-%dT%H:%M:%S)
echo "[步驟] $name 開始 $si"
"$@"; rc=$?
e=$(date +%s); ei=$(date +%Y-%m-%dT%H:%M:%S)
echo "[步驟] $name 結束 $ei,花 $((e - s)) 秒,結束碼 $rc"
printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$si" "$ei" "$((e - s))" "$rc" "$name" "$*" >> "$log"
exit $rc
