# Subtitle Lens 免費版 v1

給想用英文影片和文章練習閱讀的人。這個 Windows 桌面工具把英文原文與台灣繁中譯文放在同一張懸浮卡片上。

**[下載免費版原始碼 ZIP](https://github.com/ssbbbbbb/Subtitle_Lens/archive/refs/heads/main.zip)** · 適合能自行安裝 Python 的使用者。翻譯與語音辨識在本機進行，免 API 金鑰、免獨顯。首次使用需要連網下載模型。

## 免費版與完整版

| 功能 | 免費版 v1 | 完整版 v2.1 |
| --- | --- | --- |
| 安裝方式 | 自行設定 Python | Windows 安裝精靈 |
| 英翻繁中、滑鼠選字、網頁字幕、英文聽音與難字分析 | 支援 | 支援 |
| 框選圖片文字、多語翻譯、Ollama 與雲端翻譯 | 未提供 | 支援 |
| 生詞本與 Anki、CSV 匯出 | 未提供 | 支援 |

免費版可以獨立使用。選購完整版也能支持我的英文學習基金。使用第三方雲端翻譯需自備 API 金鑰，費用由服務商另計。

## 在 Windows 上執行

建議使用 Windows 10 或 11 與 Python 3.11 x64。下載並解壓縮 ZIP，在包含 main.py 的資料夾開啟 PowerShell，依序執行下列指令。

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m spacy download en_core_web_sm
.\.venv\Scripts\python main.py
```

下次只需要最後一行。首次啟動會下載 Argos 英翻中模型，首次聽音會下載 Faster-Whisper tiny.en。模型備妥後可在離線環境翻譯本機文字。

## 使用方式

- **滑鼠** 選擇此模式後，拖曳反白或雙擊英文單字即可翻譯。操作會暫時使用剪貼簿，僅嘗試還原純文字。
- **聽音** 轉錄預設播放裝置的英文音訊，再翻成繁中。
- **網頁** 在 Chrome 開啟 `chrome://extensions/`，啟用開發人員模式，選擇「載入未封裝項目」，指定 `chrome_extension` 資料夾。切換至桌面程式的網頁模式後重新整理 YouTube 或 Netflix 頁面。
- **難字與片語** 可在網頁或聽音模式檢視較少見的英文單字與動詞片語。

### 擴充功能的存取範圍

v1 的 Chrome 擴充功能會要求所有網站的存取權限，並透過本機 WebSocket 將字幕和反白文字轉送至 127.0.0.1 的 8765 連接埠。建議在 Chrome 擴充功能詳細資料中只允許需要的網站。若只使用滑鼠與聽音模式，可略過擴充功能安裝。
