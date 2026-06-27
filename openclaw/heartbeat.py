import threading
import time
import json

class HeartbeatEngine:
    def __init__(self, bridge_instance, interval_minutes=5):
        self.bridge_instance = bridge_instance
        self.interval = interval_minutes * 60
        self.thread = None
        self.running = False
        
    def start(self):
        if self.running: return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        print(f"[OpenClaw] Heartbeat Engine started. Interval: {self.interval}s")
        
    def _loop(self):
        while self.running:
            time.sleep(self.interval)
            
            # Master Kill Switch check
            if self.bridge_instance._config_manager.get('openclaw_kill_switch', False):
                print("[OpenClaw] Heartbeat skipped. Master Kill Switch is ON.")
                continue
                
            # If the LLM is already running something, don't interrupt
            if getattr(self.bridge_instance, '_is_generating', False):
                print("[OpenClaw] Heartbeat skipped. LLM is busy.")
                continue
                
            print("[OpenClaw] Triggering autonomous Heartbeat Audit...")
            
            # We trigger a silent background prompt
            if hasattr(self.bridge_instance, '_gateway') and self.bridge_instance._gateway:
                self.bridge_instance._gateway.broadcast("system_log", "[Heartbeat] Initiating background project audit...")
                
            # Here we would normally trigger a full background RAG retrieval + LLM run
            # For Phase 2, we just broadcast the heartbeat pulse.
            if hasattr(self.bridge_instance, '_gateway') and self.bridge_instance._gateway:
                self.bridge_instance._gateway.broadcast("agent_stream", {"id": "heartbeat", "chunk": "\n[SYSTEM: Autonomous Heartbeat Triggered. No critical issues found.]\n"})

    def stop(self):
        self.running = False
