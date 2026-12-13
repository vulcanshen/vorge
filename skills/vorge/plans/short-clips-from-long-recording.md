# plan:從一支長錄影挑出好幾支短片

- **標籤**:#plan #clips #long-recording #footage #speech #hook #subtitles #batch #learned
- **使用者可能會這樣講**:「這場直播幫我剪幾支短的」「一小時的訪談挑精華」
- **適合**:素材已經存在、有人在講話、內容夠長(15 分鐘以上)。不適合:要重新寫稿、重新錄的片。
- **順序**(做的先後,不是片子裡的先後;每支短片自己只有一個位置):
  1. 定這一批:素材是哪一種、為了什麼、要幾支(照素材長度的範圍)、哪些平台與比例、什麼叫好。先講清楚哪些段落裁不成直的。
  2. 整支聽寫 → 列候選、給分 → 過「單獨看得懂」→ 挑最少的一組,位置、講者、類型錯開。
  3. 每支定畫面比例與第一格;整批定同一組區域。
  4. 先出共用的那一套(字幕樣式、鉤子字、人名條、標誌),用最重要的一支做樣本給使用者看;再出每支自己的字幕(時間從自己的起點算)、整批拉齊聲音。
  5. 先定整批的剪接模板,再逐支套:開頭 2 到 3 秒、頭尾乾淨。
  6. 一個成品一個工作,各自算、各自驗;一個失敗不擋其他。
  7. 交的時候照好壞排順序(最強的排第一,不照原片先後),每個平台各一份說明文字;不建議同一天全部放出去。
- **用到的成員**:source `clips-mined-from-long-recording`;screen `short-clip-fixed-zones-across-batch`、`frame-shape-by-what-must-stay-visible`;combination `speaker-clip-with-hook-line-and-captions`;element `hook-line-on-first-frame`、`speaker-name-card`、現有的 `subtitles-burned-in`;開場 `open-on-the-point-no-intro`、結尾 `end-when-the-point-lands`;對時 `clip-clock-starts-at-clip-in-point`;sound `speech-taken-from-the-footage`、`batch-is-one-series`;theme 的做法 `batch-is-one-series`;檢查 `standalone-test-per-clip`、`hook-within-first-seconds`、`clip-boundaries-clean`、`batch-is-one-series`、`every-output-probed-separately`。
- **content 要有的清單**:`clips`(每支:在原片的起訖、鉤子字、講者、類型、五個分數、裁成直的行不行、給哪些平台)。Vorge 現在的 content 格式是「段、事、shot」,沒有這種清單。
- **這份 plan 寫不進現有格式的地方**:
  - 一份 plan 出很多支片、同一支出好幾個比例:現有格式的 `frame` 只有一組,這裡先寫直的;方的、橫的要另一份 plan 或擴充格式。
  - 響度的數字是 Vorge 的預設,來源沒有給;畫面的像素、每秒格數也是 Vorge 的慣用值,來源只寫比例。
  - 換場寫的是現有的 `hard-cut-on-the-beat`,只是佔位:短片內部沒有換場,來源只要求整批的淡入淡出一樣長。
- **跟 Vorge 定過的事**:上面寫到「先給使用者看、他同意了才往下做」的地方是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源自己把這條流程標成還在試。
- 資料:`short-clips-from-long-recording.json`。
