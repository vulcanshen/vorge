# plan 與 content:格式

Vorge 對外只做兩件事:**產出 plan**(跟使用者或配方談出來)、**實現 plan**(把它做成片)。這個檔定義兩份資料長什麼樣。

- **plan**(可以重複用):這一種片怎麼組。不含任何一支片自己的字。
- **content**(每支片一份):這支片要講什麼。不含怎麼呈現。
- **theme**(配方一份):用料。格式見 `themes/neutral.json`。

三份分開,是為了同一份 plan 換一份 content 就是下一支片,換一份 theme 就是另一個配方的片。

**theme 的鍵**:`themes/neutral.json` 裡的鍵一個都不能少。配方可以多加自己的鍵,Vorge 不認得的不讀、也不會弄掉。錄影的頁面大小、放大倍率不是用料,放配方自己的鍵或備忘,Vorge 不從 theme 讀它。

**聲音的用料 `audio`**(2026-12-23 定):沒寫的鍵、或整組沒寫,都用 `neutral.json` 的值。時間都講原速,有 `delivery_speed` 時由工具換算。

| 鍵 | 意思 | 預設 | 誰讀 |
|---|---|---|---|
| `narration.line_mean_db` | 每句旁白調到的平均音量(dB) | −21 | `screen-film/mix.py` 的 `--voice-db` |
| `narration.line_gain_limit_db` | 為了調到那個音量,一句最多加減多少 | 8 | `mix.py`(寫死 8) |
| `cues.below_narration_db` | 提示音比旁白低多少(dB),在原速那一版混 | 11.4 | `mix.py` 的 `--music-db`(給的是提示音軌時) |
| `music.recording` | 配樂錄音的路徑,相對於配方資料夾。有它就不合成配樂 | 不給 | `finish/music.py` 的 `--music` |
| `music.bpm` | **成品裡聽到的**拍子(有 `delivery_speed` 也一樣) | 不給 | 合成配樂的程式;用錄音時只是說明 |
| `music.below_narration_db` | 配樂整軌比旁白整軌低多少,也是驗收下限:每段旁白期間,配樂至少比旁白低這麼多 | 15 | `finish/music.py` |
| `music.duck.threshold`、`ratio`、`attack_ms`、`release_ms` | 旁白出聲時壓低配樂的壓縮參數;觸發只用旁白那一軌,不含提示音 | 0.03、5、40、700 | `finish/music.py` |
| `music.intro_only_seconds` | 片頭只有配樂的秒數(第一句旁白從這裡開始) | 0 | 排時間表的人 |
| `music.fade_in_seconds` | 配樂從第 0 格淡入的秒數 | 0.6 | `finish/music.py` |
| `music.fade_out_frames` | 配樂在最後幾格跟畫面一起淡出 | 45 | `finish/music.py` |

配方可以在 `audio` 底下多放給人看的鍵(這份錄音照什麼曲子、調、和弦、編法、音色做的,使用者否決過的聲音,提示音的描述),Vorge 不讀。預設值來自一支使用者接受的片(加速 1.25 倍、配樂是真樂器的錄音)。

## plan.json

```
{ "name": "sectioned-feature-walkthrough",
  "for": "這份 plan 適合什麼(一句,給業務員介紹用)",
  "theme": "neutral",                         // 或配方自己那一份的絕對路徑
  "formula": "這份 plan 屬於哪一份配方:formula.json 的絕對路徑",   // 沒有配方的(直接來的使用者、只做一支)不用寫
  "frame": { "width": 1920, "height": 1080, "fps": 30 },
  "timing": "narration-leads",               // plans/timing/ 裡的一條:時間跟著誰走
  "sound": { "narration": "sounds 裡的一種", "music": "…", "cues": "…", "loudness": { "lufs": -16, "true_peak": -1.5 } },
  "subtitles": "subtitles-burned-in",
  "transitions": { "default": "gentle-crossfade", "card-to-card": "…" },
  "beats": [                                   // 照順序;一個 beat 是片子裡的一個位置
    { "beat": "title",   "combination": "title-card-open" },
    { "beat": "compare", "combination": "before-now-two-line-card", "each": "compare" },
    { "beat": "outline", "combination": "outline-list-of-sections", "when": "sections > 1" },
    { "each": "sections", "beats": [
        { "beat": "section-open",  "combination": "full-page-chapter-card" },
        { "each": "items", "beats": [ { "beat": "show", "each": "shots", "combination": "product-footage-with-corner-progress",
            "by_shape": { "two-panes": "two-terminals-side-by-side", "diagram": "one-cutaway-diagram-all-film" } } ] },
        { "beat": "section-recap", "combination": "items-per-section-with-section-recap" } ] },
    { "beat": "recap", "combination": "recap-list-one-row-per-section", "each": "sections" },
    { "beat": "end",   "combination": "end-card-with-credits" } ] }
```

