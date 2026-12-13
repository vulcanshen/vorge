# 譯本:畫面照原片,人聲換成另一種語言

- **標籤**:#translation #multi-language #dub #narration #existing-recording #footage #learned
- **使用者可能會這樣講**:「配音成英文」「要聽得到英文的聲音」
- **樣子**:畫面是原片,聲音是另一種語言在講。順序、段落跟原片一樣;譯文比較長的地方,那一格會多停一下,或那一段被稍微縮短。
- **組成**:source = `finished-film-in-another-language`;sound = `dubbed-voice-per-language`;timing = `dub-follows-original-cut-adjust-where-long`;element = 那個語言的字幕、`on-screen-text-inventory-before-dub`;嘴巴對不上的鏡頭換成 `cover-shot-over-visible-mouth`。
- **定義**(來源寫的值,Vorge 沒驗過):
  1. 預設不動原片的順序與主要的時間;只有譯文真的放不下才改,每一處改動都記下來(哪一段、延長、壓短還是蓋掉、多少)。
  2. 事先標出會放不下的段落:講得快的、法律條文密的、多人的、剪得快的、嘴巴特寫的。
  3. 對嘴(把嘴型改成新語言)只用在撐得住的鏡頭:正面、嘴巴清楚。側面、遠景不做。不是每個鏡頭都做。
  4. 片尾請觀眾做的那句話、法律聲明,翻完還是完整的、停得夠久讀得完。
  5. 每種語言的時間表各一份,不混在同一張表裡。
- **參數**:content 給每種語言的譯稿與聲音;plan 用 `by_shape` 把「嘴巴特寫」的鏡頭換成蓋掉的那一種。
- **做法**:先標風險、合成、量每段長度、照對時的規則處理、最後才動到對嘴。
- **檢查**:`checks/dub-length-drift-per-segment.md`;改動的紀錄與成品對得起來;每種語言聽得懂、字幕與配音對得上。
- **弱點**:人對著鏡頭講的片,不對嘴就看得出來;對嘴的品質來源自己也當成有風險、可選的。
- **成色**:學過(一套開源的 AI 做片流程;學過,沒做過)。
