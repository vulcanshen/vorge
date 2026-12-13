# plan:靠氣氛的短片,鋪陳到揭曉再落地

- **標籤**:#plan #footage #no-narration #music-led #arc #reveal #learned
- **使用者可能會這樣講**:「做一支有電影感的預告」「不要解說,要有感覺」
- **適合**:使用者有素材(影片、照片)、想要的是情緒而不是說明。只是「想要看起來有電影感」、內容其實是操作示範或解說的,不用這一份。
- **順序**:勾住的第一個畫面 →(片名卡,有才放)→ 一個一個往上疊的畫面 →(片子長時中間一個轉折)→ 揭曉的畫面 → 落地的畫面 →(一句收尾的大字,有才放)。走法見 `hook-escalate-reveal-land`。
- **用到的成員**:
  - 新寫的:`one-clip-full-frame-trimmed-to-the-moment`、`music-bed-with-one-silence`、`cuts-land-on-music-downbeats`、`fade-through-black-at-major-break`、`gentle-crossfade`、`hook-escalate-reveal-land`;要補鏡頭時 `generated-shot-five-aspect-brief`;畫布與調色 `one-canvas-with-wide-bars`、`footage-colour-look-by-content`。
  - Vorge 現有的:`title-card-open`、`hold-on-one-big-line`、`hard-cut-on-the-beat`、`no-narration-only-picture-text-music`。
- **開工前先定的三件事**(來源在最前面就問):
  1. 素材的實況:只有影片、影片加照片、以照片為主、要生成的鏡頭來補、還是混著剪。沒有的東西不假設有。
  2. 這支片是不是「一定要會動」(見 checks 的 `promised-motion-not-swapped-for-stills`)。
  3. 配樂從哪來:使用者自己的、免費有授權的、自己帶一條、生成的、或不要。在使用者同意整個方向之前就要講清楚。
- **這一種片特有的規則**:
  - 換場只從很小的一組裡挑:硬切、淡到黑、慢的疊化、很克制的推近。不是每一拍都要一個花的換場。
  - 有自己的素材時素材是主角;生成的鏡頭與字卡只用來接轉場、強調、補沒拍到的。
  - 黑邊、每秒 24 格、很重的調色,只在對片子有幫助時才用。
  - 聲音要有大有小:有安靜的地方、有重的地方、對白聽得清楚;不把整支壓成一樣大聲。
  - 交片時分清楚主版本與衍生的(前導、社群用的短版、封面的那一格),各自標明用途。
- **檢查**:`holds-sum-within-ten-percent`、`transition-kinds-few-and-meaningful`、`promised-motion-not-swapped-for-stills`、`first-last-frame-and-silence-window`;出片後另外看三格:開場那一格、揭曉那一拍、最後落地那一格。
- **跟 Vorge 定過的事**:
  - 來源要稿子記下配樂在哪裡轉。Vorge 的配樂是一套聲音走到底,揭曉(高潮)之後只收、不加新的聲音;兩邊不合時以 Vorge 的為準。
  - 來源每個階段都停下來等使用者點頭。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者。收工檢查只查有門檻的;上面「另外看」的那幾項沒有門檻,不算收工檢查。
- **這份 plan 要的 content 清單**(Vorge 現在的 content 格式沒有,要用得先補):`build_shots`(往上疊的畫面,一個一筆:用哪一段、從幾秒到幾秒)、`title`、`midpoint`、`end_line`。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源沒有給這一種片每個位置的秒數;音量的目標值也沒給,所以這份 plan 沒有寫 loudness。`frame` 的每秒 30 格是 Vorge 的慣用值;來源沒有指定每秒幾格,只說每秒 24 格要對片子有幫助才用。
- 資料:`mood-film-build-reveal-land.json`。
