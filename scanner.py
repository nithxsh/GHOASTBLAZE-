import threading
import time

class ScannerEngine:
    def __init__(self, callback=None):
        self.callback = callback
        self._listener_thread = None
        self._running = False

    def start_hotkey_listener(self, hotkey, record_hotkey):
        # Stub implementation since the original scanner.py was deleted.
        self._running = True
        print(f"[ScannerEngine] Mock started with hotkeys: {hotkey}, {record_hotkey}")

    def stop(self):
        self._running = False
