# 譯本:畫面與聲音照原片,只換一份字幕

- **標籤**:#translation #multi-language #subtitles #existing-recording #footage #learned
- **使用者可能會這樣講**:「加英文字幕就好」「聲音不用換」
- **樣子**:跟原片一模一樣,下面的字幕是另一種語言。原片畫面上寫死的字照 `on-screen-text-inventory-before-dub` 的清單處理。
- **組成**:source = `finished-film-in-another-language`;element = 那個語言的字幕(現有的 `subtitles-burned-in` 或 `separate-subtitle-file-word-timed`)、`on-screen-text-inventory-before-dub`;sound = 原片的聲音。
- **定義**(來源沒有給數值,以下是它寫明一定要成立的事):
  1. 每種語言一份字幕,時間照原片的人聲。
  2. 譯文換行之後每一條還放得下(翻完長度會變,要重排、重查)。
  3. 檔名看得出語言(含地區)與做法是「只有字幕」。
  4. 這一種每個語言都先做:它也是配音做不出來時的退路。
- **參數**:content 給譯稿;plan 給字幕是畫上去還是另附檔。
- **檢查**:`checks/subtitle-lines-and-reading-speed.md`、`checks/locale-and-mode-in-every-filename.md`。
- **弱點**:原片本來就有燒進去的字幕時,新字幕會跟它疊在一起,要先蓋掉。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。
