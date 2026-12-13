# 畫出來的終端機:指令打出來、輸出捲上去、做完跳膠囊

- **標籤**:#terminal #cli #commands #install #typing #itemshow #pill #drawn #synthetic #learned
- **使用者可能會這樣講**:「三個指令裝好」「示範怎麼設定」
- **樣子**:一個終端機視窗佔畫面的主要位置。旁白講到一個指令,它開始一個字一個字打出來;按下去之後輸出一行行捲上來;這一步成功,角落跳一個小膠囊寫著完成了什麼。下面是字幕。
- **組成**:screen = 終端機視窗區 + 字幕區;element = 完成的膠囊、字幕;motion = Vorge 現有的 `typed-char-by-char-reply-fades-in`;source = `terminal-drawn-not-recorded`。
- **定義**:
  1. 每個指令在旁白講到它的那個時間點開始打。
  2. 指令平均分布在整個場景裡;不會前面打完、後面畫面不動到場景結束。
  3. 沒有框、箭頭、推近。
  來源寫的值,Vorge 沒驗過。
- **參數**:content 給步驟清單(指令、輸出、停頓、膠囊的字)與旁白;theme 給顏色與字型。
- **做法**:照 `plans/timing/each-command-typed-at-its-narration-cue.md` 排時間,算圖之前先驗。
- **檢查**:每個指令抽「旁白講到它」那一格,游標正在打那個指令;場景最後三分之一裡至少還有一個步驟。
- **弱點**:輸出是寫的,要跟真的對過。
- **成色**:學過(一套開源的 AI 做片流程;沒做過)。
