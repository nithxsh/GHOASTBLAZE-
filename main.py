import sys
import os

# llama-cpp must initialize BEFORE PyQt6 on Windows — otherwise inference
# crashes with "access violation reading 0x0000000000000000".
import llama_cpp
llama_cpp.llama_backend_init()

os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--proxy-server=direct:// --disable-quic"


def main():
    import ctypes
    try:
        # Set AppUserModelID so Windows uses our custom icon in the taskbar
        # rather than grouping it under the generic Python executable icon.
        myappid = 'ghostblaze.chat_app.v1'
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass

    import shutil
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtGui import QIcon
    from api_bridge import ChatBridge, get_base_path
    from ui_main import GhostBlazeApp

    assets_dir = os.path.join(get_base_path(), "assets")
    os.makedirs(assets_dir, exist_ok=True)
    logo_dest = os.path.join(assets_dir, "logo.png")

    # Optional: copy logo from a well-known dev path if assets/logo.png is missing
    if not os.path.exists(logo_dest):
        logo_src = r"C:\Users\nithx\.gemini\antigravity-ide\brain\0732a5fa-a636-4553-9a5d-82693b3295e2\ghostblaze_logo_1782396725802.png"
        if os.path.exists(logo_src):
            shutil.copy(logo_src, logo_dest)

    pro_model_path = os.path.join(get_base_path(), "llm", "models", "qwen2.5-1.5b-instruct-q4_k_m.gguf")
    if os.path.exists(pro_model_path) and os.path.getsize(pro_model_path) < 100_000_000:
        try:
            os.remove(pro_model_path)
            print(f"Deleted corrupted model: {pro_model_path}")
        except Exception as e:
            print(f"Failed to delete corrupted model: {e}")

    app = QApplication(sys.argv)
    if os.path.exists(logo_dest):
        app.setWindowIcon(QIcon(logo_dest))

    bridge = ChatBridge()
    window = GhostBlazeApp(bridge)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
