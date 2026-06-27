import threading
import time
import json
import urllib.request
import urllib.error

class GitHubWatcherDaemon:
    def __init__(self, bridge_instance, poll_interval_seconds=60):
        self.bridge_instance = bridge_instance
        self.interval = poll_interval_seconds
        self.thread = None
        self.running = False
        self.last_event_id = None
        
    def start(self):
        if self.running: return
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        print(f"[OpenClaw Watcher] GitHub Daemon started. Polling every {self.interval}s")
        
    def _loop(self):
        while self.running:
            time.sleep(self.interval)
            
            # Master Kill Switch check
            if self.bridge_instance._config_manager.get('openclaw_kill_switch', False):
                print("[OpenClaw Watcher] Polling skipped. Master Kill Switch is ON.")
                continue
                
            # If the LLM is already running something, don't interrupt
            if getattr(self.bridge_instance, '_is_generating', False):
                print("[OpenClaw Watcher] Polling skipped. LLM is busy.")
                continue
                
            token = self.bridge_instance._config_manager.get('github_token')
            repo = self.bridge_instance._config_manager.get('github_target_repo')
            
            if not repo:
                continue
                
            print(f"[OpenClaw Watcher] Polling GitHub for new events on {repo}...")
            
            # Broadcast to UI dashboard
            if hasattr(self.bridge_instance, '_gateway') and self.bridge_instance._gateway:
                self.bridge_instance._gateway.broadcast("system_log", f"[Watcher] Polling {repo} for new events...")
                
            # Make API Request
            url = f"https://api.github.com/repos/{repo}/events"
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'GhostBlaze-Agent')
            if token and not token.endswith('None'):
                req.add_header('Authorization', f'token {token}')
                
            try:
                with urllib.request.urlopen(req, timeout=10) as response:
                    data = json.loads(response.read().decode())
                    if data and isinstance(data, list):
                        latest_event = data[0]
                        event_id = latest_event.get('id')
                        
                        if self.last_event_id is None:
                            # First run, just save the ID
                            self.last_event_id = event_id
                            print(f"[OpenClaw Watcher] Initialized to event ID: {event_id}")
                        elif self.last_event_id != event_id:
                            # NEW EVENT DETECTED!
                            self.last_event_id = event_id
                            event_type = latest_event.get('type')
                            actor = latest_event.get('actor', {}).get('login', 'Someone')
                            
                            print(f"[OpenClaw Watcher] NEW EVENT: {event_type} by {actor}")
                            if hasattr(self.bridge_instance, '_gateway') and self.bridge_instance._gateway:
                                self.bridge_instance._gateway.broadcast("system_log", f"[Watcher] NEW EVENT DETECTED: {event_type} by {actor}")
                                
                                # Send silent prompt to AI to evaluate
                                payload = f"\n[SYSTEM: Autonomous Watcher detected a new GitHub event: {event_type} by {actor} on {repo}. Analyze and provide a summary if applicable.]\n"
                                self.bridge_instance._gateway.broadcast("agent_stream", {"id": "watcher", "chunk": payload})
                                
            except urllib.error.HTTPError as e:
                print(f"[OpenClaw Watcher] HTTP Error {e.code}: {e.reason}. Repo might be private or token invalid.")
            except Exception as e:
                print(f"[OpenClaw Watcher] Error polling GitHub: {e}")

    def stop(self):
        self.running = False
