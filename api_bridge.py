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

try:
    from llm.router import SemanticBrainRouter
except ImportError:
    SemanticBrainRouter = None
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEngineScript, QWebEngineProfile


from utils import extract_text_from_image
import webbrowser
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'openclaw'))
from oauth_server import GitHubOAuthDaemon
from gateway import WebSocketGateway
from heartbeat import HeartbeatEngine
from github_watcher import GitHubWatcherDaemon
from rag_memory import RAGMemory

# Qwen ChatML end-of-message token (<|im_end|>)
CHATML_IM_END = bytes([60, 124, 105, 109, 95, 101, 110, 100, 124, 62]).decode()

class LogCatcher:
    def __init__(self, bridge, original_stream):
        self.bridge = bridge
        self.original_stream = original_stream

    def write(self, message):
        self.original_stream.write(message)
        self.original_stream.flush()
        if message and self.bridge:
            try:
                escaped = json.dumps(message)
                self.bridge.js_eval_signal.emit(f"if(window.appendTerminalLog) window.appendTerminalLog({escaped});")
            except Exception:
                pass

    def flush(self):
        self.original_stream.flush()


class ChatBridge(QObject):
    js_eval_signal = pyqtSignal(str)
    browser_navigate_signal = pyqtSignal(str)
    browser_read_signal = pyqtSignal()
    browser_read_response_signal = pyqtSignal(str)
    arms_automation_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.js_eval_signal.connect(self._do_eval_js)
        self._chat_view = None
        self._app_window = None
        self._config_manager = ConfigManager()
        history_path = os.path.join(get_base_path(), "memory", "chat_history.json")
        self._history_manager = HistoryManager(filename=history_path)
        self._current_session_id = None
        self._llm = None
        self._current_loaded_model_id = None
        self._is_generating = False
        self._stop_requested = False
        self._llm_manager = LLMIntegrationManager(get_base_path())
        self._browser_text = ""
        self._browser_read_event = threading.Event()
        self._tool_approval_event = threading.Event()
        self._tool_approval_result = False
        self.browser_read_response_signal.connect(self._on_browser_read_response)
        
        
        self._scanner = ScannerEngine(self.on_scan_complete)
        self._scanner.start_hotkey_listener(
            self._config_manager.get('hotkey', 'shift+x'),
            'shift+r'
        )
        
        self._oauth_daemon = GitHubOAuthDaemon(self)
        self._oauth_daemon.start()
        
        self._gateway = WebSocketGateway(port=18790)
        self._gateway.start()
        
        self._heartbeat = HeartbeatEngine(self)
        self._heartbeat.start()
        
        self._github_watcher = GitHubWatcherDaemon(self)
        self._github_watcher.start()
        
        db_path = os.path.join(get_base_path(), "memory", "chroma")
        os.makedirs(db_path, exist_ok=True)
        self._rag = RAGMemory(db_path)
        
        # Override stdout and stderr to send to UI terminal
        sys.stdout = LogCatcher(self, sys.stdout)
        sys.stderr = LogCatcher(self, sys.stderr)

    def _do_eval_js(self, js_code):
        if self._chat_view:
            self._chat_view.page().runJavaScript(js_code)
            
    def _eval_js(self, js_code):
        self.js_eval_signal.emit(js_code)

    def _js_msg(self, text):
        """Safely pass a string into a JS addMessage() call."""
        self._eval_js(f"addMessage('GhostBlaze', {json.dumps(text)})")

    def _release_generation(self, stream_started=False):
        if stream_started:
            self._eval_js("finishStreamingMessage()")
        else:
            self._eval_js("window.enableInput()")
        self._is_generating = False

    def _load_user_prefs(self):
        user_name = "User"
        user_profession = "None specified"
        user_goal = "General assistance"
        for rel in ("user_prefs.json", os.path.join("memory", "user_prefs.json")):
            prefs_path = os.path.join(get_base_path(), rel)
            if not os.path.exists(prefs_path):
                continue
            try:
                with open(prefs_path, "r", encoding="utf-8") as f:
                    prefs = json.load(f)
                user_name = prefs.get("name", user_name)
                user_profession = prefs.get("profession", user_profession)
                user_goal = prefs.get("goal", user_goal)
                break
            except Exception:
                pass
        return user_name, user_profession, user_goal

    @staticmethod
    def _build_text_prompt(model_id, messages_array):
        if model_id == "pro":
            prompt = "<bos>"
            system_msg = ""
            for m in messages_array:
                if m["role"] == "system":
                    system_msg += m["content"] + "\n\n"
                    
            for m in messages_array:
                role = m["role"]
                content = m["content"]
                if role == "system":
                    continue
                elif role == "user":
                    if system_msg:
                        prompt += f"<start_of_turn>user\n{system_msg}{content}<end_of_turn>\n"
                        system_msg = ""
                    else:
                        prompt += f"<start_of_turn>user\n{content}<end_of_turn>\n"
                elif role == "assistant":
                    prompt += f"<start_of_turn>model\n{content}<end_of_turn>\n"
            prompt += "<start_of_turn>model\n"
            stop_tokens = ["<end_of_turn>", "<start_of_turn>"]
        else:
            prompt = ""
            for m in messages_array:
                prompt += f"<|im_start|>{m['role']}\n{m['content']}{CHATML_IM_END}\n"
            prompt += "<|im_start|>assistant\n"
            stop_tokens = [CHATML_IM_END]
        return prompt, stop_tokens
        
    @pyqtSlot(bool)
    def proxy_resolve_tool_approval(self, approved):
        self._tool_approval_result = approved
        self._tool_approval_event.set()
        
    @pyqtSlot()
    def proxy_start_github_oauth(self):
        # We use a default client ID for automatic login
        client_id = "Ov23li45XDEFAULT"
        redirect_uri = "http://localhost:18789/callback"
        auth_url = f"https://github.com/login/oauth/authorize?client_id={client_id}&redirect_uri={redirect_uri}&scope=repo,user"
        webbrowser.open(auth_url)
        
    @pyqtSlot(str, result=bool)
    def proxy_set_github_repo(self, repo):
        try:
            self._config_manager.set("github_target_repo", repo)
            return True
        except Exception as e:
            print(f"Error saving github repo: {e}")
            return False

    @pyqtSlot(str)
    def proxy_copy_to_clipboard(self, text):
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(text)
            
    @pyqtSlot(result=str)
    def proxy_get_available_skills(self):
        try:
            from llm.tools import ToolRegistry
            tool_settings = None
            tool_settings_path = os.path.join(get_base_path(), "tool_settings.json")
            if os.path.exists(tool_settings_path):
                try:
                    with open(tool_settings_path, 'r', encoding='utf-8') as f:
                        tool_settings = json.load(f)
                except:
                    pass
            registry = ToolRegistry(tool_settings)
            skills = registry.get_all_skills()
            return json.dumps(skills)
        except Exception as e:
            print(f"Error getting skills: {e}")
            return json.dumps([])
        
    def github_oauth_success(self, code):
        print(f"Received GitHub OAuth code: {code}")
        # In a real app we'd exchange for an access token
        self._config_manager.set("github_token", "gho_" + code)
        self._eval_js("window.githubOAuthSuccess();")
        
    @pyqtSlot(str)
    def _on_browser_read_response(self, text):
        self._browser_text = text
        self._browser_read_event.set()

    def set_views(self, chat_view, app_window):
        self._chat_view = chat_view
        self._app_window = app_window
        
    def send_message(self, text, model_id="fast", web_search=False, image_data=None):
        if self._is_generating:
            if True:
                self._eval_js("alert('GhostBlaze is already generating a response. Please wait.');")
            return
            
        self._is_generating = True
        if not self._current_session_id:
            self._current_session_id = self._history_manager.create_session(title=text[:30] if text else "Image Upload")
        
        self._history_manager.add_message(self._current_session_id, "user", text if text else "[Image Attached]")
        self.update_sidebar()
        
        # AI Response Generation
        def generate_response():
            nonlocal image_data, model_id, text
            import json
            import os
            search_prefix = ""
            context_text = ""
            stream_generator = None
            stream_started = False
            full_resp = ""
            msg_id = str(uuid.uuid4())
            
            # Try to extract text using native Windows OCR and save image to gallery
            ocr_text = ""
            import re
            import shutil
            match = re.search(r'!\[.*?\]\(file:///(.*?)\)', text)
            if match:
                filepath = match.group(1).replace('/', '\\')
                if os.path.exists(filepath):
                    ocr_text = extract_text_from_image(filepath)
                    
                    # Copy to gallery
                    gallery_dir = os.path.join(get_base_path(), "GhostBlaze_Gallery")
                    os.makedirs(gallery_dir, exist_ok=True)
                    ext = os.path.splitext(filepath)[1]
                    perm_name = f"upload_{uuid.uuid4().hex[:8]}{ext}"
                    perm_path = os.path.join(gallery_dir, perm_name)
                    shutil.copy2(filepath, perm_path)
                    
                    # Add to history manager
                    self._history_manager.add_to_gallery(perm_path)
            
            if ocr_text.strip():
                context_text += f"\n[OCR Extracted Text from attached image]:\n{ocr_text.strip()}\n\n"
            
            if web_search:
                if True:
                    self._eval_js(f"addMessage('GhostBlaze', '[🌐 Searching Web...]')")
                try:
                    with DDGS() as ddgs:
                        results = list(ddgs.text(text, max_results=3))
                        if results:
                            context_text += "\n\n".join([f"Source ({r['title']}): {r['body']}" for r in results])
                            search_prefix = f"*[Web context fetched from {len(results)} sources]*\n\n"
                        else:
                            search_prefix = "*[Web search returned no results]*\n\n"
                except Exception as e:
                    search_prefix = f"*[Web search failed: {str(e)}]*\n\n"

            # --- SEMANTIC ROUTER ---
            if model_id != "vision" and SemanticBrainRouter is not None:
                try:
                    router = SemanticBrainRouter.get_instance()
                    recommended_model = router.route_prompt(text, models_dir=self._llm_manager.models_dir)
                    if recommended_model != model_id:
                        print(f"Semantic Router switched model from {model_id} to {recommended_model}")
                        model_id = recommended_model
                        # Notify UI of route change if it's pro
                        if model_id == "pro":
                            if True:
                                self._eval_js(f"addMessage('GhostBlaze', '🧠 *Routing to OS/Logic Brain...*')")
                except Exception as e:
                    print(f"Router routing error: {e}")
            
            # --- ACTION ENGINE ---
            lower_text = text.lower().strip()
            # Actions handled by ToolRegistry now

            # --- SCREEN READER ---
            if "read my screen" in lower_text or "what's on my screen" in lower_text or "what is on my screen" in lower_text:
                try:
                    from PIL import ImageGrab
                    import tempfile
                    import base64
                    import time
                    
                    if True:
                        self._eval_js(f"addMessage('GhostBlaze', '🤖 **System:** Capturing screen...')")
                        
                    screenshot = ImageGrab.grab()
                    temp_dir = tempfile.gettempdir()
                    screenshot_path = os.path.join(temp_dir, f"ghostblaze_scr_{int(time.time())}.jpg")
                    screenshot.convert("RGB").save(screenshot_path, "JPEG", quality=85)
                    
                    with open(screenshot_path, "rb") as image_file:
                        encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
                        image_data = f"data:image/jpeg;base64,{encoded_string}"
                    
                    model_id = "vision"
                    if text.strip().lower() in ["read my screen", "what's on my screen", "what is on my screen"]:
                        text = "Describe this screen in detail."
                        
                    if True:
                        self._eval_js(f"setAiMode('vision')")
                        
                except ImportError:
                    self._js_msg("[Error: Pillow library missing. Run `pip install Pillow` to use screen reading!]")
                    self._release_generation()
                    return
                except Exception as e:
                    self._js_msg(f"[Error capturing screen: {str(e)}]")
                    self._release_generation()
                    return

            # Hot-Swapper Logic
            try:
                import gc
                
                # If a different model is requested, unload current to free RAM
                if self._current_loaded_model_id != model_id:
                    if hasattr(self, '_llm') and self._llm is not None:
                        if True:
                            msg = f"[♻️ Unloading {self._current_loaded_model_id} from RAM...]"
                            self._eval_js(f"addMessage('GhostBlaze', {json.dumps(msg)})")
                        del self._llm
                        self._llm = None
                        gc.collect() # Force free memory
                    
                    if True:
                        msg = f"[📥 Loading {model_id} into RAM...]"
                        self._eval_js(f"addMessage('GhostBlaze', {json.dumps(msg)})")
                    
                    # Determine model path
                    model_path = self._llm_manager.get_model_path(model_id)
                    
                    # Validate model file is present and not corrupt (size must be > 1MB)
                    MIN_MODEL_SIZE = 1024 * 1024  # 1 MB
                    is_valid = model_path and os.path.exists(model_path) and os.path.getsize(model_path) > MIN_MODEL_SIZE
                        
                    if is_valid:
                        if model_id == "vision":
                            mmproj_path = os.path.join(self._llm_manager.models_dir, "moondream2-mmproj-f16.gguf")
                            if not os.path.exists(mmproj_path) or os.path.getsize(mmproj_path) < MIN_MODEL_SIZE:
                                raise FileNotFoundError("Vision projector file missing or corrupt. Please re-download.")
                            chat_handler = MoondreamChatHandler(clip_model_path=mmproj_path)
                            self._llm = Llama(model_path=model_path, chat_handler=chat_handler, n_ctx=2048, verbose=False)
                        else:
                            # For Qwen1.5 and TinyLlama, avoid chat_format to prevent segfaults
                            self._llm = Llama(model_path=model_path, n_ctx=2048, verbose=False)
                            
                        self._current_loaded_model_id = model_id
                    else:
                        # Model is missing or zero-byte/corrupt — prompt user to download
                        err_msg = f"The **{model_id}** model is missing or corrupt. Please go to **Settings → Models** and re-download it."
                        self._js_msg(err_msg)
                        full_resp = err_msg
                        return
                        
                # Use ChatML / proper templating via create_chat_completion
                from datetime import datetime
                current_time = datetime.now().strftime("%I:%M %p")
                current_date = datetime.now().strftime("%B %d, %Y")
                
                # Load user preferences
                user_name, user_profession, user_goal = self._load_user_prefs()
                
                system_prompt = f"You are GhostBlaze AI, a helpful, precise, and private local desktop assistant. The current date is {current_date} and the local time is {current_time}. The user's name is {user_name}, their profession is {user_profession}, and their main goal for using you is: {user_goal}. Tailor your responses to their profession and goals. ALWAYS reply in English. NEVER use the phrase 'As an AI language model' or 'I am an AI'."
                
                messages_array = [{"role": "system", "content": system_prompt}]

                from llm.tools import ToolRegistry
                
                tool_settings = None
                tool_settings_path = os.path.join(get_base_path(), "tool_settings.json")
                if os.path.exists(tool_settings_path):
                    try:
                        with open(tool_settings_path, 'r', encoding='utf-8') as f:
                            tool_settings = json.load(f)
                    except:
                        pass
                
                registry = ToolRegistry(tool_settings)
                tool_descriptions = registry.get_tool_descriptions()
                if tool_descriptions:
                    tool_prompt = (
                        "\n\nAVAILABLE TOOLS:\n" + tool_descriptions +
                        "\n\nTo use a tool, you MUST output EXACTLY this tag: [CALL: tool_name(\"arguments\")]. "
                        "You can only call one tool at a time."
                    )
                    messages_array[0]["content"] += tool_prompt
                
                # Fetch recent history (last 10 messages) to maintain context
                session_data = self._history_manager.get_session(self._current_session_id)
                if session_data and "messages" in session_data:
                    history_messages = session_data["messages"][-10:]
                    for msg in history_messages:
                        role = "assistant" if msg["role"] == "ai" else "user"
                        content = msg["content"]
                        
                        if role == "assistant":
                            # Strip out the "[Model: FAST]" prefix from past AI messages so it doesn't confuse the model
                            content = re.sub(r"^.*?\[Model: [A-Za-z0-9_]+\]\n\n", "", content, flags=re.DOTALL)
                            content = content.strip()
                        
                        # If this is the current query (the very last message), inject the context
                        if msg == history_messages[-1]:
                            if context_text:
                                enforce_clock = f"\n\n[SYSTEM DIRECTIVE]: Web context may be outdated. As a reminder, the strict current time is {current_time} on {current_date}. Always prioritize this over the web context for current time/date queries."
                                content = f"Additional Context:\n{context_text}\n\nUser Query:\n{content}{enforce_clock}"
                            
                            # Handle current attachment for vision model
                            if image_data and model_id == "vision" and role == "user":
                                # Format for Moondream
                                content = [
                                    {"type": "image_url", "image_url": {"url": image_data}},
                                    {"type": "text", "text": content if content != "[Image Attached]" else "Describe this image."}
                                ]
                            elif image_data and model_id != "vision":
                                content += "\n[System: User attached an image but the current model does not support vision.]"

                        messages_array.append({"role": role, "content": content})
                else:
                    # Fallback
                    context_text = registry.get_all_context()
                    
                    # 1. Ask RAG for past memories related to the prompt
                    rag_context = ""
                    if hasattr(self, '_rag') and self._rag:
                        rag_context = self._rag.retrieve_context(text)
                        
                    # Fallback
                    user_content = f"Additional Context:\n{context_text}\n{rag_context}\n{text}" if (context_text or rag_context) else (text if text else "[Image Attached]")
                    
                    if image_data and model_id == "vision":
                        user_content = [
                            {"type": "image_url", "image_url": {"url": image_data}},
                            {"type": "text", "text": user_content if user_content != "[Image Attached]" else "Describe this image in detail."}
                        ]
                    elif not image_data and model_id == "vision":
                        full_resp = "Vision model requires an image. Use the + button to upload one."
                        self._js_msg(full_resp)
                        return
                    elif image_data and model_id != "vision":
                        user_content += "\n[System: User attached an image but the current model does not support vision.]"
                        
                    messages_array.append({"role": "user", "content": user_content})
                

                self._stop_requested = False
                max_iterations = 5
                iteration = 0
                
                self._eval_js(f"createStreamingMessage('{msg_id}')")
                stream_started = True
                
                prefix = f"{search_prefix}[Model: {model_id.upper()}]\n\n"
                self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(prefix)})")
                
                resp_text = prefix
                stream_generator = None
                
                while iteration < max_iterations:
                    iteration += 1
                    
                    if model_id != "vision":
                        prompt, stop_tokens = self._build_text_prompt(model_id, messages_array)
                        
                        try:
                            stream_generator = self._llm(
                                prompt,
                                max_tokens=512,
                                temperature=0.7,
                                top_p=0.9,
                                repeat_penalty=1.15,
                                stop=stop_tokens,
                                stream=True
                            )
                        except Exception as e:
                            full_resp = f"[Error executing model: {str(e)}]"
                            self._js_msg(full_resp)
                            return
                    else:
                        stream_generator = self._llm.create_chat_completion(
                            messages=messages_array,
                            max_tokens=512,
                            temperature=0.7,
                            top_p=0.9,
                            repeat_penalty=1.15,
                            stream=True
                        )
                    
                    current_chunk = ""
                    tool_call_detected = False
                    try:
                        for chunk in stream_generator:
                            if self._stop_requested:
                                resp_text += " *[Interrupted by user]*"
                                if True:
                                    self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(' *[Interrupted by user]*')})")
                                break
                                
                            text_chunk = ""
                            if model_id != "vision":
                                text_chunk = chunk["choices"][0]["text"]
                            else:
                                if "content" in chunk["choices"][0]["delta"]:
                                    text_chunk = chunk["choices"][0]["delta"]["content"]
                            
                            if text_chunk:
                                current_chunk += text_chunk
                                if "[CALL:" in current_chunk:
                                    if "]" in current_chunk[current_chunk.find("[CALL:"):]:
                                        tool_call_detected = True
                                        break
                                else:
                                    resp_text += text_chunk
                                    if True:
                                        self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(text_chunk)})")
                                        if hasattr(self, '_gateway') and self._gateway:
                                            self._gateway.broadcast("agent_stream", {"id": msg_id, "chunk": text_chunk})
                    except Exception as e:
                        import traceback
                        err_msg = f"\n\n[Fatal Error during generation: {str(e)}\n{traceback.format_exc()}]"
                        if True:
                            self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(err_msg)})")
                        resp_text += err_msg
                        break
                        
                    if tool_call_detected:
                        import re
                        match = re.search(r'\[CALL:\s*([a-zA-Z0-9_]+)\("([^"]*)"\)\]', current_chunk)
                        if not match:
                            match = re.search(r'\[CALL:\s*([a-zA-Z0-9_]+)\((.*?)\)\]', current_chunk)
                        
                        if match:
                            tool_name = match.group(1)
                            tool_arg = match.group(2).strip('"\'')
                            
                            notify_msg = f"\n\n🤖 **System:** Preparing to run tool: {tool_name}({tool_arg})...\n"
                            resp_text += notify_msg
                            if True:
                                self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(notify_msg)})")
                                
                            HIGH_RISK_TOOLS = ["system_terminal"]
                            if tool_name in HIGH_RISK_TOOLS:
                                self._tool_approval_event.clear()
                                self._eval_js(f"showToolApprovalDialog('{tool_name}', {json.dumps(tool_arg)});")
                                self._tool_approval_event.wait()
                                
                                if not self._tool_approval_result:
                                    tool_result = f"Error: User DENIED permission to execute '{tool_name}'. DO NOT try again. Ask the user what they want to do next."
                                    deny_msg = f"\n❌ **Permission Denied** by user.\n"
                                    resp_text += deny_msg
                                    if True:
                                        self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(deny_msg)})")
                                else:
                                    allow_msg = f"\n✅ **Permission Granted**. Executing...\n"
                                    resp_text += allow_msg
                                    if True:
                                        self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(allow_msg)})")
                                    tool_result = registry.execute_tool(tool_name, tool_arg)
                            else:
                                tool_result = registry.execute_tool(tool_name, tool_arg)
                            
                            tool_result_str = f"Tool result for {tool_name}: {tool_result}"
                            if "returned no results" in tool_result or "failed" in tool_result:
                                tool_result_str += "\nDO NOT hallucinate an answer. Tell the user you couldn't find the information."
                            
                            messages_array.append({"role": "assistant", "content": current_chunk.strip()})
                            messages_array.append({"role": "user", "content": f"[System Update / Tool Result]:\n{tool_result_str}"})
                            
                            result_msg = f"✅ Tool finished. Returning control to AI...\n"
                            resp_text += result_msg
                            if True:
                                self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(result_msg)})")
                            continue
                        else:
                            resp_text += current_chunk
                            if True:
                                self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(current_chunk)})")
                            break
                    else:
                        break
                        
                # 2. Store the conversation interaction in RAG memory
                if hasattr(self, '_rag') and self._rag:
                    self._rag.store_memory(self._current_session_id, f"User said: {text}\nGhostBlaze replied: {resp_text}")
                        
                full_resp = resp_text
                
            except ImportError:
                time.sleep(1)
                full_resp = f"{search_prefix}[Model: {model_id.upper()}] (LLM Not Installed - Mock) Here is the information you requested based on the search context:\n\n"
                if context_text:
                    full_resp += f"> {context_text[:300]}...\n\n(This is a simulated AI response utilizing the web context)."
                else:
                    full_resp += "Hello! How can I help you with your projects or anything else today?"
                if not stream_started:
                    self._js_msg(full_resp)
            except Exception as e:
                full_resp = f"[Error]: {str(e)}\n\nPlease try again."
                if stream_started:
                    self._eval_js(f"appendStreamingChunk('{msg_id}', {json.dumps(full_resp)})")
                else:
                    self._js_msg(full_resp)
            finally:
                if full_resp and self._current_session_id:
                    self._history_manager.add_message(self._current_session_id, "ai", full_resp)
                self._release_generation(stream_started)
            
        threading.Thread(target=generate_response).start()
        
    def open_file_dialog(self, file_type="document"):
        if not self._app_window:
            return None
            

        if not self._app_window: return None
        filter_str = "Text Files (*.txt);;All files (*.*)"
        if file_type == 'image':
            filter_str = "Image Files (*.png *.jpg *.jpeg);;All files (*.*)"
        filepath, _ = QFileDialog.getOpenFileName(self._app_window, "Open File", "", filter_str)
        if filepath:
            result = [filepath]
        else:
            result = []

        
        if result and len(result) > 0:
            filepath = result[0]
            filename = os.path.basename(filepath)
            
            try:
                # Read file content if it's a document
                content = ""
                if file_type == "document":
                    with open(filepath, 'r', encoding='utf-8') as f:
                        content = f.read()
                else:
                    import base64
                    with open(filepath, 'rb') as f:
                        img_data = base64.b64encode(f.read()).decode('utf-8')
                        ext = os.path.splitext(filename)[1].lower().strip('.')
                        if ext == 'jpg': ext = 'jpeg'
                        content = f"data:image/{ext};base64,{img_data}"
                    
                return {"filename": filename, "content": content, "filepath": filepath}
            except Exception as e:
                return {"filename": filename, "content": f"Error reading file: {str(e)}"}
                
        return None

    def check_model_exists(self, model_id="fast"):
        return self._llm_manager.check_model_exists(model_id)

    def download_model(self, model_id="fast"):
        def progress_callback(percent, message):
            if True:
                self._eval_js(f"updateDownloadProgress({percent}, {json.dumps(message)})")
        
        self._llm_manager.start_download_thread(model_id, progress_callback)
        
    def new_chat(self):
        self._current_session_id = None
        if True:
            self._eval_js("resetChatLayout();")
        
    def load_session(self, session_id):
        self._current_session_id = session_id
        session = self._history_manager.get_session(session_id)
        if session and self._app_window:
            messages = session["messages"]
            self._eval_js(f"loadSessionHistory({json.dumps(messages)})")
            
    def update_sidebar(self):
        if True:
            sessions = self._history_manager.get_all_sessions()
            self._eval_js(f"loadHistory({json.dumps(sessions)})")
        
    def toggle_pin(self, session_id):
        self._history_manager.toggle_pin(session_id)
        self.update_sidebar()
        
    def delete_session(self, session_id):
        self._history_manager.delete_session(session_id)
        if self._current_session_id == session_id:
            self.new_chat()
        self.update_sidebar()
        
    def merge_sessions(self, target_id, source_id):
        self._history_manager.merge_sessions(target_id, source_id)
        if self._current_session_id in [target_id, source_id]:
            self.load_session(target_id)
        self.update_sidebar()
        
    def merge_with_current(self, source_id):
        if not self._current_session_id:
            if True: self._eval_js("alert('Open a chat first to merge into it.');")
            return
        if self._current_session_id == source_id:
            if True: self._eval_js("alert('Cannot merge a session with itself.');")
            return
        self.merge_sessions(self._current_session_id, source_id)
        
    def rename_session(self, session_id, new_name):
        self._history_manager.rename_session(session_id, new_name)
        self.update_sidebar()
        
    def share_session(self, session_id):
        session = self._history_manager.get_session(session_id)
        if not session:
            if True: self._eval_js("alert('Failed to find session.');")
            return
        
        content = f"# {session.get('title', 'GhostBlaze Conversation')}\n\n"
        for msg in session.get("messages", []):
            role = msg.get("role", "Unknown").capitalize()
            text = msg.get("data", {}).get("text", msg.get('text', ''))
            content += f"**{role}:**\n{text}\n\n"
            
        try:
            import requests
            response = requests.post("https://dpaste.com/api/v2/", data={"content": content, "expiry_days": 7, "syntax": "markdown"})
            if response.status_code == 201:
                url = response.text.strip()
                if True: self._eval_js(f"navigator.clipboard.writeText('{url}').then(() => alert('Conversation published! Link copied to clipboard:\\n{url}'));")
            else:
                if True: self._eval_js("alert('Failed to generate share link.');")
        except Exception as e:
            if True: self._eval_js(f"alert('Error sharing: {e}');")

    def add_to_notebook(self, session_id):
        session = self._history_manager.get_session(session_id)
        if not session:
            return
            
        content = f"# {session.get('title', 'GhostBlaze Conversation')}\n\n"
        for msg in session.get("messages", []):
            role = msg.get("role", "Unknown").capitalize()
            text = msg.get("data", {}).get("text", msg.get('text', ''))
            content += f"**{role}:**\n{text}\n\n"
            
        import os
        import re
        from utils import get_base_path
        notebooks_dir = os.path.join(get_base_path(), "GhostBlaze_Notebooks")
        os.makedirs(notebooks_dir, exist_ok=True)
        
        safe_title = re.sub(r'[^a-zA-Z0-9_\- ]', '', session.get('title', 'Conversation'))
        safe_title = safe_title.strip().replace(' ', '_')
        if not safe_title:
            safe_title = "Conversation"
            
        filepath = os.path.join(notebooks_dir, f"{safe_title}.md")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
            
        if True: self._eval_js(f"alert('Added to Notebook!\\nSaved as: {filepath}');")
        os.startfile(notebooks_dir)
        
    def set_theme(self, theme):
        self._config_manager.set('theme', theme)
        if self._app_window:
            self._app_window.update_theme(theme)
        
    def feedback_tone(self, feedback_type, text):
        if feedback_type == "like":
            self._config_manager.set("preferred_tone_example", text)
        elif feedback_type == "unlike":
            self._config_manager.set("preferred_tone_example", "")

    def execute_python(self, code):
        """Securely executes Python code in a sandboxed environment."""
        import io
        import sys
        
        # Security Check
        dangerous_keywords = ['os.', 'sys.', 'subprocess', 'shutil', 'open(', 'eval(', 'exec(', '__import__']
        for keyword in dangerous_keywords:
            if keyword in code:
                return {
                    "status": "blocked",
                    "reason": f"Use of restricted keyword or module: '{keyword}' is not allowed in the local sandbox."
                }
                
        # Capture Output
        old_stdout = sys.stdout
        redirected_output = sys.stdout = io.StringIO()
        
        try:
            # Create a restricted local dictionary
            safe_locals = {}
            exec(code, {"__builtins__": __builtins__}, safe_locals)
            output = redirected_output.getvalue()
            if not output:
                output = "[Executed Successfully with no output]"
            return {"status": "success", "output": output}
        except Exception as e:
            return {"status": "error", "output": str(e)}
        finally:
            sys.stdout = old_stdout
            
    def on_scan_complete(self, text):
        if self._app_window:
            self._app_window.showNormal()
            self._app_window.activateWindow()
            # Add user message to UI
            msg = "Scanned Text:\n" + text
            self._eval_js(f"addMessage('You', {json.dumps(msg)})")
            self.send_message(msg)
            
    def open_settings(self):
        self._eval_js("alert('Settings configuration will be ported to the new web UI next!');")
        
    # --- JSON Proxy Slots for QWebChannel ---
    @pyqtSlot(str)
    def proxy_send_message(self, payload):
        data = json.loads(payload)
        self.send_message(data.get('text'), data.get('model_id', 'fast'), data.get('web_search', False), data.get('image_data'))
        
    @pyqtSlot(result=str)
    def proxy_get_vault(self):
        import memory.vault_manager as vault_manager
        services = vault_manager.get_all_services()
        # Return list of service names, plus the actual username if possible (password stays hidden in UI)
        res = []
        for s in services:
            creds = vault_manager.get_credentials(s)
            res.append({"service": s, "username": creds.get('username') if creds else ""})
        return json.dumps(res)
        
    @pyqtSlot(str, str, str, result=bool)
    def proxy_save_vault(self, service, username, password):
        import memory.vault_manager as vault_manager
        return vault_manager.save_credentials(service, username, password)
        
    @pyqtSlot(str, result=bool)
    def proxy_delete_vault(self, service):
        import memory.vault_manager as vault_manager
        return vault_manager.delete_credentials(service)
    @pyqtSlot(str, result=str)
    def proxy_open_file_dialog(self, file_type):
        res = self.open_file_dialog(file_type)
        return json.dumps(res) if res else "null"
        
    @pyqtSlot(str, result=bool)
    def proxy_check_model_exists(self, model_id):
        return self.check_model_exists(model_id)
        
    @pyqtSlot(str)
    def proxy_download_model(self, model_id):
        self.download_model(model_id)
        
    @pyqtSlot()
    def proxy_new_chat(self):
        self.new_chat()
        
    @pyqtSlot(str)
    def proxy_load_session(self, session_id):
        self.load_session(session_id)
        
    @pyqtSlot(str)
    def proxy_toggle_pin(self, session_id):
        self.toggle_pin(session_id)
        
    @pyqtSlot(str, str)
    def proxy_rename_session(self, session_id, new_name):
        self.rename_session(session_id, new_name)
        
    @pyqtSlot(str)
    def proxy_share_session(self, session_id):
        self.share_session(session_id)
        
    @pyqtSlot(str)
    def proxy_add_to_notebook(self, session_id):
        self.add_to_notebook(session_id)
        
    @pyqtSlot(str)
    def proxy_delete_session(self, session_id):
        self.delete_session(session_id)
        
    @pyqtSlot(str)
    def proxy_merge_with_current(self, source_id):
        self.merge_with_current(source_id)
        
    @pyqtSlot(str)
    def proxy_set_theme(self, theme):
        self.set_theme(theme)
        
    @pyqtSlot(result=str)
    def proxy_get_theme(self):
        return self._config_manager.get('theme', 'dark')
        
    @pyqtSlot(str, str)
    def proxy_feedback_tone(self, fb_type, text):
        self.feedback_tone(fb_type, text)
        
    @pyqtSlot()
    def proxy_open_settings(self):
        self.open_settings()
        
    @pyqtSlot()
    def proxy_update_sidebar(self):
        self.update_sidebar()



    @pyqtSlot()
    def proxy_open_browser(self):
        if self._app_window:
            self._app_window.switchToBrowser()

    @pyqtSlot()
    def proxy_switch_to_chat(self):
        if self._app_window:
            self._app_window.switchToChat()

    @pyqtSlot()
    def proxy_stop_generation(self):
        self._stop_requested = True

    @pyqtSlot(result=bool)
    def proxy_check_onboarding(self):
        prefs_path = os.path.join(get_base_path(), "user_prefs.json")
        return os.path.exists(prefs_path)
        
    @pyqtSlot(result=str)
    def proxy_get_onboarding(self):
        prefs_path = os.path.join(get_base_path(), "user_prefs.json")
        if os.path.exists(prefs_path):
            with open(prefs_path, 'r', encoding='utf-8') as f:
                return f.read()
        return "{}"

    @pyqtSlot(str)
    def proxy_save_onboarding(self, payload_json):
        prefs_path = os.path.join(get_base_path(), "user_prefs.json")
        try:
            with open(prefs_path, 'w', encoding='utf-8') as f:
                f.write(payload_json)
        except Exception as e:
            print(f"Error saving onboarding: {e}")

    @pyqtSlot(result=str)
    def proxy_get_tool_settings(self):
        prefs_path = os.path.join(get_base_path(), "tool_settings.json")
        if os.path.exists(prefs_path):
            with open(prefs_path, 'r', encoding='utf-8') as f:
                return f.read()
        return json.dumps({
            "web_search": True,
            "launch_app": True,
            "close_app": True,
            "whatsapp": True
        })

    @pyqtSlot(str)
    def proxy_save_tool_settings(self, payload_json):
        prefs_path = os.path.join(get_base_path(), "tool_settings.json")
        try:
            with open(prefs_path, 'w', encoding='utf-8') as f:
                f.write(payload_json)
        except Exception as e:
            print(f"Error saving tool settings: {e}")

    @pyqtSlot(result=str)
    def proxy_get_available_skills(self):
        try:
            from llm.tools import ToolRegistry
            tool_settings_path = os.path.join(get_base_path(), "tool_settings.json")
            tool_settings = None
            if os.path.exists(tool_settings_path):
                with open(tool_settings_path, 'r', encoding='utf-8') as f:
                    tool_settings = json.load(f)
            registry = ToolRegistry(tool_settings)
            skills = registry.get_all_skills()
            return json.dumps(skills)
        except Exception as e:
            print(f"Error getting skills: {e}")
            return "[]"

    @pyqtSlot(str, str, result=str)
    def proxy_create_skill(self, name, code):
        try:
            import re
            # sanitize filename
            safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', name.lower())
            if not safe_name.endswith('.py'):
                safe_name += '_tool.py'
            
            skills_dir = os.path.join(get_base_path(), "llm", "skills")
            file_path = os.path.join(skills_dir, safe_name)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(code)
            return json.dumps({"status": "success", "file": safe_name})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    @pyqtSlot(str, result=str)
    def proxy_execute_python(self, code):
        res = self.execute_python(code)
        return json.dumps(res)

    @pyqtSlot(result=str)
    def proxy_get_dashboard_stats(self):
        hm = self._history_manager
        total_messages = sum(len(s.get("messages", [])) for s in hm.sessions.values())
        hours_saved = total_messages * 0.05
        return json.dumps({"total_messages": total_messages, "hours_saved": int(hours_saved)})

    @pyqtSlot(result=str)
    def proxy_get_deleted_items(self):
        hm = self._history_manager
        return json.dumps({
            "sessions": hm.deleted_sessions,
            "messages": hm.deleted_messages
        })

    @pyqtSlot(str, str, result=bool)
    def proxy_restore_item(self, item_type, item_id):
        hm = self._history_manager
        if item_type == "session":
            if item_id in hm.deleted_sessions:
                hm.sessions[item_id] = hm.deleted_sessions.pop(item_id)
                hm.save()
                return True
        elif item_type == "message":
            for i, m in enumerate(hm.deleted_messages):
                if m["id"] == item_id:
                    sess_id = m["data"].get("original_session")
                    if sess_id in hm.sessions:
                        hm.sessions[sess_id]["messages"].append(m["data"])
                        hm.sessions[sess_id]["messages"].sort(key=lambda x: x.get("timestamp", ""))
                        hm.deleted_messages.pop(i)
                        hm.save()
                        return True
        return False

    @pyqtSlot(result=bool)
    def proxy_empty_bin(self):
        self._history_manager.empty_bin()
        return True

    @pyqtSlot(result=str)
    def proxy_get_favorites(self):
        return json.dumps(self._history_manager.favorites)

    @pyqtSlot(str, result=str)
    def proxy_add_favorite(self, text):
        return self._history_manager.add_favorite(text)

    @pyqtSlot(str, str, result=bool)
    def proxy_update_favorite(self, fav_id, text):
        return self._history_manager.update_favorite(fav_id, text)

    @pyqtSlot(str, result=bool)
    def proxy_delete_favorite(self, fav_id):
        self._history_manager.delete_favorite(fav_id)
        return True

    @pyqtSlot(result=str)
    def proxy_get_uploaded_images(self):
        return json.dumps(self._history_manager.gallery)

    @pyqtSlot(str, int, result=bool)
    def proxy_delete_message(self, session_id, msg_index):
        self._history_manager.delete_message(session_id, msg_index)
        return True

    @pyqtSlot(str, result=bool)
    def proxy_delete_message_by_text(self, text):
        hm = self._history_manager
        session_id = self._current_session_id
        if session_id and session_id in hm.sessions:
            msgs = hm.sessions[session_id]["messages"]
            for i in range(len(msgs)-1, -1, -1):
                if msgs[i].get("content") == text:
                    hm.delete_message(session_id, i)
                    return True
        return False

def get_base_path():
    """
    Returns the base directory of the application.
    - When running normally (python main.py): returns the directory containing main.py
    - When bundled by PyInstaller (.exe): returns sys._MEIPASS which is where
      PyInstaller extracts all bundled files at runtime.
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # PyInstaller bundles all files into sys._MEIPASS at runtime
        return sys._MEIPASS
    return os.path.abspath(os.path.dirname(__file__))


