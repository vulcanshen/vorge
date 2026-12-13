# plan:一支做好的片出別的語言

- **標籤**:#plan #translation #multi-language #dub #subtitles #existing-recording #footage #learned
- **使用者可能會這樣講**:「這支片要出英文版」「幫我配成日文」
- **適合**:原片已經定稿,畫面不重做。不適合:原片還會改(每改一次,每種語言都要跟著重做)。
- **順序**(做的先後):
  1. 定範圍:原文是什麼語言、要哪幾種語言(含地區)、每種語言要哪一種做法(只有字幕/換聲音/換聲音加對嘴/部分蓋掉)、誰審譯文、有沒有不能翻的詞、要不要法務看。「翻譯」不等於「配音」,先問清楚。
  2. 原文逐字稿先弄對(人名、術語、誰講的、數字、片尾那句話)→ 每種語言一份可以審的譯稿 → 審。同時估每種語言會多長。
  3. 逐段定做法,標出會放不下的段落與嘴巴特寫的鏡頭;把原片畫面上的字全部列出來、定每一處怎麼處理。
  4. 每種語言先出字幕(它也是退路)→ 拿最重要的一場做一小段配音給使用者聽 → 他點頭才整批配 → 對嘴最後、只做標了要做的。
  5. 排時間:照原片的順序與時間,放不下的才延長、壓短或蓋掉,每一處都記;每種語言各一份時間表。
  6. 一種語言一組成品,各自算、各自驗(聽得懂、字幕放得下、時間沒有明顯漂掉、檔名標得清楚)。
  7. 一種語言一包交出去:影片、字幕檔、審過的譯稿、已知問題的備註。
- **用到的成員**:source `finished-film-in-another-language`;combination `original-picture-new-subtitles`、`original-picture-dubbed-voice`、`cover-shot-over-visible-mouth`;element `on-screen-text-inventory-before-dub`、現有的 `subtitles-burned-in` 或 `separate-subtitle-file-word-timed`;對時 `dub-follows-original-cut-adjust-where-long`;sound `dubbed-voice-per-language`、`stock-synth-voice-audition`;譯文怎麼翻用現有的 `extra-language-meaning-first-back-translated`;檢查 `protected-terms-unchanged`、`on-screen-text-inventory-before-dub`、`dub-length-drift-per-segment`、`subtitle-lines-and-reading-speed`、`locale-and-mode-in-every-filename`、`every-output-probed-separately`。
- **content 要有的清單**:`locales`(每種語言:代碼、做法、聲音、審稿的人)、`segments`(原片的每一段:起訖、原文、各語言的譯文、形狀是不是嘴巴特寫)、專有名詞表、畫面上的字的清單。
- **這份 plan 寫不進現有格式的地方**:
  - 每種語言的做法不同(有的只要字幕、有的要配音):這裡用 `by_shape` 的 `dubbed` 表示,但它其實是語言的屬性,不是 shot 的形狀。
  - `frame` 應該跟原片一樣,這裡填的是 Vorge 的慣用值;響度也是 Vorge 的預設,來源沒有給。
  - 換場寫的是佔位:譯本不加新的換場,照原片。
- **跟 Vorge 定過的事**:上面寫到「先給使用者看、他同意了才往下做」的地方是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源自己把這條流程標成還在試;它給這一條的預算與時間上限比另外兩條高,理由是語言一多就貴。
- 資料:`localized-versions-of-finished-film.json`。
