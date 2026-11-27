import sys
import threading
import soundcard  # 優先載入避免與 PyQt6 COM 衝突
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QButtonGroup, QFrame, QGraphicsOpacityEffect, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QTimer
from PyQt6.QtGui import QFont

from nlp_filter import SmartTranslator
from screen_ocr import ScreenOCRWorker
from ws_server import WebSubtitleServer
from audio_whisper import LiveAudioTranscriber


class HistoryCard(QFrame):
    """單筆雙語翻譯卡片（特大清晰字體 + 半透明滾動淡出）"""
    def __init__(self, eng_text: str, zh_text: str, is_latest: bool = True):
        super().__init__()
        self.setObjectName("CardFrame")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        self.lbl_eng = QLabel(eng_text)
        self.lbl_eng.setWordWrap(True)
        self.lbl_eng.setFont(QFont("Segoe UI", 12))
        self.lbl_eng.setStyleSheet("color: #93C5FD; background: transparent; border: none;")

        self.lbl_zh = QLabel(zh_text)
        self.lbl_zh.setWordWrap(True)
        zh_font = QFont("Microsoft JhengHei", 19)
        zh_font.setBold(True)
        self.lbl_zh.setFont(zh_font)
        self.lbl_zh.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")

        layout.addWidget(self.lbl_eng)
        layout.addWidget(self.lbl_zh)

        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.set_latest(is_latest)

    def set_latest(self, is_latest: bool):
        if is_latest:
            self.opacity_effect.setOpacity(1.0)
            self.setStyleSheet(
                "QFrame#CardFrame { background-color: rgba(37, 99, 235, 65); "
                "border-left: 4px solid #3B82F6; border-radius: 8px; }"
            )
        else:
            self.opacity_effect.setOpacity(0.40)
            self.setStyleSheet(
                "QFrame#CardFrame { background-color: rgba(255, 255, 255, 12); "
                "border: none; border-radius: 8px; }"
            )


