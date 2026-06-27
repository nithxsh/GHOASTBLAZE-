import subprocess
from llm.tools import GhostTool

class CloseAppTool(GhostTool):
    name = "close_app"
    description = "Closes a desktop application. Argument should be the app name."
    
    def execute(self, arg: str) -> str:
        arg_lower = arg.lower()
        if "whatsapp" in arg_lower:
            subprocess.Popen("taskkill /IM WhatsApp.exe /F", shell=True, stderr=subprocess.DEVNULL)
            return "Closed WhatsApp."
        elif "chrome" in arg_lower:
            subprocess.Popen("taskkill /IM chrome.exe /F", shell=True, stderr=subprocess.DEVNULL)
            return "Closed Chrome."
        elif "calc" in arg_lower:
            subprocess.Popen("taskkill /IM CalculatorApp.exe /F", shell=True, stderr=subprocess.DEVNULL)
            return "Closed Calculator."
        elif "notepad" in arg_lower:
            subprocess.Popen("taskkill /IM notepad.exe /F", shell=True, stderr=subprocess.DEVNULL)
            return "Closed Notepad."
        else:
            first_word = arg.split(" ")[0]
            if not first_word.endswith(".exe"):
                first_word += ".exe"
            subprocess.Popen(f"taskkill /IM {first_word} /F", shell=True, stderr=subprocess.DEVNULL)
            return f"Attempted to close {first_word}."