規則:
- `combination`、`transitions`、`timing`、`sound`、`subtitles` 的值都是成員檔的檔名。**plan 裡不出現機器的名字、不出現顏色與字級、不出現這支片的字。**
- `each`:這個位置照 content 的那一個清單重複;`when`:條件不成立就跳過。
- 配方要覆寫某個成員的參數(只限那個成員檔「參數」一節列出來的),寫在 beat 上的 `"with": { … }`。
- **`delivery_speed`(plan 頂層,可不寫,預設 1)**:成品整支的播放速度,例如 `1.25`。寫了它,**交出去的只有加速後那一份**。plan 的 `limits`、每秒幾個字、成員檔裡的秒數都仍然講原速;做法與哪一項在哪一份量,見 build.md「5b. 整支加速」。跟「快轉」是兩回事:快轉是片中某一段錄影比旁白快,整支加速是最後一步、聲音也一起。**配樂例外**:配樂在加速之後才排上去,聲音不經過任何變速(用料的 `bpm` 就是成品裡聽到的拍子)。
- `by_shape`:同一個位置,畫面的形狀不同時換哪個 combination。**每個 shot 是哪種形狀由做片的一方定**(寫 content 的 shots 時定:有 `panes` 就是 `two-panes`,`shape` 寫 `diagram` 就是流程圖,其餘用預設),不問使用者,配方的 plan 也不用每個 shot 寫死。
- `formula`:這份 plan 屬於哪一份配方(下面「配方」一節)。Vorge 開工前讀配方的 `spec`(哪些事已經定了、界線)與 `rules`,錄影前讀 `memo`。配方的檔 Vorge 不改。**舊寫法**(2026-12-13 以前):plan 上直接寫 `"brand": { "name", "spec", "rules", "recording_notes" }`,四個都是絕對路徑;還讀得到,意思一樣,新的不要這樣寫。
- **用誰的聲音不寫在 plan。** plan 的 `sound.narration` 只寫預設的做法;這支片實際用誰的聲音、他的同意,寫在 content 的 `narration`(每支片問,上一支的同意不延伸)。
- plan 用到的每個成員都要有「定義」那一節;沒有的,產出 plan 的時候就要補(見 `members.md`)。

## 配方(formula)

**配方 + content = 一支片。** 配方是某一種片固定的做法:一個資料夾,裡面有 plan(可以好幾份)、theme、`spec`、`rules`、備忘,加一份清單 `formula.json`。一個使用者、一個 harness 可以有很多份。建立與修改用 `/vorge:formula`。

```
{ "name": "feature-update",
  "for": "這份配方做的是哪一種片(一句)",
  "vorge": "0.2.0",                            // 寫這份配方時對的 Vorge 版本(可不寫)
  "theme": "theme.json",
  "plans": { "feature-film": "plans/feature-film.json" },
  "spec": "spec.md",                           // 哪些事已經定了不用每支片問、界線(可不寫)
  "rules": "rules.md",                         // 製作規範:順序、門檻、收工清單、數值(可不寫)
  "memo": { "產品名": "memo-產品名.md" } }   // 可不寫
```

