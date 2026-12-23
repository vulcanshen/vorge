# 配樂:用一份錄音,照片長一份接一份排

- **標籤**:#music #recording #real-instruments #loop #ducking #under-narration #made
- **使用者可能會這樣講**:「用真的樂器」「配樂聽起來像電子音樂」「用這首錄好的當配樂」「配樂不要跟著加速」
- **樣子**(聽到的):從頭到尾是同一份錄音,一輪接一輪,接點聽不出來;拍子跟用料寫的一樣,片子加速了配樂也沒跟著變快;有人講話時配樂退後。
- **差別**:跟 `computed-score-under-narration` 比,這一份不合成聲音,照一份現成的錄音排;聲音是真樂器的,但段落不會跟畫面對齊。
- **適合**:要真樂器音色的片;配方已經定好一份配樂、每支片都用同一份的。
- **不適合**:要配樂的段落跟著畫面變化走的片(錄音不會跟著時間表變)。
- **定義**(2026-12-23,一支使用者接受的片實際做出來的值):
  1. 配樂的來源是 theme 的 `audio.music.recording`(相對於配方資料夾的路徑)。錄音的頭尾要接得起來,一份接一份排到成品長度,不交叉淡化;取樣率不同只轉取樣率,不做別的處理。
  2. 配樂那一軌的長度等於成品長度(差不超過 1 格)。
  3. 配樂不經過任何變速:plan 有 `delivery_speed` 時,配樂在加速之後才排上去。成品裡聽到的拍子就是 theme 的 `audio.music.bpm`。
  4. 配樂從第 0 格淡入 `audio.music.fade_in_seconds`,在最後 `audio.music.fade_out_frames` 格跟畫面一起淡出;兩個都是原速的值,換到成品時除以 `delivery_speed`。
  5. 配樂整軌的響度比(加速後的)旁白整軌低 `audio.music.below_narration_db`;旁白出聲時再用 `audio.music.duck` 壓低,觸發只用旁白那一軌,不含提示音。
  6. 驗收:每段旁白期間,配樂比旁白低至少 `audio.music.below_narration_db`。那一支要求 15 dB,量到 19.6 到 23.6 dB。
- **參數**:theme 給錄音、拍子、比旁白低多少、壓低的參數、淡入淡出;plan 給響度與 `delivery_speed`。
- **做法**:`tools/finish/music.py`(用法與順序見 `tools/finish/README.md`;流程見 build.md 5b 第 2b 步)。那一支:旁白在原速混,提示音在原速比旁白低 11.4 dB 混進去,整支加速 1.25 倍之後才排配樂。
- **檢查**:`music.py` 印出的配樂軌長度、處理清單(沒有變速)、每段旁白期間配樂比旁白低多少;收工清單第 5b 項。
- **弱點**:錄音的段落不會對上畫面的段落;一份錄音聽很多輪,長片會聽出重複。那支片的錄音是真吉他,餘韻長,配樂比之前程式合成的撥弦近了約 4 dB,所以壓低以後的距離要量,不能照舊值猜。
- **成色**:做過 1 支(使用者接受;那一步是做片的一方自己接的)。`music.py` 用合成的測試片跑過,沒有拿真的片子跑過。
- **搭**:`speech-on-top-music-well-below`、`computed-score-under-narration`、`one-tempo-one-palette-to-the-end`。
