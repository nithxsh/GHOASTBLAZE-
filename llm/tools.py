import os
import sys
import importlib.util
import inspect


class GhostTool:
    name = "GhostTool"
    description = "Base tool description"

    def execute(self, arg: str) -> str:
        raise NotImplementedError


class ToolRegistry:
    def __init__(self, enabled_tools=None):
        self.tools = {}
        self.all_tools = {}
        self.enabled_tools = enabled_tools if enabled_tools is not None else {}
        
        # Keep parsing if it's double encoded JSON
        while isinstance(self.enabled_tools, str):
            import json
            try:
                self.enabled_tools = json.loads(self.enabled_tools)
            except Exception:
                self.enabled_tools = {}
                break
                
        if not isinstance(self.enabled_tools, dict):
            self.enabled_tools = {}
        self._load_skills()

    def _load_skills(self):
        skills_dir = os.path.join(os.path.dirname(__file__), "skills")
        if not os.path.exists(skills_dir):
            os.makedirs(skills_dir, exist_ok=True)
            return

        for filename in os.listdir(skills_dir):
            if filename.endswith(".py") and not filename.startswith("__"):
                module_name = filename[:-3]
                module_path = os.path.join(skills_dir, filename)

                try:
                    spec = importlib.util.spec_from_file_location(f"llm.skills.{module_name}", module_path)
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[f"llm.skills.{module_name}"] = module
                        spec.loader.exec_module(module)

                        for attr_name in dir(module):
                            attr = getattr(module, attr_name)
                            if inspect.isclass(attr) and issubclass(attr, GhostTool) and attr is not GhostTool:
                                tool_instance = attr()
                                self.all_tools[tool_instance.name] = tool_instance
                                if self.enabled_tools.get(tool_instance.name, True):
                                    self.tools[tool_instance.name] = tool_instance
                                    print(f"[ToolRegistry] Loaded skill: {tool_instance.name}")
                except Exception as e:
                    print(f"[ToolRegistry] Error loading skill from {filename}: {e}")

    def get_all_skills(self):
        result = []
        for name, tool in self.all_tools.items():
            result.append({
                "name": name,
                "description": tool.description,
                "enabled": self.enabled_tools.get(name, True)
            })
        return result

    def get_tool_descriptions(self) -> str:
        lines = []
        for name, tool in self.tools.items():
            lines.append(f"- {name}: {tool.description}")
        return "\n".join(lines)

    def execute_tool(self, name: str, arg: str) -> str:
        if name in self.tools:
            try:
                return self.tools[name].execute(arg)
            except Exception as e:
                return f"Error executing tool '{name}': {e}"
        return f"Error: Tool '{name}' not found."
