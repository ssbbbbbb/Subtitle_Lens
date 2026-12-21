import asyncio
import threading
import websockets
from PyQt6.QtCore import QObject, pyqtSignal

class WebSubtitleServer(QObject):
    web_text_received = pyqtSignal(str)

    def __init__(self, port=8765):
        super().__init__()
        self.port = port
        self.thread = threading.Thread(target=self._run_server, daemon=True)
        self.thread.start()

    async def _handler(self, websocket):
        async for message in websocket:
            if message and message.strip():
                self.web_text_received.emit(message.strip())

    async def _main(self):
        async with websockets.serve(self._handler, "127.0.0.1", self.port):
            await asyncio.Future()  # 持續運行直到程式關閉

    def _run_server(self):
        asyncio.run(self._main())