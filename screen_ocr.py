import time
import threading
import pyperclip
from pynput import mouse, keyboard
from PyQt6.QtCore import QObject, pyqtSignal

class ScreenOCRWorker(QObject):
    text_detected = pyqtSignal(str, tuple)

    def __init__(self):
        super().__init__()
        self.mode = "off"
        self.kb = keyboard.Controller()
        self.press_pos = (0, 0)
        self.last_release_time = 0.0
        self.last_release_pos = (0, 0)

        self.listener = mouse.Listener(on_click=self._on_click)
        self.listener.start()

    def set_mode(self, mode: str):
        self.mode = mode

    def _on_click(self, x, y, button, pressed):
        if self.mode != "mouse" or button != mouse.Button.left:
            return

        if pressed:
            self.press_pos = (x, y)
        else:
            now = time.time()
            # 1. 判斷是否為「拖曳反黑」（按下與放開距離超過 8 像素）
            drag_dist = ((x - self.press_pos[0]) ** 2 + (y - self.press_pos[1]) ** 2) ** 0.5
            is_drag = drag_dist > 8

            # 2. 判斷是否為「雙擊 / 三擊自動反黑」（0.45 秒內在原地附近連點）
            click_dist = ((x - self.last_release_pos[0]) ** 2 + (y - self.last_release_pos[1]) ** 2) ** 0.5
            is_multi_click = (now - self.last_release_time < 0.45) and (click_dist < 10)

            self.last_release_time = now
            self.last_release_pos = (x, y)

            if is_drag or is_multi_click:
                threading.Thread(target=self._grab_selected_text, daemon=True).start()

    def _grab_selected_text(self):
        time.sleep(0.1)  # 等待系統完成雙擊或拖曳的反黑選取
        try:
            old_clip = pyperclip.paste()
        except Exception:
            old_clip = ""

        try:
            pyperclip.copy("")
            with self.kb.pressed(keyboard.Key.ctrl):
                self.kb.press('c')
                self.kb.release('c')
            time.sleep(0.08)
            selected = pyperclip.paste().strip()

            # 還原原本剪貼簿內容
            if old_clip:
                pyperclip.copy(old_clip)

            if selected and len(selected) > 1:
                self.text_detected.emit(selected, (0, 0, 0, 0))
        except Exception:
            pass