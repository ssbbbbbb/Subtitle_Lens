直接將以下內容複製並儲存為專案根目錄下的 **`README.md`**，即可直接推送到 GitHub：

```markdown
# 🖥️ Smart Screen Translator（全能即時雙語懸浮翻譯助手）

專為英文學習與沉浸式閱讀/觀影設計的**全離線、零延遲桌面端雙語懸浮視窗**。結合瀏覽器底層字幕封包攔截、系統音效卡即時語音辨識（Whisper）與全域滑鼠選字監聽，所有翻譯與 AI 模型皆於本地端運行，**無需 API Key、無字數限制、永不被鎖 IP**，並透過 OpenCC 自動轉換為道地的**台灣繁體中文**。

---

## ✨ 核心特色

* **🌐 網頁模式（零延遲字幕攔截）：**
  * **Netflix：** 即時讀取官方英文字幕軌，同步顯示雙語卡片。
  * **YouTube：** 透過 `MAIN` world 腳本直接攔截 `timedtext` 字幕封包，內建**單字級時間戳記（`tOffsetMs`）與智慧斷句重組引擎**，自動將碎片字幕縫合成完整英文句子，並在講者開口第一個字的瞬間同步顯示翻譯。
* **🎧 聽音模式（系統音效迴路 + Faster-Whisper）：**
  * 直接擷取 Windows 系統內部播放音訊（WASAPI Loopback，無需麥克風），透過本地 `faster-whisper` 模型以滑動視窗技術即時轉錄並翻譯，即使影片無 CC 字幕、直播或內嵌硬字幕也能即時翻譯。
* **🖱 滑鼠模式（全域選字監聽）：**
  * 支援**拖曳反黑**與**雙擊選單字**，在 PDF、Word、瀏覽器或任何桌面軟體中反白英文即自動翻譯，且自動還原剪貼簿內容，不干擾日常複製貼上。
* **🔤 雙粒度學習切換：**
  * **整句翻譯：** 提供完整流暢的上下文台灣繁體中文翻譯。
  * **難字/片語過濾：** 利用 `spaCy` 詞性還原與 `wordfreq` 詞頻分析，自動過濾高頻基礎單字，僅列出進階單字與動詞片語解釋。
* **🎨 高對比滾動懸浮介面：**
  * 置頂不透明深色卡片設計，徹底遮蔽後方干擾文字，支援歷史字幕滾動淡出檢視與模型背景預熱狀態提示。

---

## 📂 專案結構

```text
SmartScreenTranslator/
├── main.py                  # PyQt6 主懸浮視窗、背景模型預熱與多執行緒調度中心
├── nlp_filter.py            # 本地離線翻譯引擎 (Argos Translate + OpenCC 台灣繁體 + spaCy 難字過濾)
├── audio_whisper.py         # Windows 系統音訊迴路擷取 (soundcard) 與即時語音辨識 (faster-whisper)
├── screen_ocr.py            # 全域滑鼠拖曳反黑與雙擊選字監聽器 (pynput + pyperclip)
├── ws_server.py             # 本地 WebSocket 伺服器 (ws://127.0.0.1:8765)
├── requirements.txt         # Python 依賴套件清單
└── chrome_extension/        # Chrome 擴充功能橋接器 (Manifest V3)
    ├── manifest.json        # 擴充功能權限與雙環境腳本設定
    ├── interceptor.js       # 注入網頁主環境，攔截 Netflix/YouTube 字幕並執行時間軸重組
    ├── content.js           # 接收網頁字幕與反白事件，轉發至背景服務
    └── background.js        # Background Service Worker，繞過瀏覽器 CSP 限制安全連線至 Python

```

---

## 🚀 安裝與環境建置

### 1. 環境需求

* **作業系統：** Windows 10 / 11（聽音模式依賴 Windows WASAPI 系統音訊迴路）
* **Python 版本：** Python 3.10 或 3.11（建議使用 3.11）
* **瀏覽器：** Google Chrome 或 Microsoft Edge

### 2. 安裝 Python 套件與語言模型

在專案根目錄開啟終端機並執行：

```bash
# 1. 安裝所有必要套件
pip install -r requirements.txt

# 2. 下載 spaCy 英文詞性分析模型
python -m spacy download en_core_web_sm

```

> **💡 關於離線 AI 模型：**
> **Argos Translate（英翻中離線模型）** 與 **Faster-Whisper（`tiny.en` 語音模型）** 會在你首次啟動程式與首次切換至「聽音模式」時自動下載並快取至本地硬碟，無需手動下載。

### 3. 安裝 Chrome 擴充功能

1. 開啟 Chrome 瀏覽器，在網址列輸入 `chrome://extensions/`。
2. 開啟右上角的 **「開發人員模式」**。
3. 點擊左上角的 **「載入未封裝項目」**，選擇本專案中的 `chrome_extension` 資料夾。

---

## 📖 使用說明

1. **啟動主程式：**
```bash
python main.py

```


視窗將自動停駐於螢幕右上角。請稍候約 2 秒，待狀態列由黃色（`⏳ 正在背景載入 AI 翻譯模型...`）轉為綠色（`✅ AI 翻譯引擎準備就緒`）。
2. **選擇偵測模式：**
* **`⏸ 關閉`：** 暫停所有監聽，節省系統資源。
* **`🌐 網頁`：** 重新整理 Netflix 或 YouTube 頁面後即可自動同步英文字幕翻譯（YouTube 影片需具備 CC 字幕軌）。
* **`🎧 聽音`：** 直接辨識電腦正在播放的英文聲音（首次點擊會花費約 2～3 秒初始化語音引擎）。
* **`🖱 滑鼠`：** 在任何視窗中**雙擊單字**或**拖曳反黑句子**，放開滑鼠瞬間即顯示翻譯。


3. **切換學習模式：**
* 點擊 **`📝 整句翻譯`** 或 **`🔤 難字/片語過濾`**，可即時針對當前句子重新解析。



---

## 🛠️ 技術架構圖

```text
[YouTube / Netflix] ──▶ interceptor.js (時間軸重組) ──▶ content.js ──▶ background.js
                                                                              │ (WebSocket)
[系統播放音訊] ───────▶ audio_whisper.py (Faster-Whisper) ────────────────────┼──▶ main.py (UI)
                                                                              │       │
[全域滑鼠雙擊/反黑] ──▶ screen_ocr.py (pynput + pyperclip) ───────────────────┘       ▼
                                                                             nlp_filter.py
                                                                      (Argos + OpenCC 繁體轉換)

```

---
### 💻 硬體需求（極輕量，免獨立顯卡）
* **CPU：** 近 5 年內的一般雙核心/四核心處理器（Intel Core i3 / AMD Ryzen 3 以上即可）
* **GPU：** **不需要獨立顯卡**（全程採用 `int8` 量化模型於 CPU 極速推論）
* **RAM：** 建議 8GB 以上（程式運行時僅佔用約 600MB ~ 900MB 記憶體）
* **硬碟空間：** 約 600MB（含所有套件與離線 AI 模型）# Subtitle_Lens
