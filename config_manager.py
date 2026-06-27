import json
import os
import keyring

class ConfigManager:
    def __init__(self, filename="config.json"):
        self.filename = filename
        self.config = self.load()
        
    def load(self):
        if not os.path.exists(self.filename):
            default_config = {
                "provider": "Ollama",
                "api_url": "http://localhost:11434",
                "model_name": "qwen2.5-coder:1.5b",
                "persona": "Default",
                "hotkey": "shift+x"
            }
            self.save_raw(default_config)
            return default_config
        with open(self.filename, 'r', encoding='utf-8') as f:
            return json.load(f)
            
    def save_raw(self, content):
        with open(self.filename, 'w', encoding='utf-8') as f:
            json.dump(content, f, indent=4)
            
    def save(self):
        self.save_raw(self.config)
        
    def get(self, key, default=None):
        return self.config.get(key, default)
        
    def set(self, key, value):
        self.config[key] = value
        self.save()
        
    # Secure API Key Management using Keyring
    def get_api_key(self):
        try:
            return keyring.get_password("GhostBlaze", "api_key") or ""
        except Exception:
            return ""
            
    def set_api_key(self, api_key):
        if not api_key:
            try:
                keyring.delete_password("GhostBlaze", "api_key")
            except:
                pass
            return
        try:
            keyring.set_password("GhostBlaze", "api_key", api_key)
        except Exception as e:
            print(f"Failed to save API key securely: {e}")
