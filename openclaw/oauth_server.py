import http.server
import socketserver
import urllib.parse
import threading

class OAuthCallbackHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        if parsed_path.path == '/callback':
            query = urllib.parse.parse_qs(parsed_path.query)
            code = query.get('code', [None])[0]
            if code:
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                # Beautiful success screen
                html = """
                <html>
                <head>
                    <style>
                        body { background: #131314; color: #e3e3e3; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; text-align: center; margin-top: 100px; }
                        .container { background: #1e1f22; border: 1px solid #3f3f46; padding: 40px; border-radius: 12px; display: inline-block; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }
                        h1 { color: #2ea043; margin-top: 0; }
                        svg { color: #2ea043; width: 64px; height: 64px; margin-bottom: 20px; }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <svg viewBox="0 0 16 16" fill="currentColor">
                            <path fill-rule="evenodd" d="M13.78 4.22a.75.75 0 010 1.06l-7.25 7.25a.75.75 0 01-1.06 0L2.22 9.28a.75.75 0 011.06-1.06L6 10.94l6.72-6.72a.75.75 0 011.06 0z"></path>
                        </svg>
                        <h1>Authentication Successful</h1>
                        <p>GhostBlaze has been linked to your GitHub account.</p>
                        <p style="color: #a1a1aa; font-size: 14px; margin-top: 30px;">You can safely close this window.</p>
                        <script>setTimeout(()=>window.close(), 3000);</script>
                    </div>
                </body>
                </html>
                """
                self.wfile.write(html.encode('utf-8'))
                
                # Trigger callback in main app
                if hasattr(self.server, 'bridge_instance'):
                    self.server.bridge_instance.github_oauth_success(code)
            else:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Error: No authorization code provided by GitHub.")
        else:
            self.send_response(404)
            self.end_headers()
            
class GitHubOAuthDaemon:
    def __init__(self, bridge_instance):
        self.bridge_instance = bridge_instance
        self.port = 18789
        self.server = None
        self.thread = None
        
    def start(self):
        try:
            handler = OAuthCallbackHandler
            # Allow reusing the port if restarting
            socketserver.TCPServer.allow_reuse_address = True
            self.server = socketserver.TCPServer(("", self.port), handler)
            self.server.bridge_instance = self.bridge_instance
            
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()
            print(f"[OpenClaw] GitHub OAuth Daemon started on port {self.port}")
        except OSError as e:
            print(f"[OpenClaw] Warning: OAuth port {self.port} is already in use. Assuming daemon is already running.")
            
    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
