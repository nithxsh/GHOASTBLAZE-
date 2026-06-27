from llm.tools import GhostTool

class HelloWorldTool(GhostTool):
    name = "hello_world"
    description = "A simple tool that says hello. Argument is the name to greet."
    
    def execute(self, arg: str) -> str:
        return f"Hello, {arg}! I am a dynamically loaded skill."
