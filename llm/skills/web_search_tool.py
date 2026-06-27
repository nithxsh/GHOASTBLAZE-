from ddgs import DDGS
from llm.tools import GhostTool

class WebSearchTool(GhostTool):
    name = "web_search"
    description = "Searches the internet for information. Argument should be the search query."
    
    def execute(self, arg: str) -> str:
        # First try DuckDuckGo
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(arg, max_results=3))
                if results:
                    return "\n\n".join([f"Source ({r['title']}): {r['body']}" for r in results])
        except Exception:
            pass
            
        # Fallback to Wikipedia
        try:
            import urllib.request
            import json
            import urllib.parse
            query = urllib.parse.quote(arg)
            req = urllib.request.Request(
                f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={query}&utf8=&format=json",
                headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) GhostBlaze/1.0'}
            )
            response = urllib.request.urlopen(req)
            data = json.loads(response.read())
            search_results = data.get('query', {}).get('search', [])
            if search_results:
                snippets = []
                for res in search_results[:3]:
                    # Remove html tags from snippet
                    import re
                    clean_snippet = re.sub('<[^<]+>', '', res['snippet'])
                    snippets.append(f"Wikipedia ({res['title']}): {clean_snippet}")
                return "\n\n".join(snippets)
        except Exception as e:
            pass
            
        return "Web search returned no results."
