import threading
import numpy as np
import soundcard as sc
from faster_whisper import WhisperModel
from PyQt6.QtCore import QObject, pyqtSignal

class LiveAudioTranscriber(QObject):
    speech_detected = pyqtSignal(str)
    model_ready = pyqtSignal()  # 新增：通知 UI 語音模型已準備就緒

    def __init__(self):
        super().__init__()
        self.active = False
        self.running = True
        self.model = None
        self.thread = threading.Thread(target=self._audio_loop, daemon=True)
        self.thread.start()

    def set_active(self, active: bool):
        self.active = active

    def _load_model(self):
        if self.model is None:
            self.model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
        # 每次啟動時都發出就緒通知
        self.model_ready.emit()

    def _audio_loop(self):
        sample_rate = 16000
        step_seconds = 1.0
        window_seconds = 2.2
        max_samples = int(sample_rate * window_seconds)

        while self.running:
            if not self.active:
                threading.Event().wait(0.2)
                continue

            self._load_model()
            audio_buffer = np.zeros(0, dtype=np.float32)

            try:
                default_speaker = sc.default_speaker()
                mic = sc.get_microphone(id=str(default_speaker.id), include_loopback=True)

                with mic.recorder(samplerate=sample_rate, channels=1) as recorder:
                    while self.active and self.running:
                        data = recorder.record(numframes=int(sample_rate * step_seconds))
                        new_chunk = data.flatten().astype(np.float32)

                        if np.sqrt(np.mean(new_chunk ** 2)) < 0.008:
                            audio_buffer = np.zeros(0, dtype=np.float32)
                            continue

                        audio_buffer = np.concatenate([audio_buffer, new_chunk])
                        if len(audio_buffer) > max_samples:
                            audio_buffer = audio_buffer[-max_samples:]

                        segments, _ = self.model.transcribe(
                            audio_buffer,
                            language="en",
                            beam_size=1,
                            vad_filter=False,
                            condition_on_previous_text=False
                        )
                        text = " ".join([seg.text.strip() for seg in segments]).strip()
                        if text and len(text) > 2:
                            self.speech_detected.emit(text)

            except Exception as e:
                print(f"[Audio Loopback 提示] {e}")
                threading.Event().wait(1.0)