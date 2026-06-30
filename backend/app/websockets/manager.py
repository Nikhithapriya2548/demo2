"""WebSocket connection manager — implementation pending."""

from fastapi import WebSocket


class ConnectionManager:
    """Tracks active WebSocket connections per simulation session."""

    def __init__(self) -> None:
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, session_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.setdefault(session_id, []).append(websocket)

    def disconnect(self, session_id: str, websocket: WebSocket) -> None:
        if session_id in self.active_connections:
            self.active_connections[session_id] = [
                ws for ws in self.active_connections[session_id] if ws != websocket
            ]

    async def broadcast(self, session_id: str, message: dict) -> None:
        for connection in self.active_connections.get(session_id, []):
            await connection.send_json(message)


manager = ConnectionManager()
