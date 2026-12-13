# 終端機的操作畫面,加下方的鍵帽條、角落的項目、推近與框

- **標籤**:#itemshow #footage #tui #keyboard #where-am-i #focus #progress #made
- **使用者可能會這樣講**:「實際操作給人看,按了什麼鍵要看得到」「現在講到第幾項要一直在畫面上」
- **樣子**:整個畫面是終端機裡的工具在被操作(一鏡到底,真的錄的)。上方一條窄條排著這支片要講的幾項,正在講的那一項展開成膠囊。下方一條排著剛按過的鍵,最新的亮、舊的淡出。旁白講到哪一區,鏡頭推近那一區、其餘變暗,要看的那幾個字畫一個框。一項講完,它的膠囊飛到中間打勾再回角落。
- **組成**:
  - source = `script-records-real-terminal-one-take`
  - element = `numbered-circle-and-capsule`(角落的項目)、`keycap-strip-at-bottom`、`box-around-the-words`、`subtitles-burned-in`
  - motion = `zoom-in-and-dim-the-rest`、`fly-to-center-tick-and-return`
  - 角落那一排從預告飛過來、結尾飛回去,見 `corner-circles-with-preview-and-recap`
- **定義**(管零件加起來的地方;各零件自己的數值在各自的檔):
  1. 同一時間,推近與框指的是同一個地方;框照 `box-around-the-words` 第 2、3 條,在鏡頭到位後才畫、鏡頭移動前收完。
  2. 上方的窄條與下方的鍵帽條不隨鏡頭推近而放大或移動:它們畫在鏡頭之外的那一層。
  3. 字幕在鍵帽條的上方或下方固定一處,整支片不換;兩者不重疊。
  4. 一項做完打勾的那段動作期間,不按鍵、不推近。
  5. 每個鍵排在旁白講到它的那個詞上(`narration-first-picture-waits`);錄完量每個鍵實際的時間,對回時間表。
- **參數**:theme 給顏色、字型、鍵帽與膠囊的大小;plan 給用不用鍵帽條(旁白會講出按哪個鍵時可換 `no-key-marks-narration-says-it`);content 給項目、每句旁白、每個鍵、每個要框的地方。
- **做法**:機器是 `tools/tui-film/`(劇本格式見它的 CUES.md)。做法清單 `docs/playbooks/04-tui-tool-intro-film.md` 第 5、6 節。
- **檢查**:`tools/tui-film/post.py check`(縮小看字)、`stepcheck.py`(一項結束那一下逐格)。
- **弱點**:第 2、3 條的像素值在機器與樣子檔裡,還沒搬進這個檔。產品改了介面要整段重錄。
- **成色**:做過 1 支(改了 14 版,使用者定稿)。這個檔是 2026-12-12 把那支片用的零件寫成一個 combination,條文出自做法清單與機器,沒有另外重量。
