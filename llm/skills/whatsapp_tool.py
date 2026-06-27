import os
from urllib.parse import quote
from llm.tools import GhostTool

class WhatsAppTool(GhostTool):
    name = "whatsapp"
    description = "Sends a message via WhatsApp Desktop. Use this when the user asks to message someone on WhatsApp. Argument should be the message content."
    
    def execute(self, arg: str) -> str:
        if arg:
            safe_msg = quote(arg)
            os.system(f"start whatsapp://send?text={safe_msg}")
            return f"Opened WhatsApp with message ready to send: {arg}"
        else:
            os.system("start whatsapp:")
            return "Opened WhatsApp Desktop."