class FloatingTranslatorUI(QWidget):
    translation_ready = pyqtSignal(str, str)
    engine_ready = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.current_mode = "off"
        self.trans_type = "sentence"
        self.last_raw_text = ""
        self.drag_pos = QPoint()
        self.history_cards = []
        self.max_history = 4
        self.translator = None
        self.is_engine_ready = False

        self.ocr_worker = ScreenOCRWorker()
        self.ws_server = WebSubtitleServer(port=8765)
        self.audio_worker = LiveAudioTranscriber()

        self.init_ui()
        self.connect_signals()

        threading.Thread(target=self._init_heavy_models, daemon=True).start()

    def _init_heavy_models(self):
        self.translator = SmartTranslator(zipf_threshold=4.6)
        self.is_engine_ready = True
        self.engine_ready.emit()

    def init_ui(self):
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(580, 540)

        self.container = QWidget(self)
        self.container.setObjectName("MainContainer")
        # 新增 QPushButton:disabled 樣式，讓停用狀態一眼就能辨識
        self.container.setStyleSheet("""
            QWidget#MainContainer {
                background-color: rgba(16, 18, 24, 255);
                border-radius: 16px;
                border: 1px solid rgba(255, 255, 255, 60);
            }
            QPushButton {
                background-color: rgba(255, 255, 255, 24);
                border: none;
                border-radius: 8px;
                padding: 9px 14px;
                color: #E5E7EB;
                font-family: "Microsoft JhengHei";
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 48);
            }
            QPushButton:checked {
                background-color: #2563EB;
                color: #FFFFFF;
            }
            QPushButton:disabled {
                background-color: rgba(255, 255, 255, 8);
                color: rgba(255, 255, 255, 70);
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.container)

        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(12)

        # --- 第一排：模式切換 ---
        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.mode_group = QButtonGroup(self)

        modes = [
            ("off", "⏸ 關閉"),
            ("web", "🌐 網頁"),
            ("audio", "🎧 聽音"),
            ("mouse", "🖱 滑鼠"),
        ]
        for key, label in modes:
            btn = QPushButton(label)
            btn.setCheckable(True)
            if key == "off":
                btn.setChecked(True)
            btn.clicked.connect(lambda checked, m=key: self.change_mode(m))
            self.mode_group.addButton(btn)
            row1.addWidget(btn)

        btn_exit = QPushButton("✕")
        btn_exit.setStyleSheet(
            "QPushButton { background-color: rgba(220, 38, 38, 200); color: white; padding: 9px 12px; }"
        )
        btn_exit.clicked.connect(QApplication.quit)
        row1.addWidget(btn_exit)
        layout.addLayout(row1)

        # --- 第二排：翻譯粒度切換 ---
        row2 = QHBoxLayout()
        row2.setSpacing(8)
        self.type_group = QButtonGroup(self)

        self.btn_sent = QPushButton("📝 整句翻譯")
        self.btn_sent.setCheckable(True)
        self.btn_sent.setChecked(True)
        self.btn_sent.clicked.connect(lambda: self.change_trans_type("sentence"))

        self.btn_vocab = QPushButton("🔤 難字/片語過濾")
        self.btn_vocab.setCheckable(True)
        self.btn_vocab.clicked.connect(lambda: self.change_trans_type("vocab"))

        self.type_group.addButton(self.btn_sent)
        self.type_group.addButton(self.btn_vocab)
        row2.addWidget(self.btn_sent)
        row2.addWidget(self.btn_vocab)
        layout.addLayout(row2)

        # --- 狀態提示列 ---
        self.lbl_status = QLabel("⏳ 正在背景載入 AI 翻譯模型，請稍候...")
        self.lbl_status.setFont(QFont("Microsoft JhengHei", 11))
        self.lbl_status.setStyleSheet("color: #FBBF24; background: transparent; border: none;")
        layout.addWidget(self.lbl_status)

        # --- 可滾動的雙語歷史紀錄區 ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background: transparent;")
        self.history_layout = QVBoxLayout(self.scroll_content)
        self.history_layout.setContentsMargins(0, 0, 0, 0)
        self.history_layout.setSpacing(10)
        self.history_layout.addStretch()

        self.scroll_area.setWidget(self.scroll_content)
        layout.addWidget(self.scroll_area)

        self.move_to_top_right()

    def move_to_top_right(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.width() - self.width() - 24, 24)

    def connect_signals(self):
        self.ocr_worker.text_detected.connect(self.handle_mouse_text)
        self.ws_server.web_text_received.connect(self.handle_web_text)
        self.audio_worker.speech_detected.connect(self.handle_audio_text)
        self.audio_worker.model_ready.connect(self.on_audio_model_ready)
        self.translation_ready.connect(self.push_scroll_card)
        self.engine_ready.connect(self.on_main_engine_ready)

    def on_main_engine_ready(self):
        if self.current_mode == "off":
            self.lbl_status.setStyleSheet("color: #34D399; background: transparent; border: none;")
            self.lbl_status.setText("✅ AI 翻譯引擎準備就緒，請選擇上方模式")
        else:
            self.change_mode(self.current_mode)

    def on_audio_model_ready(self):
        if self.current_mode == "audio":
            self.lbl_status.setStyleSheet("color: #34D399; background: transparent; border: none;")
            self.lbl_status.setText("🎙 語音引擎就緒，正在即時聆聽英文...")

    def change_mode(self, mode: str):
        self.current_mode = mode
        self.last_raw_text = ""
        self.ocr_worker.set_mode(mode)
        self.audio_worker.set_active(mode == "audio")

        # 滑鼠模式時強制鎖定為「整句翻譯」並停用「難字/片語過濾」
        if mode == "mouse":
            self.trans_type = "sentence"
            self.btn_sent.setChecked(True)
            self.btn_vocab.setChecked(False)
            self.btn_vocab.setEnabled(False)
        else:
            self.btn_vocab.setEnabled(True)

        if not self.is_engine_ready:
            self.lbl_status.setStyleSheet("color: #FBBF24; background: transparent; border: none;")
            self.lbl_status.setText("⏳ AI 翻譯模型仍在初始化中，請稍候幾秒...")
            return

        if mode == "audio":
            self.lbl_status.setStyleSheet("color: #FBBF24; background: transparent; border: none;")
            self.lbl_status.setText("⏳ 正在準備語音辨識引擎，請稍候...")
            return

        self.lbl_status.setStyleSheet("color: #9CA3AF; background: transparent; border: none;")
        status_map = {
            "off": "已暫停偵測",
            "web": "🌐 網頁監聽中（Netflix / YouTube 字幕）",
            "mouse": "🖱 滑鼠翻譯中（拖曳反黑或雙擊單字即直接翻譯）"
        }
        self.lbl_status.setText(f"狀態：{status_map[mode]}")

    def change_trans_type(self, t_type: str):
        # 滑鼠模式下不允許切換至難字過濾
        if self.current_mode == "mouse" and t_type == "vocab":
            return
        self.trans_type = t_type
        if self.last_raw_text and self.is_engine_ready:
            text_to_reprocess = self.last_raw_text
            self.last_raw_text = ""
            self.process_incoming_text(text_to_reprocess)

    def handle_web_text(self, text: str):
        if self.current_mode == "web":
            self.process_incoming_text(text)

    def handle_audio_text(self, text: str):
        if self.current_mode == "audio":
            self.process_incoming_text(text)

    def handle_mouse_text(self, text: str, rect: tuple):
        if self.current_mode == "mouse":
            self.process_incoming_text(text)

    def process_incoming_text(self, raw_text: str):
        if self.current_mode == "off" or not self.is_engine_ready:
            return
        clean_text = " ".join(raw_text.split())
        if len(clean_text) > 240:
            clean_text = clean_text[:240] + "..."

        if not clean_text or clean_text == self.last_raw_text:
            return
        self.last_raw_text = clean_text

        threading.Thread(
            target=self._translate_task,
            args=(clean_text, self.trans_type),
            daemon=True
        ).start()

    def _translate_task(self, text: str, t_type: str):
        translated = self.translator.process(text, mode=t_type)
        self.translation_ready.emit(text, translated)

    def push_scroll_card(self, raw_text: str, translated_text: str):
        for card in self.history_cards:
            card.set_latest(False)

        if len(self.history_cards) >= self.max_history:
            oldest = self.history_cards.pop(0)
            self.history_layout.removeWidget(oldest)
            oldest.deleteLater()

        new_card = HistoryCard(raw_text, translated_text, is_latest=True)
        self.history_cards.append(new_card)
        self.history_layout.addWidget(new_card)

        QTimer.singleShot(30, lambda: self.scroll_area.verticalScrollBar().setValue(
            self.scroll_area.verticalScrollBar().maximum()
        ))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_pos)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FloatingTranslatorUI()
    window.show()
    sys.exit(app.exec())