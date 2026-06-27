import os
import requests
import threading

MODELS = {
    "fast": {
        "name": "Fast Engine ⚡",
        "filename": "qwen1_5-0_5b-chat-q8_0.gguf",
        "url": "https://huggingface.co/Qwen/Qwen1.5-0.5B-Chat-GGUF/resolve/main/qwen1_5-0_5b-chat-q8_0.gguf"
    },
    "pro": {
        "name": "OS Control Brain ⚙️",
        "filename": "gemma-2-2b-it-Q4_K_M.gguf",
        "url": "https://huggingface.co/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf"
    },
    "vision": {
        "name": "Moon Dream Vision 👁️",
        "filename": "moondream2-text-model-f16.gguf",
        "url": "https://huggingface.co/moondream/moondream2-gguf/resolve/main/moondream2-text-model-f16.gguf",
        "mmproj_filename": "moondream2-mmproj-f16.gguf",
        "mmproj_url": "https://huggingface.co/moondream/moondream2-gguf/resolve/main/moondream2-mmproj-f16.gguf"
    }
}

class LLMIntegrationManager:
    def __init__(self, base_path):
        self.models_dir = os.path.join(base_path, "llm", "models")
        os.makedirs(self.models_dir, exist_ok=True)
        self._download_thread = None
        
    def get_model_path(self, model_id):
        if model_id not in MODELS:
            # Fallback to fast if unknown
            model_id = "fast"
        return os.path.join(self.models_dir, MODELS[model_id]["filename"])
        
    def check_model_exists(self, model_id):
        if model_id not in MODELS:
            model_id = "fast"
        
        model_info = MODELS[model_id]
        path = self.get_model_path(model_id)
        
        def is_valid_file(p):
            return p and os.path.exists(p) and os.path.getsize(p) > 1024 * 1024

        if not is_valid_file(path):
            return False
            
        if "mmproj_filename" in model_info:
            mmproj_path = os.path.join(self.models_dir, model_info["mmproj_filename"])
            if not is_valid_file(mmproj_path):
                return False
                
        return True
        
    def start_download_thread(self, model_id, progress_callback):
        if self._download_thread and self._download_thread.is_alive():
            progress_callback(-1, "A download is already in progress.")
            return False
            
        self._download_thread = threading.Thread(
            target=self._download_model_sync, 
            args=(model_id, progress_callback),
            daemon=True
        )
        self._download_thread.start()
        return True

    def _download_model_sync(self, model_id, progress_callback):
        if model_id not in MODELS:
            model_id = "fast"
            
        model_info = MODELS[model_id]
        files_to_download = [
            {"filename": model_info["filename"], "url": model_info["url"]}
        ]
        
        if "mmproj_filename" in model_info:
            files_to_download.append({
                "filename": model_info["mmproj_filename"], 
                "url": model_info["mmproj_url"]
            })
            
        total_files = len(files_to_download)
        
        try:
            for i, file_info in enumerate(files_to_download):
                url = file_info["url"]
                filename = file_info["filename"]
                dest_path = os.path.join(self.models_dir, filename)
                
                # Use friendly name instead of raw filename
                friendly_name = model_info.get("name", filename)
                
                progress_callback(0, f"Installing {friendly_name} (Part {i+1}/{total_files})...\nFirst launch may take some time. Please don't close the app!")
                
                response = requests.get(url, stream=True)
                response.raise_for_status()
                
                total_size = int(response.headers.get('content-length', 0))
                block_size = 1024 * 1024 # 1 MB chunks
                downloaded_size = 0
                
                with open(dest_path, 'wb') as file:
                    for data in response.iter_content(block_size):
                        if data:
                            file.write(data)
                            downloaded_size += len(data)
                            if total_size > 0:
                                percent = int((downloaded_size / total_size) * 100)
                                # Scale percent to show overall progress if multiple files
                                overall_percent = int(((i * 100) + percent) / total_files)
                                progress_callback(overall_percent, f"Installing {friendly_name} (Part {i+1}/{total_files})...\nFirst launch may take some time. Please don't close the app!")
                                
            progress_callback(100, f"Download Complete! Please wait while {model_info.get('name', 'the engine')} loads...")
            
        except Exception as e:
            progress_callback(-1, f"Error: {str(e)}")
            # Cleanup partial downloads
            for file_info in files_to_download:
                dest_path = os.path.join(self.models_dir, file_info["filename"])
                if os.path.exists(dest_path):
                    os.remove(dest_path)
