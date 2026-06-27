import os
import requests
import sys

def download_file(url, dest_path):
    response = requests.get(url, stream=True)
    response.raise_for_status()
    total_size = int(response.headers.get('content-length', 0))
    downloaded = 0
    with open(dest_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = (downloaded / total_size) * 100
                    print(f"\rDownloading... {percent:.1f}% ({downloaded/(1024*1024):.1f} MB)", end="")
    print("\nDownload complete!")

if __name__ == "__main__":
    url = "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf"
    dest_dir = os.path.join("d:\\", "goast", "chat_app", "llm", "models")
    os.makedirs(dest_dir, exist_ok=True)
    dest_path = os.path.join(dest_dir, "qwen2.5-1.5b-instruct-q4_k_m.gguf")
    
    print(f"Downloading Qwen 2.5 1.5B to {dest_path}...")
    try:
        download_file(url, dest_path)
    except Exception as e:
        print(f"Error downloading: {e}")
        sys.exit(1)
