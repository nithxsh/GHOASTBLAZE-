import os
import subprocess
from llm.tools import GhostTool

class LaunchAppTool(GhostTool):
    name = "launch_app"
    description = "Launches a desktop application or website. Argument should be the name of the app (e.g., 'calculator', 'notepad', 'chrome', 'gmail', 'youtube')."
    
    def execute(self, arg: str) -> str:
        arg_lower = arg.lower()
        if "gmail" in arg_lower:
            os.system("start https://mail.google.com")
            return "Opened Gmail in browser."
        elif "youtube" in arg_lower:
            os.system("start https://youtube.com")
            return "Opened YouTube in browser."
        elif "chrome" in arg_lower:
            os.system("start chrome")
            return "Launched Google Chrome."
        elif "calc" in arg_lower:
            os.system("start calc")
            return "Opened Calculator."
        elif "notepad" in arg_lower:
            os.system("start notepad")
            return "Opened Notepad."
        elif "file manager" in arg_lower or "explorer" in arg_lower:
            subprocess.Popen("explorer.exe", shell=True)
            return "Opened File Explorer."
        else:
            first_word = arg.split(" ")[0]
            subprocess.Popen(f"start {first_word}", shell=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            return f"Attempted to launch {first_word}."
