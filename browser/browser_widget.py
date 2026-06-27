import os
import re
from urllib.parse import quote_plus
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QPushButton, QLineEdit, QWidget
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineSettings

import sys

def get_base_path():
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.abspath(os.path.dirname(os.path.dirname(__file__)))

class BrowserTitleBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setFixedHeight(50)
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #031427, stop:1 #0b1c30);
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            }
            QPushButton {
                background-color: transparent;
                color: #8d90a0;
                border: none;
                font-weight: 600;
                font-size: 13px;
                border-radius: 4px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: rgba(180, 197, 255, 0.15);
                color: #FFFFFF;
            }
            QPushButton:pressed {
                background-color: rgba(180, 197, 255, 0.05);
            }
            QPushButton#closeBtn:hover {
                background-color: #FF4C4C;
                color: white;
            }
            QLineEdit {
                background-color: rgba(0, 15, 33, 0.55);
                color: #d3e4fe;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 4px;
                padding: 6px 20px;
                font-size: 13px;
                font-family: 'Inter', sans-serif;
            }
            QLineEdit:focus {
                border: 1px solid #b4c5ff;
                background-color: rgba(0, 15, 33, 0.75);
            }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        layout.setSpacing(10)
        self.back_btn = QPushButton("◄")
        self.forward_btn = QPushButton("►")
        self.address_bar = QLineEdit()
        self.address_bar.setPlaceholderText("Search DuckDuckGo or enter URL...")
        self.go_btn = QPushButton("Go")
        self.switch_chat_btn = QPushButton("💬 Chat")
        self.switch_chat_btn.setStyleSheet("""
            QPushButton {
                font-family: 'Geist', sans-serif;
                font-size: 13px; 
                font-weight: 600;
                color: #b4c5ff; 
                padding: 6px 16px; 
                border-radius: 4px; 
                border: 1px solid rgba(180, 197, 255, 0.25);
                background-color: rgba(11, 28, 48, 0.4);
            }
            QPushButton:hover {
                color: #FFFFFF;
                background-color: rgba(180, 197, 255, 0.15);
                border: 1px solid #b4c5ff;
            }
        """)
        self.min_btn = QPushButton("—")
        self.max_btn = QPushButton("□")
        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("closeBtn")
        layout.addWidget(self.switch_chat_btn)
        layout.addSpacing(10)
        layout.addWidget(self.back_btn)
        layout.addWidget(self.forward_btn)
        layout.addWidget(self.address_bar)
        layout.addWidget(self.go_btn)
        layout.addSpacing(20)
        layout.addWidget(self.min_btn)
        layout.addWidget(self.max_btn)
        layout.addWidget(self.close_btn)
        self._is_dragging = False
        self._drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_dragging = True
            self._drag_pos = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._is_dragging and event.buttons() == Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._is_dragging = False

class BrowserWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("QWidget { background-color: #031427; border-radius: 12px; }")
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.title_bar = BrowserTitleBar(self)
        main_layout.addWidget(self.title_bar)

        profile = QWebEngineProfile.defaultProfile()
        profile.setHttpAcceptLanguage("en-US,en;q=0.9")
        profile.clearHttpCache()

        self.browser_view = QWebEngineView()
        self.browser_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True
        )
        main_layout.addWidget(self.browser_view)

        # Connections
        self.title_bar.back_btn.clicked.connect(self.browser_view.back)
        self.title_bar.forward_btn.clicked.connect(self.browser_view.forward)
        self.title_bar.address_bar.returnPressed.connect(self.navigate)
        self.title_bar.go_btn.clicked.connect(self.navigate)
        self.browser_view.urlChanged.connect(self.update_address_bar)
        self.browser_view.loadFinished.connect(self._on_load_finished)

        # Load initial config theme
        from config_manager import ConfigManager
        self.config_manager = ConfigManager()
        initial_theme = self.config_manager.get('theme', 'dark')
        self.set_theme(initial_theme)

        base_path = get_base_path()
        browser_home_path = 'file:///' + os.path.join(base_path, 'browser', 'browser_home.html').replace(os.sep, '/')
        self.title_bar.address_bar.setText(browser_home_path)
        self.navigate()

    def set_theme(self, theme):
        if theme == 'light':
            self.setStyleSheet("QWidget { background-color: #f0f4f9; border-radius: 12px; }")
            self.title_bar.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #e9eef6, stop:1 #f0f4f9);
                    border-top-left-radius: 12px;
                    border-top-right-radius: 12px;
                    border-bottom: 1px solid rgba(0, 0, 0, 0.1);
                }
                QPushButton {
                    background-color: transparent;
                    color: #5f6368;
                    border: none;
                    font-weight: 600;
                    font-size: 13px;
                    border-radius: 4px;
                    padding: 6px 14px;
                }
                QPushButton:hover {
                    background-color: rgba(0, 0, 0, 0.05);
                    color: black;
                }
                QPushButton:pressed {
                    background-color: rgba(0, 0, 0, 0.1);
                }
                QPushButton#closeBtn:hover {
                    background-color: #FF4C4C;
                    color: white;
                }
                QLineEdit {
                    background-color: #ffffff;
                    color: #1f1f1f;
                    border: 1px solid rgba(0, 0, 0, 0.15);
                    border-radius: 4px;
                    padding: 6px 20px;
                    font-size: 13px;
                    font-family: 'Inter', sans-serif;
                }
                QLineEdit:focus {
                    border: 1px solid #1a73e8;
                    background-color: #ffffff;
                }
            """)
            self.title_bar.switch_chat_btn.setStyleSheet("""
                QPushButton {
                    font-family: 'Geist', sans-serif;
                    font-size: 13px; 
                    font-weight: 600;
                    color: #1a73e8; 
                    padding: 6px 16px; 
                    border-radius: 4px; 
                    border: 1px solid rgba(26, 115, 232, 0.25);
                    background-color: rgba(255, 255, 255, 0.8);
                }
                QPushButton:hover {
                    color: #FFFFFF;
                    background-color: #1a73e8;
                    border: 1px solid #1a73e8;
                }
            """)
            self.browser_view.page().runJavaScript("document.body.classList.add('light-mode');")
        else:
            self.setStyleSheet("QWidget { background-color: #031427; border-radius: 12px; }")
            self.title_bar.setStyleSheet("""
                QFrame {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #031427, stop:1 #0b1c30);
                    border-top-left-radius: 12px;
                    border-top-right-radius: 12px;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
                }
                QPushButton {
                    background-color: transparent;
                    color: #8d90a0;
                    border: none;
                    font-weight: 600;
                    font-size: 13px;
                    border-radius: 4px;
                    padding: 6px 14px;
                }
                QPushButton:hover {
                    background-color: rgba(180, 197, 255, 0.15);
                    color: #FFFFFF;
                }
                QPushButton:pressed {
                    background-color: rgba(180, 197, 255, 0.05);
                }
                QPushButton#closeBtn:hover {
                    background-color: #FF4C4C;
                    color: white;
                }
                QLineEdit {
                    background-color: rgba(0, 15, 33, 0.55);
                    color: #d3e4fe;
                    border: 1px solid rgba(255, 255, 255, 0.08);
                    border-radius: 4px;
                    padding: 6px 20px;
                    font-size: 13px;
                    font-family: 'Inter', sans-serif;
                }
                QLineEdit:focus {
                    border: 1px solid #b4c5ff;
                    background-color: rgba(0, 15, 33, 0.75);
                }
            """)
            self.title_bar.switch_chat_btn.setStyleSheet("""
                QPushButton {
                    font-family: 'Geist', sans-serif;
                    font-size: 13px; 
                    font-weight: 600;
                    color: #b4c5ff; 
                    padding: 6px 16px; 
                    border-radius: 4px; 
                    border: 1px solid rgba(180, 197, 255, 0.25);
                    background-color: rgba(11, 28, 48, 0.4);
                }
                QPushButton:hover {
                    color: #FFFFFF;
                    background-color: rgba(180, 197, 255, 0.15);
                    border: 1px solid #b4c5ff;
                }
            """)
            self.browser_view.page().runJavaScript("document.body.classList.remove('light-mode');")

    def _on_load_finished(self, ok):
        if not ok: return
        url = self.browser_view.url().toString()
        if "browser_home.html" in url:
            theme = self.config_manager.get('theme', 'dark')
            if theme == 'light':
                self.browser_view.page().runJavaScript("document.body.classList.add('light-mode');")
            else:
                self.browser_view.page().runJavaScript("document.body.classList.remove('light-mode');")

    def navigate(self):
        url_text = self.title_bar.address_bar.text().strip()
        if not url_text: return
        is_url = re.match(r'^(https?://)?([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(/.*)?$', url_text)
        if not is_url and (" " in url_text or "." not in url_text):
            url = QUrl(f"https://duckduckgo.com/?q={quote_plus(url_text)}")
        else:
            if not url_text.startswith("http://") and not url_text.startswith("https://") and not url_text.startswith("file://"):
                url_text = "https://" + url_text
            url = QUrl(url_text)
        self.browser_view.setUrl(url)

    def update_address_bar(self, url):
        self.title_bar.address_bar.setText(url.toString())
        self.title_bar.address_bar.setCursorPosition(0)


