import asyncio
import websockets
import threading
import json

class WebSocketGateway:
    def __init__(self, host="127.0.0.1", port=18790):
        self.host = host
        self.port = port
        self.clients = set()
        self.loop = None
        self.thread = None
        self.running = False
        
    async def _handler(self, websocket):
        self.clients.add(websocket)
        try:
            # Send initial connection success
            await websocket.send(json.dumps({"type": "system", "content": "Gateway Connection Established."}))
            
            async for message in websocket:
                # Handle incoming messages from the dashboard if needed
                data = json.loads(message)
                print(f"[Gateway] Received: {data}")
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.clients.remove(websocket)
            
    async def _start_server(self):
        async with websockets.serve(self._handler, self.host, self.port):
            await asyncio.Future()  # run forever

    def start(self):
        if self.running: return
        self.running = True
        
        def run_loop():
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            try:
                print(f"[OpenClaw] Starting WebSocket Gateway on ws://{self.host}:{self.port}")
                self.loop.run_until_complete(self._start_server())
            except Exception as e:
                print(f"[OpenClaw] Gateway error: {e}")
                
        self.thread = threading.Thread(target=run_loop, daemon=True)
        self.thread.start()
        
    def broadcast(self, message_type, content):
        """Send a message to all connected dashboard clients."""
        if not self.loop or not self.clients:
            return
            
        message = json.dumps({
            "type": message_type,
            "content": content
        })
        
        # Schedule the broadcast on the asyncio event loop
        async def _broadcast():
            if not self.clients: return
            websockets.broadcast(self.clients, message)
            
        asyncio.run_coroutine_threadsafe(_broadcast(), self.loop)

    def stop(self):
        self.running = False
        if self.loop:
            self.loop.call_soon_threadsafe(self.loop.stop)