- 路徑都相對於 `formula.json` 所在的資料夾。
- `vorge`(可不寫;2026-12-13 加):這份配方用到哪一版 Vorge 才有的東西,寫一個版本號,不寫範圍。**Vorge 讀到配方時,拿它跟自己的版本比**(plugin 的 `.claude-plugin/plugin.json` 的 `version`):裝著的比它舊,先告訴使用者「這份配方要 Vorge x.y.z,現在裝的是 a.b.c,請先更新」,不往下做;一樣或比它新就照做。沒寫就不比。
- 配方可以在 `formula.json` 多加自己的鍵,Vorge 不認得的不讀、不報錯、也不會弄掉(沒有工具讀這個檔,是照這份說明讀的)。
- 沒寫的那幾樣用 Vorge 的預設:theme 用 `neutral`,`spec` 沒有就每支片照 guard.md 問,`rules` 沒有就用 build.md 與成員檔的數值。
- `memo`(備忘;2026-12-13 以前叫 `recording_notes`「備忘」,舊鍵名與舊檔名都還讀)是錄影前要知道的事。配方裡的是**產品通用**的那一份(每支片都會遇到的事)。**這一支片自己的**(哪個環境、哪一版、頁面大小、這支片的登入與入鏡)不在配方裡:放片子的資料夾、跟 `plan.json` 同一層,檔名固定 `memo.md`;有這個檔 Vorge 錄影前就讀,不用誰另外交代。plan 不指它,因為 plan 是配方的、很多支片共用。
- 放哪裡:使用者自己的在 `~/.vorge/formulas/<名字>/`,只給一個專案用的在 `<專案>/.vorge/formulas/<名字>/`,harness 的放它自己那邊。
- 以前這一包叫「品牌」(欄位 `brand`)。2026-12-13 改名:同一個人會有好幾份,叫品牌不對。

## content.json

```
{ "status": "seed 或 ready",                 // seed:只有問得到的部分(片名、幾段、幾件事),旁白與 shots 還沒談;ready:可以直接做
  "narration": { "use": "sounds 裡的一種", "who": "誰的聲音", "consent": "他這支片明講的原話與日期;配方的規定寫明用誰的聲音時,填規格的哪一節與他對那條規格講的原話、日期", "reference": "參考錄音的路徑" },   // 沒寫就用粗略預覽的暫時聲音,做真的旁白之前問
  "title": "片名", "kicker": "片頭卡上面那行小字",
  "compare": [ { "label": "", "before": "", "now": "", "say_before": "", "say_now": "" } ],
  "outline_say": "列出有哪幾段時念的那一句",
  "sections": [ { "name": "這一段的名字", "say": "段名卡念的", "recap_say": "這一段回顧念的", "film_recap_say": "全片回顧念到這一段時念的",
      "items": [ { "name": "要說明的一件事",
          "shots": [ { "source": "terminal", "what": "畫面上是什麼(一句)", "say": "旁白,也是字幕", "panes": ["左", "右"], "shape": "diagram(可不寫)", "expect": { "do": "", "see": "" }, "anchors": [ { "word": "旁白裡的詞", "mark": "錄影紀錄裡的標記", "until": "框留到哪個詞念完(可不寫)", "stays": false } ] } ] } ] } ],
  "end_lines": ["片尾卡的小字"], "footer": "回顧卡最下面那一行",
  "sources": { "terminal": "終端機(實際錄影)", "browser": "瀏覽器(實際錄影)", "drawn": "動畫(畫出來的)" },
  "voice": "粗略預覽用的系統語音(可不寫)" }
```

規則:
- `status` 有三種:`seed`(旁白與 shots 還沒談)、`draft`(旁白與 shots 都寫好了,例如從上一版搬來,但使用者還沒確認過文字:2026-12-12 起不停下來等確認:直接做成成品,交片時列出替他定的文字)、`ready`(可以直接做)。
- **每個 shot 要有 `id`**(一支片裡不重複,例:`s2-3`):標記表、錄影腳本、收工檢查都用它指到那個 shot。
- **`anchors` 的 `mark` 寫什麼,看畫面怎麼來**:錄瀏覽器的,是錄影紀錄裡那個標記的名字;錄終端機的,是「某一步的輸出出現的那一刻」,名字自己取,在錄影的步驟表裡對到那一步;畫出來的圖(`shape` 是 `diagram`),是圖上那個東西的名字(方塊或箭頭)。
- `status` 是 `seed` 的 content 不能直接做:Vorge 接著跟使用者談出每個 shot 與旁白,談完才改成 `ready`。
- content 只有字與「錄哪一段」,沒有秒數。秒數由 plan 的 `timing` 與旁白實際的長度算出來。
- `anchors`:畫面上的哪個東西要對到旁白的哪個詞。要畫框的詞不要放在句首,離這一句開頭至少 0.6 秒(`plans/timing/footage-waits-for-anchor-words` 第 6b 條)。這是「框什麼時候出現」唯一的來源;沒寫的框不會出現。
- anchor 還可以寫(錄瀏覽器的;`tools/schedule/` 照它排):`until` 框要留到另一個詞念完(框住兩列,旁白要說完「各一筆」);`stays: true` 下一次點擊不會讓框住的東西消失(列表多出來的一列),不寫就當作會被點掉;`gone_after` 框住的東西標記後幾秒自己消失;`shows` 畫面上的字跟旁白沒有共同的字、但看過確定沒框錯時,寫畫面上是什麼。
- `expect`(shot 上,可不寫):`{ "do": "畫面上做了什麼", "see": "做完會看到什麼" }`。稿上主張「做了這個會看到那個」時寫它;試錄時照它核對(build.md 第 2a 節),看到的不一樣就改稿。Vorge 不規定哪些 shot 一定要寫;「每個列出來的項目都要有一個」這類要求是配方的規範,寫在 配方的 `rules`,由配方的關卡去查。
- **有終端機輸入的 shot**:要寫 `"diagram": "<tools/mechanism/ 的 spec 檔>"`(圖在上、終端機在下,每打一個指令圖演一次;形狀名 `terminal-with-diagram`,成員 `combinations/diagram-above-terminal-acts-each-command`),或 `"no_diagram": "<為什麼不適用>"`。兩個一定要有一個(使用者定的標準,2026-12-12)。這種圖的步驟寫 `at` 與 `frames`(跟錄影的格走),不寫 `word`。
- `shape` 是 `mechanism` 的 shot(把狀態變化演出來,`combinations/state-changes-acted-on-one-stage`):另外有一份 `tools/mechanism/` 的 spec,每一步寫 `shot` 與 `word`;這種 shot 的 `anchors` 不必再寫一次。
- 配方的主人、產品的私事(帳號、哪些畫面不能入鏡、怎麼登入)不在這兩份裡,在配方自己的備忘。

