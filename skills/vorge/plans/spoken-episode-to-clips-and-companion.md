# plan:一集談話節目做成短片、引言卡與整集版

- **標籤**:#plan #speech #audio-only #clips #quote #attribution #subtitles #long-recording #batch #learned
- **使用者可能會這樣講**:「podcast 想做成影片」「只有錄音,可以做什麼」
- **適合**:一集已經錄好的談話節目。只有聲音也能做;有錄影更好。不適合:答應做畫面很豐富的整集版,但手上沒有錄影也沒有圖。
- **順序**(做的先後):
  1. 先看素材有什麼(只有聲音/有錄影/聲音加幾張圖),照這個決定做哪幾種成品。起步的份量:3 到 5 支精華、有金句才加 1 到 3 張引言卡、整集版是選配。
  2. 聽寫並分講者,核對誰是誰;挑精華與金句;要做整集版就同時標出換話題的地方。
  3. 每一種成品定畫面:有錄影的用講者畫面,只有聲音的用聲波加名條,金句用引言卡。
  4. 先做每支都要的(字幕、乾淨的聲音、名條、引言卡的模板),用最重要的那一支做樣本給使用者看;主題配圖是選配,排最後。
  5. 排時間:短片開頭就是鉤子、字幕馬上開始、看得出誰在講;引言卡講完還要停到讀得完;整集版只用章節卡加一套重複的畫面。
  6. 算畫面的先後:精華短片 → 引言片 → 整集版(最值得發的先出來)。
  7. 交的時候:每支都指回整集;發布的先後照強弱(最強的當預告、再來是心得、再來是金句與來賓、其餘殿後);每個平台的說明文字分開寫。
- **用到的成員**:source `spoken-episode-video-if-exists-else-audio`;combination `audiogram-waveform-speaker-captions`、`speaker-clip-with-hook-line-and-captions`(有錄影時)、現有的 `quote-card-on-paper`、`full-episode-companion-light-touch`;element `speaker-name-card`、`hook-line-on-first-frame`、現有的 `subtitles-burned-in`;開場 `open-on-the-point-no-intro`、結尾 `end-when-the-point-lands`;對時 `clip-clock-starts-at-clip-in-point`、引言卡用 `text-stays-by-character-count`;sound `speech-taken-from-the-footage`、`batch-is-one-series`;檢查 `speaker-attribution-matches-transcript`、`standalone-test-per-clip`、`hook-within-first-seconds`、`batch-is-one-series`、`every-output-probed-separately`。
- **content 要有的清單**:`highlights`(每支:起訖、鉤子、講者)、`quotes`(那句話、誰說的)、`chapters`(名字、起點)、`companion`(要不要整集版)、講者名單、節目名與集名。
- **這份 plan 寫不進現有格式的地方**:
  - `timing` 只能寫一條,但引言卡要另一條(講完還要停);整集版是橫的、短片是直的,`frame` 也只能寫一組。這裡寫的是短片的。
  - 響度、像素、每秒格數是 Vorge 的慣用值,來源沒有給。
  - `has-video` 這個形狀是整集的屬性,不是每個 shot 的;現有的 `by_shape` 是照 shot 分。
- **跟 Vorge 定過的事**:上面寫到「先給使用者看、他同意了才往下做」的地方是來源的做法(它每個階段都停下來等人點頭)。Vorge 的做法相反,以 Vorge 的為準:有根據就直接做,工具怎麼選不問使用者;只有一定要他本人明講的事(例如用誰的聲音)才停下來問。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。來源自己把這條流程標成還在試。
- 資料:`spoken-episode-to-clips-and-companion.json`。
