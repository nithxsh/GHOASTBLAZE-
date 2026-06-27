<div align="center">
  <img src="https://via.placeholder.com/150/031427/b4c5ff?text=GhostBlaze" alt="GhostBlaze Logo" width="120" />

  # 👻 GhostBlaze AI
  **A powerful, private, and fully local desktop AI assistant.**

  [![Build Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg)]()
  [![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)]()
  [![PyQt6](https://img.shields.io/badge/UI-PyQt6-yellow.svg)]()
  [![License](https://img.shields.io/badge/License-MIT-purple.svg)]()
</div>

---

GhostBlaze is a next-generation desktop AI companion that runs **100% locally** on your machine. With an ultra-modern "Obsidian Flux" user interface, intelligent semantic model routing, and the ability to interact with your operating system, GhostBlaze bridges the gap between privacy and cutting-edge AI capabilities.

## ✨ Key Features

- 🧠 **100% Local & Private**: No cloud APIs required. Your data never leaves your computer. Powered by `llama-cpp-python` running blazing fast optimized GGUF models.
- 🎨 **Obsidian Flux UI**: A stunning, glassmorphic UI built using a PyQt6 WebEngine bridge, rendering rich Markdown, Tailwind CSS, and dynamic animations.
- ⚙️ **Semantic Brain Router**: GhostBlaze intelligently switches between a `FAST` model (Qwen) for simple tasks and a `PRO` model (Gemma 2) for complex logic—all happening autonomously in the background to save RAM.
- 👁️ **Computer Vision**: Drop images into the chat or ask the AI to "read my screen." Powered by Moondream2, the AI instantly captures and analyzes visual data.
- 🛠️ **Dynamic Tools & OS Actions**: GhostBlaze can launch your local apps, search the web via DuckDuckGo, execute terminal commands (with your permission), and scrape documentation.
- 💾 **RAG Memory System**: A built-in vector database (ChromaDB) acts as a long-term brain, remembering past conversations and files.
- 🔌 **Dynamic Skill Creator**: Build new Python tools directly inside the GhostBlaze settings page. The UI will instantly inject your new skills into the AI's tool registry.

---

## 🚀 Getting Started

### 📦 Standalone Release (Windows)
The easiest way to use GhostBlaze is by downloading the standalone `.exe` from our [Releases]() page.
1. Download `GhostBlaze.zip` and extract the folder.
2. Run `GhostBlaze.exe`.
3. Go to **Settings -> Models** to download your preferred LLM models.

### 💻 Developer Setup (Source Code)

1. **Clone the repo:**
   ```bash
   git clone https://github.com/yourusername/ghostblaze.git
   cd ghostblaze
   ```

2. **Install requirements:**
   Ensure you have Python 3.10+ installed.
   ```bash
   pip install -r requirements.txt
   ```
   > *Note: If you have a dedicated GPU, install the CUDA version of `llama-cpp-python` for massive speed boosts!*

3. **Run the App:**
   ```bash
   python main.py
   ```

---

## 🛠️ Build Your Own EXE

We include an automated `build_exe.bat` script that uses PyInstaller to package the entire application into a portable directory.

1. Ensure all your downloaded `.gguf` models are inside the `llm/models` folder.
2. Run the build script:
   ```cmd
   .\build_exe.bat
   ```
3. The portable application will be generated inside the `dist\GhostBlaze` folder. Zip this folder and distribute it!

---

## 🖥️ User Interface Overview

GhostBlaze features two primary interfaces:
1. **The Terminal Dashboard**: View real-time system logs, manage your credentials Vault, install new models, and code new Skills directly via a built-in code editor.
2. **The Chat Interface**: Talk to your AI seamlessly. Features Markdown code-blocks with one-click "Run Code" integration, drag-and-drop image uploads, and real-time streaming output.

---

## 🤝 Contributing

We welcome community contributions! If you have a cool new Skill you built using the Dynamic Skill Creator, feel free to open a Pull Request to add it to the core `llm/skills` folder.

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
