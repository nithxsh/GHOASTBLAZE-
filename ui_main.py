import os
import sys
import threading
import time
import json
import re
import asyncio
import uuid
from datetime import datetime
from bs4 import BeautifulSoup
from scanner import ScannerEngine
from config_manager import ConfigManager
from memory.history_manager import HistoryManager
from llm.llm_integration import LLMIntegrationManager
from ddgs import DDGS
from urllib.parse import quote_plus
from llama_cpp import Llama
from llama_cpp.llama_chat_format import MoondreamChatHandler

from PyQt6.QtCore import Qt, QUrl, pyqtSlot, QObject, QFile, QIODevice, QTextStream, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QFrame, QSplitter, QFileDialog, QStackedWidget, QLabel
)
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEngineScript, QWebEngineProfile, QWebEngineSettings


from api_bridge import ChatBridge, get_base_path
from browser.browser_widget import BrowserWidget
class ChatTitleBar(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setFixedHeight(35)
        self.setStyleSheet("""
            QFrame {
                background-color: transparent;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            }
            QPushButton {
                background-color: transparent;
                color: #8d90a0;
                border: none;
                font-family: 'Geist', sans-serif;
                font-weight: 600;
                font-size: 13px;
                border-radius: 4px;
                padding: 4px 10px;
                margin-top: 4px;
            }
            QPushButton:hover {
                background-color: rgba(180, 197, 255, 0.15);
                color: white;
            }
            QPushButton#closeBtn:hover {
                background-color: #E81123;
                color: white;
            }
            QPushButton#sidebarToggleBtn {
                font-size: 22px;
                font-weight: normal;
                margin-right: 5px;
                padding: 0px 8px;
                color: #b4c5ff;
            }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(5)
        
        self.toggle_sidebar_btn = QPushButton("≡")
        self.toggle_sidebar_btn.setObjectName("sidebarToggleBtn")
        
        from PyQt6.QtGui import QPixmap
        self.title_icon = QLabel()
        logo_path = os.path.join(get_base_path(), "assets", "logo.png")
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path).scaled(24, 24, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.title_icon.setPixmap(pixmap)
        
        self.title_label = QLabel("GhostBlaze")
        self.title_label.setStyleSheet("color: #ececec; font-size: 14px; font-weight: bold; padding-left: 2px;")
        
        layout.addWidget(self.toggle_sidebar_btn)
        layout.addWidget(self.title_icon)
        layout.addWidget(self.title_label)
        layout.addStretch()
        
        self.min_btn = QPushButton("—")
        self.max_btn = QPushButton("□")
        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("closeBtn")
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

class GhostBlazeApp(QMainWindow):
    def __init__(self, bridge):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(1100, 800)
        self.bridge = bridge

        self.central_widget = QWidget()
        # Transparent background so CSS glassmorphism works if we want, or a beautiful deep gradient!
        self.central_widget.setStyleSheet("""
            QWidget#mainWidget { 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #031427, stop:1 #000f21); 
                border-radius: 12px; 
                border: 1px solid rgba(255, 255, 255, 0.08);
            }
        """)
        self.central_widget.setObjectName("mainWidget")
        self.setCentralWidget(self.central_widget)
        main_layout = QVBoxLayout(self.central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)

        # Chat View (Index 0)
        self.chat_container = QWidget()
        chat_layout = QVBoxLayout(self.chat_container)
        chat_layout.setContentsMargins(0, 0, 0, 0)
        chat_layout.setSpacing(0)
        
        self.title_bar = ChatTitleBar(self.chat_container)
        chat_layout.addWidget(self.title_bar)
        
        self.chat_view = QWebEngineView()
        self.chat_view.page().profile().clearHttpCache()
        self.chat_view.page().setBackgroundColor(Qt.GlobalColor.transparent)
        chat_layout.addWidget(self.chat_view)
        
        self.stacked_widget.addWidget(self.chat_container)

        # Browser View (Index 1)
        self.browser_widget = BrowserWidget()
        self.stacked_widget.addWidget(self.browser_widget)
        
        # Override browser title bar buttons to control main app
        self.browser_widget.title_bar.close_btn.clicked.connect(self.close_app)
        self.browser_widget.title_bar.min_btn.clicked.connect(self.showMinimized)
        self.browser_widget.title_bar.max_btn.clicked.connect(self.toggle_maximize)
        self.browser_widget.title_bar.switch_chat_btn.clicked.connect(self.switchToChat)

        # Bridge
        self.bridge.set_views(self.chat_view, self)
        self.bridge.browser_navigate_signal.connect(self._on_browser_navigate)
        self.bridge.browser_read_signal.connect(self._on_browser_read)
        self.bridge.arms_automation_signal.connect(self._on_arms_automation)
        self.channel = QWebChannel()
        self.channel.registerObject("chatBridge", self.bridge)
        self.chat_view.page().setWebChannel(self.channel)

        self.inject_web_channel(self.chat_view)

        # Connections
        self.title_bar.close_btn.clicked.connect(self.close_app)
        self.title_bar.min_btn.clicked.connect(self.showMinimized)
        self.title_bar.max_btn.clicked.connect(self.toggle_maximize)
        self.title_bar.toggle_sidebar_btn.clicked.connect(self.toggle_sidebar)

        # Load URLs and Theme
        base_path = get_base_path()
        html_path = 'file:///' + os.path.join(base_path, 'frontend', 'index.html').replace(os.sep, '/')
        self.chat_view.setUrl(QUrl(html_path))
        
        initial_theme = self.bridge._config_manager.get('theme', 'dark')
        self.update_theme(initial_theme)
        
        self.chat_view.loadFinished.connect(self._on_chat_load_finished)

    def close_app(self):
        self.close()

    def switchToBrowser(self):
        self.stacked_widget.setCurrentIndex(1)
        
    def switchToChat(self):
        self.stacked_widget.setCurrentIndex(0)
        self.chat_view.page().runJavaScript("switchNav('chat')")

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def _on_browser_navigate(self, query_or_url):
        self.switchToBrowser()
        self.browser_widget.title_bar.address_bar.setText(query_or_url)
        self.browser_widget.navigate()

    def _on_browser_read(self):
        def _callback(text):
            self.bridge.browser_read_response_signal.emit(text)
        self.browser_widget.browser_view.page().toPlainText(_callback)

    def _on_arms_automation(self):
        import memory.vault_manager as vault_manager
        from PyQt6.QtWebEngineCore import QWebEnginePage
        from PyQt6.QtCore import QTimer
        
        creds = vault_manager.get_credentials("arms")
        if not creds:
            self.chat_view.page().runJavaScript("addMessage('GhostBlaze', 'Could not find ARMS credentials.');")
            return
            
        username = creds.get('username', '')
        password = creds.get('password', '')
        
        # Create a hidden background page
        self.hidden_page = QWebEnginePage(self)
        
        # NOTE: Placeholders for the actual ARMS URL and HTML elements
        # User needs to provide the real URL and HTML IDs
        arms_login_url = "https://arms.sse.saveetha.com/" 
        
        def handle_login_finished(ok):
            if not ok:
                self.chat_view.page().runJavaScript("addMessage('GhostBlaze', 'Failed to load ARMS login page.');")
                return
            
            # Inject JS to fill and submit the login form
            # Placeholder IDs: #username, #password, #loginBtn
            js_login = f"""
                document.querySelector('#txtusername').value = '{username}';
                document.querySelector('#txtpassword').value = '{password}';
                document.querySelector('#btnlogin').click();
            """
            self.hidden_page.runJavaScript(js_login)
            
            # Disconnect the old loadFinished signal
            self.hidden_page.loadFinished.disconnect(handle_login_finished)
            
            # Connect a new one to handle the dashboard load
            def handle_dashboard_finished(ok):
                if not ok:
                    self.chat_view.page().runJavaScript("addMessage('GhostBlaze', 'Failed to load ARMS dashboard.');")
                    return
                
                # We need to navigate to the attendance report page!
                self.hidden_page.loadFinished.disconnect(handle_dashboard_finished)
                
                def handle_attendance_finished(ok2):
                    if not ok2:
                        self.chat_view.page().runJavaScript("addMessage('GhostBlaze', 'Failed to load Attendance Report page.');")
                        return
                    
                    # Scrape attendance using a robust table row search
                    js_scrape = """
                        var results = [];
                        var rows = document.querySelectorAll('tr');
                        if (rows.length > 0) {
                            rows.forEach(r => {
                                var t = r.innerText.trim().replace(/\\n/g, ' | ');
                                if (t.includes('%')) {
                                    results.push(t);
                                }
                            });
                        }
                        if (results.length === 0) {
                            var text = document.body.innerText;
                            var matches = [...text.matchAll(/.{0,30}\\d+(\\.\\d+)?\\s*%/g)];
                            results = matches.map(m => m[0].trim().replace(/\\n/g, ' '));
                        }
                        var unique = [...new Set(results)];
                        unique.length > 0 ? '\\n- ' + unique.join('\\n- ') : 'No attendance data found.';
                    """
                    def js_callback(result):
                        import json
                        import student_manager
                        
                        diff_msg = student_manager.compare_and_update("ARMS", "Attendance", result)
                        
                        if diff_msg is None:
                            final_text = f"I successfully logged into ARMS. **No changes** in your attendance since the last check.\\n\\nCurrent Breakdown:\\n{result}"
                        else:
                            final_text = f"I successfully logged into ARMS. **Changes Detected!**\\n\\n{diff_msg}\\n\\nCurrent Breakdown:\\n{result}"
                            
                        safe_msg = json.dumps(final_text)
                        self.chat_view.page().runJavaScript(f"addMessage('GhostBlaze', {safe_msg});")
                        
                        # Cleanup the hidden page
                        self.hidden_page.deleteLater()
                        self.hidden_page = None
                    
                    # Wait a bit longer for data to load
                    QTimer.singleShot(4000, lambda: self.hidden_page.runJavaScript(js_scrape, js_callback))

                self.hidden_page.loadFinished.connect(handle_attendance_finished)
                self.hidden_page.load(QUrl("https://arms.sse.saveetha.com/StudentPortal/AttendanceReport.aspx"))

            self.hidden_page.loadFinished.connect(handle_dashboard_finished)

        self.hidden_page.loadFinished.connect(handle_login_finished)
        self.hidden_page.load(QUrl(arms_login_url))

    def toggle_sidebar(self):
        self.chat_view.page().runJavaScript("toggleSidebar()")

    def inject_web_channel(self, view):
        qwebchannel_js = QFile(":/qtwebchannel/qwebchannel.js")
        if qwebchannel_js.open(QIODevice.OpenModeFlag.ReadOnly):
            source = QTextStream(qwebchannel_js).readAll()
            qwebchannel_js.close()
            script_channel = QWebEngineScript()
            script_channel.setSourceCode(source)
            script_channel.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
            script_channel.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
            view.page().profile().scripts().insert(script_channel)

        init_script = QWebEngineScript()
        init_script.setSourceCode("""
            (function() {
                function init() {
                    if (typeof qt !== 'undefined') {
                        new QWebChannel(qt.webChannelTransport, function(channel) {
                            window.chatBridge = channel.objects.chatBridge;
                            window.pywebview = {
                                api: {
                                    send_message: (text, model_id, web_search, image_data) => window.chatBridge.proxy_send_message(JSON.stringify({text, model_id, web_search, image_data})),
                                    open_file_dialog: (type) => new Promise(resolve => window.chatBridge.proxy_open_file_dialog(type, res => resolve(JSON.parse(res)))),
                                    check_model_exists: (model_id) => new Promise(resolve => window.chatBridge.proxy_check_model_exists(model_id, resolve)),
                                    download_model: (model_id) => window.chatBridge.proxy_download_model(model_id),
                                    new_chat: () => window.chatBridge.proxy_new_chat(),
                                    load_session: (id) => window.chatBridge.proxy_load_session(id),
                                    toggle_pin: (id) => window.chatBridge.proxy_toggle_pin(id),
                                    rename_session: (id, name) => window.chatBridge.proxy_rename_session(id, name),
                                    share_session: (id) => window.chatBridge.proxy_share_session(id),
                                    add_to_notebook: (id) => window.chatBridge.proxy_add_to_notebook(id),
                                    delete_session: (id) => window.chatBridge.proxy_delete_session(id),
                                    merge_with_current: (id) => window.chatBridge.proxy_merge_with_current(id),
                                    set_theme: (theme) => window.chatBridge.proxy_set_theme(theme),
                                    get_theme: () => new Promise(resolve => window.chatBridge.proxy_get_theme(resolve)),
                                    feedback_tone: (type, text) => window.chatBridge.proxy_feedback_tone(type, text),
                                    open_settings: () => window.chatBridge.proxy_open_settings(),
                                    update_sidebar: () => window.chatBridge.proxy_update_sidebar(),
                                    open_browser: () => window.chatBridge.proxy_open_browser(),
                                    switch_to_chat: () => window.chatBridge.proxy_switch_to_chat(),
                                    check_onboarding: () => new Promise(resolve => window.chatBridge.proxy_check_onboarding(res => resolve(res))),
                                    get_onboarding: () => new Promise(resolve => window.chatBridge.proxy_get_onboarding(res => resolve(JSON.parse(res)))),
                                    save_onboarding: (payload) => window.chatBridge.proxy_save_onboarding(payload),
                                    get_tool_settings: () => new Promise(resolve => window.chatBridge.proxy_get_tool_settings(res => resolve(JSON.parse(res)))),
                                    save_tool_settings: (payload) => window.chatBridge.proxy_save_tool_settings(JSON.stringify(payload)),
                                    stop_generation: () => window.chatBridge.proxy_stop_generation(),
                                    execute_python: (code) => new Promise(resolve => window.chatBridge.proxy_execute_python(code, res => resolve(JSON.parse(res)))),
                                    get_vault: () => new Promise(resolve => window.chatBridge.proxy_get_vault(res => resolve(JSON.parse(res)))),
                                    save_vault: (service, username, password) => new Promise(resolve => window.chatBridge.proxy_save_vault(service, username, password, res => resolve(res))),
                                    delete_vault: (service) => new Promise(resolve => window.chatBridge.proxy_delete_vault(service, res => resolve(res))),
                                    proxy_get_available_skills: () => new Promise(resolve => window.chatBridge.proxy_get_available_skills(res => resolve(res))),
                                    proxy_create_skill: (name, code) => new Promise(resolve => window.chatBridge.proxy_create_skill(name, code, res => resolve(res))),
                                    proxy_get_dashboard_stats: () => new Promise(resolve => window.chatBridge.proxy_get_dashboard_stats(res => resolve(res))),
                                    proxy_get_deleted_items: () => new Promise(resolve => window.chatBridge.proxy_get_deleted_items(res => resolve(res))),
                                    proxy_restore_deleted_item: (id) => new Promise(resolve => window.chatBridge.proxy_restore_deleted_item(id, res => resolve(res))),
                                    proxy_permanently_delete_item: (id) => new Promise(resolve => window.chatBridge.proxy_permanently_delete_item(id, res => resolve(res))),
                                    proxy_empty_recycle_bin: () => new Promise(resolve => window.chatBridge.proxy_empty_recycle_bin(res => resolve(res)))
                                }
                            };
                            var event = new CustomEvent('pywebviewready');
                            window.dispatchEvent(event);
                        });
                    }
                }
                if (document.readyState === 'loading') {
                    document.addEventListener('DOMContentLoaded', init);
                } else {
                    init();
                }
            })();
        """)
        init_script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        init_script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        view.page().profile().scripts().insert(init_script)

    def _on_chat_load_finished(self, ok):
        if ok:
            theme = self.bridge._config_manager.get('theme', 'dark')
            self.update_theme(theme)
            self.bridge.proxy_update_sidebar()

    def update_theme(self, theme):
        if theme == 'light':
            self.central_widget.setStyleSheet("""
                QWidget#mainWidget { 
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #f0f4f9, stop:1 #e9eef6); 
                    border-radius: 12px; 
                    border: 1px solid rgba(0, 0, 0, 0.1);
                }
            """)
            self.title_bar.setStyleSheet("""
                QFrame {
                    background-color: transparent;
                    border-top-left-radius: 12px;
                    border-top-right-radius: 12px;
                    border-bottom: 1px solid rgba(0, 0, 0, 0.05);
                }
                QPushButton {
                    background-color: transparent;
                    color: #5f6368;
                    border: none;
                    font-family: 'Geist', sans-serif;
                    font-weight: 600;
                    font-size: 13px;
                    border-radius: 4px;
                    padding: 4px 10px;
                    margin-top: 4px;
                }
                QPushButton:hover {
                    background-color: rgba(0, 0, 0, 0.05);
                    color: black;
                }
                QPushButton#closeBtn:hover {
                    background-color: #E81123;
                    color: white;
                }
                QPushButton#sidebarToggleBtn {
                    font-size: 22px;
                    font-weight: normal;
                    margin-right: 5px;
                    padding: 0px 8px;
                    color: #1a73e8;
                }
            """)
            self.title_bar.title_label.setStyleSheet("color: #1f1f1f; font-size: 14px; font-weight: bold; padding-left: 2px;")
            self.browser_widget.set_theme('light')
            self.chat_view.page().runJavaScript("document.body.classList.add('light-mode');")
        else:
            self.central_widget.setStyleSheet("""
                QWidget#mainWidget { 
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #031427, stop:1 #000f21); 
                    border-radius: 12px; 
                    border: 1px solid rgba(255, 255, 255, 0.08);
                }
            """)
            self.title_bar.setStyleSheet("""
                QFrame {
                    background-color: transparent;
                    border-top-left-radius: 12px;
                    border-top-right-radius: 12px;
                    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
                }
                QPushButton {
                    background-color: transparent;
                    color: #8d90a0;
                    border: none;
                    font-family: 'Geist', sans-serif;
                    font-weight: 600;
                    font-size: 13px;
                    border-radius: 4px;
                    padding: 4px 10px;
                    margin-top: 4px;
                }
                QPushButton:hover {
                    background-color: rgba(180, 197, 255, 0.15);
                    color: white;
                }
                QPushButton#closeBtn:hover {
                    background-color: #E81123;
                    color: white;
                }
                QPushButton#sidebarToggleBtn {
                    font-size: 22px;
                    font-weight: normal;
                    margin-right: 5px;
                    padding: 0px 8px;
                    color: #b4c5ff;
                }
            """)
            self.title_bar.title_label.setStyleSheet("color: #ececec; font-size: 14px; font-weight: bold; padding-left: 2px;")
            self.browser_widget.set_theme('dark')
            self.chat_view.page().runJavaScript("document.body.classList.remove('light-mode');")

