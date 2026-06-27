import subprocess
from llm.tools import GhostTool

class SystemTerminalTool(GhostTool):
    name = "system_terminal"
    description = "Executes a shell command on the host's Windows terminal and returns the output. Argument must be a valid PowerShell command."
    
    def execute(self, arg: str) -> str:
        try:
            # Use subprocess to run the command in PowerShell
            result = subprocess.run(
                ["powershell", "-Command", arg],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = ""
            if result.stdout:
                output += f"STDOUT:\n{result.stdout}\n"
            if result.stderr:
                output += f"STDERR:\n{result.stderr}\n"
                
            if not output:
                return f"Command executed successfully (Exit Code: {result.returncode}), but returned no output."
                
            # Truncate very long outputs to prevent overflowing LLM context
            if len(output) > 2000:
                output = output[:2000] + "\n...[Output Truncated]..."
                
            return output
            
        except subprocess.TimeoutExpired:
            return "Command timed out after 30 seconds."
        except Exception as e:
            return f"Error executing command: {str(e)}"
