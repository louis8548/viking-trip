# 《石榴與王冠》：網站連載分頁的維護方式

**正本是 Yi Ru 的 Google 文件《石榴與王冠：西西里歷史連載｜連載全集與劇情設定》**
https://docs.google.com/document/d/1D5RAyP0dOvUSSERXFwTuCbuULcyT4IwTzSqEzCJhJvg
（Google Drive fileId：1D5RAyP0dOvUSSERXFwTuCbuULcyT4IwTzSqEzCJhJvg）

- 2026-12-09 Yi Ru 決定：以這份文件為正本（八季架構）。劇情、人物、季度、集數、標題、伏筆，一律以文件的最新版本為準。
- 連載由 ChatGPT 每晚約 20:00（台灣時間）寫一集，追加到文件的「正式原文、摘要與擴寫存檔」。Claude 不另立主線、不自己補寫文件裡還沒有的集數，只負責把文件裡的集數擴寫成網站版、放進 `sicily/drama.json`，並做劇情檢查。
- 文件若只有摘要、沒有正式原文，note 裡照實說明是依摘要擴寫；兩者都沒有就先不放。
- 網站資料：`sicily/drama.json`（八點檔）、`sicily/stories.json`（歷史故事）。網站：https://louis8548.github.io/viking-trip/sicily/

## 檔期與八季（與文件一致）
2026/12/09–2027/06/28，全劇 202 集，總集號 EP001–EP202，同時保留季內集號 SxxExx（存在 drama.json 的 `code` 欄位，例如 "S01E01"）。

| 季 | arc 欄位 | 集數 | 日期 | 季終 |
|---|---|---|---|---|
| 第一季 神話 | 神話 | EP001–022 | 12/09–12/30 | EP022 |
| 第二季 城邦 | 城邦 | EP023–047 | 12/31–1/24 | EP047 |
| 第三季 戰爭 | 迦太基與羅馬 | EP048–074 | 1/25–2/20 | EP074 |
| 第四季 港口 | 拜占庭與伊斯蘭 | EP075–100 | 2/21–3/18 | EP100 |
| 第五季 王宮 | 諾曼與霍亨斯陶芬 | EP101–125 | 3/19–4/12 | EP125 |
| 第六季 晚禱 | 晚禱與亞拉岡 | EP126–150 | 4/13–5/07 | EP150 |
| 第七季 家書 | 統一與移民 | EP151–174 | 5/08–5/31 | EP174 |
| 第八季 當代 | 當代 | EP175–202 | 6/01–6/28 | EP202 |

文件若調整季度，以文件為準，並同步修改 index.html 的 DRAMA_ARCS／DRAMA_ARC_LABEL。

序章（ep: 0，id prologue-pergusa）：Claude 在 2026-12-09 寫的〈冥王的求婚：恩納湖畔的劫持〉，作為第一季的神話背景保留在網站上，不屬於文件的 202 集。

## 網站版寫法（Yi Ru 指定）
- 風格：《權力遊戲》式政治權謀＋台灣八點檔狗血愛情＋歷史史詩格局。
- 字數（只算正文）：一般 10,000；重要 15,000；重大高潮 20,000；每季大結局 25,000。篇幅重疊取較長級別。文件標了級別就照文件，沒標由 Claude 判斷並記在 tier 欄位。以文件正式原文為基礎擴寫：補場景、心理描寫與史料細節，不改主線、標題、人物關係與伏筆。不准用摘要或重複內容湊字數。
- 欄位：id、ep（總集號數字）、code（SxxExx）、introduced（刊登日）、arc、tier、era、title、recap、body（每元素一段；分場標題用「一、標題」）、next、trip（和 2026/6 旅程有關時才寫）、trivia、cast、note（分清史料、傳說、合理推測、戲劇創作，並註明「依文件正式原文擴寫」或「依摘要擴寫」）、images、credit「ChatGPT 原稿・Claude 擴寫（《石榴與王冠》EPxxx／SxxExx）」、sources（2–4 個 https 來源）、format: "novel"。
- 圖片：只用 Wikimedia Commons 檔案，`{"file":"Commons 檔名","caption":"說明","after":段落索引}`，檔名必須先用 WebSearch（allowed_domains: commons.wikimedia.org）查到 File: 頁面再照抄。每集 1–3 張。

## 每日檢查
- 擴寫前讀文件的「最新連載狀態與交接索引」「未解伏筆」「每日交接與勘誤」，以及 drama.json 前三集。
- 核對時序、親屬與婚約、人物所知、信物與種麥罐去向、史實。擴寫與正式原文有歧異時，在 note 註記。
- 若發現文件原文本身的明確錯誤，記在下方修正紀錄並回報 Yi Ru；未經 Yi Ru 授權不改文件。
- 歷史故事：當集提到的地點若是行程景點，在 stories.json 新增或更新一篇有來源的故事。

## 劇情修正紀錄
（尚無）
