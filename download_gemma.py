"""
Download Gemma 2B model for GhostBlaze.
Run: python download_gemma.py
"""
import os
import sys
import requests
import time

MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llm", "models")
os.makedirs(MODELS_DIR, exist_ok=True)

MODEL_URL = "https://huggingface.co/bartowski/gemma-2-2b-it-GGUF/resolve/main/gemma-2-2b-it-Q4_K_M.gguf"
MODEL_FILENAME = "gemma-2-2b-it-Q4_K_M.gguf"
MODEL_PATH = os.path.join(MODELS_DIR, MODEL_FILENAME)

def download():
    print(f"Downloading Gemma 2B (Q4_K_M) to:")
    print(f"  {MODEL_PATH}")
    print()

    # Remove any corrupt 0-byte file first
    if os.path.exists(MODEL_PATH) and os.path.getsize(MODEL_PATH) < 1024 * 1024:
        os.remove(MODEL_PATH)
        print("Removed corrupt existing file.")

    if os.path.exists(MODEL_PATH):
        size_mb = os.path.getsize(MODEL_PATH) / (1024 * 1024)
        print(f"Model already exists ({size_mb:.0f} MB). Skipping download.")
        return True

    try:
        response = requests.get(MODEL_URL, stream=True, timeout=30)
        response.raise_for_status()
        total_size = int(response.headers.get("content-length", 0))
        block_size = 1024 * 1024  # 1 MB chunks
        downloaded = 0
        start_time = time.time()

        with open(MODEL_PATH, "wb") as f:
            for chunk in response.iter_content(block_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    elapsed = time.time() - start_time
                    speed_mb = (downloaded / (1024 * 1024)) / max(elapsed, 0.1)
                    if total_size > 0:
                        pct = downloaded / total_size * 100
                        done_mb = downloaded / (1024 * 1024)
                        total_mb = total_size / (1024 * 1024)
                        bar_len = 40
                        filled = int(bar_len * pct / 100)
                        bar = "█" * filled + "░" * (bar_len - filled)
                        sys.stdout.write(
                            f"\r  [{bar}] {pct:.1f}% — {done_mb:.0f}/{total_mb:.0f} MB  @ {speed_mb:.1f} MB/s  "
                        )
                        sys.stdout.flush()

        print(f"\n\nDownload complete! ({os.path.getsize(MODEL_PATH)/(1024*1024):.0f} MB)")
        return True

    except Exception as e:
        print(f"\nDownload failed: {e}")
        # Remove partial file
        if os.path.exists(MODEL_PATH):
            os.remove(MODEL_PATH)
        return False

if __name__ == "__main__":
    success = download()
    if success:
        print("\n[SUCCESS] Gemma 2B is ready. You can now restart GhostBlaze!")
    else:
        print("\n[FAILED] Download failed. Check your internet connection and try again.")
        sys.exit(1)
