# plan:一拍一個想法的動畫片

- **標籤**:#plan #drawn #motion #diagram #charts #illustration #build-up #narration #music-led #learned
- **使用者可能會這樣講**:「全部用動畫做」「像數學頻道那樣一步一步推」「不要實拍也不要錄螢幕」
- **適合**:畫面主要靠設計出來的動作;一到五分鐘(來源說動畫的畫面密度撐得住比較長的片)。只是在實拍或錄影上面加幾個標的,不用這一份。
- **開工前先定三件事**(來源的做法):
  1. **主要是哪一種動畫**:流程圖式、動態圖形、動態文字、數學圖形、插畫、混合。稿子的寫法跟著變:數學圖形的旁白描述畫面上正在發生的事;圖表的旁白補數字沒說的;插畫的旁白講畫面演不出來的背景;流程圖的旁白陪著圖一層一層加。
  2. **重複用什麼**:反覆出現的圖樣、版面的格線、換場的那幾種、字的層級。每個場景都獨一無二會做不完。
  3. **聲音是哪一種**:旁白帶、字帶、音樂帶。不是旁白帶的要寫明。
- **順序**:片名 →(一拍一個場景,每一拍是五種之一:提出一個東西、演給你看、從一個樣子變成另一個、兩個放一起比、收結論)→ 停在結論上。講難的題目時從最簡單的樣子開始,每一拍加一層。
- **每一拍的時間**:照 `motions/enter-reveal-hold-exit.md` 四段排;旁白照 `timing/leave-a-third-for-the-picture.md` 留空。
- **插畫那一路**(畫面是生出來的圖):每一拍用 `still-picture-with-drift-and-particles`,4 到 7 秒一個場景,配樂照 `music-starts-at-its-loudest-stretch` 從最有力的地方放;這一路可以沒有旁白。
- **用到的成員**:
  - 這一批新寫的:`one-chart-fills-the-card`、`still-picture-with-drift-and-particles`、`enter-reveal-hold-exit`、`slow-camera-move-on-a-still`、`crossfade-between-near-twin-stills`、`particles-over-a-still`、`generated-stills-one-visual-system`;對時 `leave-a-third-for-the-picture`;換場的規則 `transition-kinds-few-and-meaningful`;聲音同講解片那一份。
  - Vorge 現有的:`title-card-open`、`one-board-adds-every-few-seconds`、`one-cutaway-diagram-all-film`、`before-now-two-line-card`、`big-number-card`、`hold-on-one-big-line`、`subtitles-burned-in`、`hard-cut-on-the-beat`、`gentle-crossfade`、`redraw-everything-no-screenshots`。
- **檢查**:`checks/script-length-against-target.md` → `checks/scenes-cover-the-script-and-vary.md` → `checks/one-sample-approved-before-the-rest.md` → `checks/text-sharp-and-holds-survive.md` → `checks/before-render-files-and-lengths.md` → `checks/rendered-file-has-sound-and-every-word.md`。
- **要注意**:`by_shape` 的形狀名是這份 plan 新取的;`loudness` 是 Vorge 的預設;沒有旁白時 `sound.narration` 換成 Vorge 現有的 `no-narration-only-picture-text-music`、字幕拿掉。來源自己標明:用程式畫數學圖形、用生成的影片片段這兩路它還沒做成過;做成過的是插畫那一路、圖表那一路、流程圖加靜態圖那一路。
- **跟 Vorge 定過的事**:檢查裡的 `one-sample-approved-before-the-rest` 是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **成色**:學過(一套開源的 AI 做片流程;沒做過)。
- 資料:`one-idea-per-beat-drawn-motion.json`。
