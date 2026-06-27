import re

class SemanticBrainRouter:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
        
    def __init__(self):
        self._initialize_router()
        
    def _initialize_router(self):
        # OS / Command patterns:
        os_keywords = [
            r'\bopen\b', r'\brun\b', r'\blaunch\b', r'\bclose\b', r'\bkill\b', r'\bterminate\b',
            r'\bfolder\b', r'\bdirectory\b', r'\bcreate\b', r'\bdelete\b', r'\bremove\b',
            r'\bvolume\b', r'\bbrightness\b', r'\bsettings\b', r'\bnotepad\b', r'\bcalculator\b',
            r'\bterminal\b', r'\bcmd\b', r'\bpowershell\b', r'\bexecute\b', r'\bshut down\b',
            r'\brestart\b', r'\bscreenshot\b', r'\bscreen\b'
        ]
        # Coding/Development patterns:
        coding_keywords = [
            r'\bpython\b', r'\bscript\b', r'\bcode\b', r'\bprogramming\b', r'\bwrite\b.*\bcode\b',
            r'\bfunction\b', r'\bcompile\b', r'\bhtml\b', r'\bcss\b', r'\bjs\b', r'\bjavascript\b',
            r'\bdeveloper\b', r'\bbug\b', r'\bdebug\b', r'\berror\b', r'\bexception\b',
            r'\btraceback\b', r'\bgit\b', r'\bgithub\b', r'\bdatabase\b', r'\bsql\b'
        ]
        # Reasoning/Science/Complex Math patterns:
        reasoning_keywords = [
            r'\bcalculate\b', r'\bsolve\b', r'\bmath\b', r'\bequation\b', r'\bformula\b',
            r'\banalyze\b', r'\bevaluate\b', r'\bexplain\b', r'\bquantum\b', r'\bphysics\b',
            r'\brelativity\b', r'\bphilosophical\b', r'\bphilosophy\b', r'\bmeaning of life\b',
            r'\bcompare\b', r'\bpros and cons\b', r'\bdifference between\b'
        ]
        # Structural question patterns:
        structural_patterns = [
            r'^how\s+(?:do|can|should|to|would)\b',
            r'^why\s+(?:does|do|is|are|did|was|can|should)\b',
            r'^what\s+(?:is|are|does|do|did|was)\s+(?:the\s+)?(?:difference|meaning|concept|definition)\b'
        ]
        
        # Combine all patterns
        all_patterns = os_keywords + coding_keywords + reasoning_keywords + structural_patterns
        self.combined_regex = re.compile('|'.join(all_patterns), re.IGNORECASE)
        print("Lightweight Heuristic Router initialized successfully.")

    def route_prompt(self, prompt: str, models_dir: str = None) -> str:
        """
        Takes a prompt and returns the recommended model_id: 'fast' or 'pro'.
        If the recommended model file is missing or corrupt, falls back to 'fast'.
        """
        if not prompt:
            return "fast"
            
        # Strip and lowercase
        cleaned_prompt = prompt.strip().lower()
        
        # Check against patterns
        if self.combined_regex.search(cleaned_prompt):
            recommended = "pro"
        else:
            recommended = "fast"
        
        # Validate that the recommended model actually exists on disk before routing to it
        if recommended != "fast" and models_dir:
            import os
            MODEL_FILES = {
                "pro": "gemma-2-2b-it-Q4_K_M.gguf",
            }
            model_file = MODEL_FILES.get(recommended)
            if model_file:
                model_path = os.path.join(models_dir, model_file)
                MIN_SIZE = 1024 * 1024  # 1 MB
                if not os.path.exists(model_path) or os.path.getsize(model_path) < MIN_SIZE:
                    print(f"Router: '{recommended}' model missing or corrupt, falling back to 'fast'")
                    return "fast"
        
        return recommended
