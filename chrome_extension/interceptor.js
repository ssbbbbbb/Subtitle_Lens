(function () {
    let ytSubtitleTrack = [];
    let lastSent = "";

    function emitSubtitle(text) {
        const clean = text.replace(/\s+/g, " ").trim();
        if (!clean || clean === lastSent) return;
        lastSent = clean;
        window.postMessage({ type: "SMART_SUBTITLE_EVENT", text: clean }, "*");
    }

    function parseTimedTextJson(data) {
        if (!data || !Array.isArray(data.events)) return;

        // 1. 拆解到「每個單字/詞組」層級，保留 YouTube 原生精準時間戳記 (tOffsetMs)
        const wordTokens = [];
        for (const ev of data.events) {
            if (!ev.segs) continue;
            const baseStart = (ev.tStartMs || 0) / 1000;
            for (const seg of ev.segs) {
                const raw = (seg.utf8 || "").replace(/\n/g, " ");
                if (!raw.trim()) continue;
                const offset = (seg.tOffsetMs || 0) / 1000;
                wordTokens.push({
                    time: baseStart + offset,
                    text: raw
                });
            }
        }
        if (wordTokens.length === 0) return;

        // 2. 依句尾標點重新組合成完整句子，精準鎖定每句「第一個字」的開口時間
        const sentences = [];
        let currentWords = [];
        let sentenceStartTime = null;
        let lastWordTime = 0;

        for (let i = 0; i < wordTokens.length; i++) {
            const tok = wordTokens[i];

            // 若前後詞停頓超過 1.8 秒，強制斷句
            if (currentWords.length > 0 && (tok.time - lastWordTime > 1.8)) {
                sentences.push({
                    start: sentenceStartTime,
                    text: currentWords.join("").trim()
                });
                currentWords = [];
                sentenceStartTime = null;
            }

            if (sentenceStartTime === null) {
                sentenceStartTime = tok.time; // 鎖定這句話「第一個字」的精準秒數
            }

            currentWords.push(tok.text);
            lastWordTime = tok.time;

            const joined = currentWords.join("");
            // 只要遇到句尾標點 (. ? !) 且後面跟著空白或結尾，立刻成句
            if (/[.?!]\s*$/.test(joined)) {
                sentences.push({
                    start: sentenceStartTime,
                    text: joined.trim()
                });
                currentWords = [];
                sentenceStartTime = null;
            } else if (joined.length > 150) {
                sentences.push({
                    start: sentenceStartTime,
                    text: joined.trim()
                });
                currentWords = [];
                sentenceStartTime = null;
            }
        }

        if (currentWords.length > 0) {
            sentences.push({
                start: sentenceStartTime,
                text: currentWords.join("").trim()
            });
        }

        // 3. 設定每句的結束時間 = 下一句第一個字的開口時間（無縫銜接，絕不互相卡住）
        for (let i = 0; i < sentences.length; i++) {
            sentences[i].end = (i + 1 < sentences.length)
                ? sentences[i + 1].start
                : sentences[i].start + 5.0;
        }

        if (sentences.length > 0) {
            ytSubtitleTrack = sentences;
            console.log(`[Translator Bridge] 單字級時間軸對齊完成，共 ${sentences.length} 句`);
        }
    }

    // 攔截 XHR 與 Fetch 請求
    const origFetch = window.fetch;
    window.fetch = async function (...args) {
        const response = await origFetch.apply(this, args);
        const url = typeof args[0] === "string" ? args[0] : (args[0]?.url || "");
        if (url.includes("/api/timedtext")) {
            try {
                const clone = response.clone();
                const data = await clone.json();
                parseTimedTextJson(data);
            } catch (e) {}
        }
        return response;
    };

    const origOpen = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (method, url) {
        this._url = url;
        return origOpen.apply(this, arguments);
    };
    const origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.send = function () {
        this.addEventListener("load", function () {
            if (this._url && this._url.includes("/api/timedtext")) {
                try {
                    parseTimedTextJson(JSON.parse(this.responseText));
                } catch (e) {}
            }
        });
        return origSend.apply(this, arguments);
    };

    // 切換影片時自動載入新字幕
    let lastVideoId = "";
    function tryLoadInitialCaptions() {
        if (!location.hostname.includes("youtube.com")) return;
        const currentId = new URLSearchParams(location.search).get("v") || "";
        if (currentId && currentId !== lastVideoId) {
            lastVideoId = currentId;
            ytSubtitleTrack = [];
        }

        if (ytSubtitleTrack.length > 0) return;
        try {
            const tracks = window.ytInitialPlayerResponse?.captions?.playerCaptionsTracklistRenderer?.captionTracks;
            if (Array.isArray(tracks) && tracks.length > 0) {
                const enTrack = tracks.find(t => t.languageCode && t.languageCode.startsWith("en")) || tracks[0];
                if (enTrack && enTrack.baseUrl) {
                    origFetch(enTrack.baseUrl + "&fmt=json3")
                        .then(r => r.json())
                        .then(data => parseTimedTextJson(data))
                        .catch(() => {});
                }
            }
        } catch (e) {}
    }

    setInterval(() => {
        tryLoadInitialCaptions();

        // Netflix 字幕
        const netflixSub = document.querySelector(".player-timedtext");
        if (netflixSub && netflixSub.textContent.trim()) {
            emitSubtitle(netflixSub.textContent);
            return;
        }

        // YouTube 提前 0.25 秒預載觸發（抵銷本地翻譯推論時間，實現開口即顯示）
        if (location.hostname.includes("youtube.com") && ytSubtitleTrack.length > 0) {
            const video = document.querySelector("video");
            if (video && !video.paused) {
                const lookaheadTime = video.currentTime + 0.25;
                const cue = ytSubtitleTrack.find(item => lookaheadTime >= item.start && lookaheadTime < item.end);
                if (cue) {
                    emitSubtitle(cue.text);
                }
            }
        }
    }, 100);
})();