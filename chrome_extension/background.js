let ws = null;

function connectWS() {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
        return;
    }
    ws = new WebSocket("ws://127.0.0.1:8765");
    ws.onopen = () => console.log("[Background] 已安全連線至 Python 桌面程式");
    ws.onclose = () => {
        ws = null;
        setTimeout(connectWS, 3000);
    };
    ws.onerror = () => {
        if (ws) ws.close();
    };
}

connectWS();

// 接收來自任何分頁（Netflix / YouTube）的字幕並轉發給 Python
chrome.runtime.onMessage.addListener((msg) => {
    if (msg && msg.type === "SEND_SUBTITLE" && msg.text) {
        if (!ws || ws.readyState !== WebSocket.OPEN) {
            connectWS();
            return;
        }
        ws.send(msg.text);
    }
});