## 誰拿什麼

- 直接來的使用者:Vorge 跟他談出 plan 與 content,兩份都存在他專案的 `.vorge/<片名>/`。
- 配方的主人(別的 harness):拿著自己的 theme、自己的 plan(可以很多份)、產品的備忘。要做新片時只要給 content(或跟使用者問出 content),連同 plan 交給 Vorge。第一次來、還沒有 plan 的,先跟 Vorge 談出一份。
- 回頭客:手上有 plan 與 content 的,直接實現。

## 現在做得到哪

- `tools/preview/` 吃 plan + content,出粗略預覽(草圖、系統的聲音)。這一步是完整的。
- 出成品:終端機工具那一種有跑到底的程式(`tools/tui-film/`,它用自己的設定檔,還沒改成吃 plan);螢幕錄影那一種只有零件(`tools/record/`、`tools/screen-film/`),組起來的那一段還要照 `build.md` 寫。

## 學來的 plan 用到、格式還沒正式收的

`plans/` 裡除了 `sectioned-feature-walkthrough`,其餘十二份是學來的,沒做過。它們用到下面這些,**預覽工具還不認得**;第一次用哪一份,先把它用到的補進上面的格式與 `tools/preview/`。

- **content 的清單**(`each` 指到的):`slots`、`cards`、`proofs`、`build_shots`、`clips`、`highlights`、`quotes`、`chapters`、`segments`、`locales`。每份 plan 的 .md 寫了它要的清單裡每一筆有哪些欄位。
- **`by_shape` 的形狀**:`number`、`numbers`、`chart`、`compare`、`comparison`、`code`、`picture`、`drawn`、`analogy`、`statement`、`transformation`、`showcase`、`terminal-scripted`;以及三個其實不是畫面形狀、是整支片的情況的:`has-video`/`no-footage`、`dubbed`、`no-presenter`。後面這三個之後要換成 `when`。
- **一份 plan 出很多支、或好幾種畫面比例**:`frame` 現在只有一組,做這種片之前要先定怎麼寫。
- **theme 多帶的鍵**:學來的五套 theme 把圖表色(有順序)、每種卡停幾秒、轉場准用哪幾種與多長、字重、大數字的倍數、配樂音量放在 `extra`。`neutral.json` 還沒有這些;最先該補的是圖表色與每種卡停幾秒。
- **響度**:多一條「分章量,章與章差不到 2 LU」,以及一批多支時彼此也要比。
- **`null`**:學來的 plan,聲音與字幕量不到的欄位寫 `null`。用這份 plan 之前先定成一個成員。
- 其中六份 plan 另外用到的 content 清單:`boards`、`pills`、`cards`、`recap_rows`、`problem_cards`、`chapters`;形狀:`stack`、`cutaway`、`quote`、`page`、`terminal`、`line`。
