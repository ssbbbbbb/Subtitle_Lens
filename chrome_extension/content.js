let lastSentText = "";

function forwardToBackground(text) {
    const clean = text.replace(/\s+/g, " ").trim();
    if (!clean || clean === lastSentText) return;
    lastSentText = clean;

    try {
        chrome.runtime.sendMessage({ type: "SEND_SUBTITLE", text: clean });
    } catch (e) {
        // 忽略擴充功能重新載入瞬間的連線中斷
    }
}

// 接收來自 interceptor.js 的字幕事件
window.addEventListener("message", (event) => {
    if (event.source === window && event.data?.type === "SMART_SUBTITLE_EVENT") {
        forwardToBackground(event.data.text);
    }
});

// 支援一般網頁反白選取文字
document.addEventListener("mouseup", () => {
    const selected = window.getSelection().toString();
    if (selected) forwardToBackground(selected);
});