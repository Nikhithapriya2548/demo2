"""WebSocket routes — implementation pending."""

from fastapi import APIRouter, WebSocket

from app.websockets.manager import manager

ws_router = APIRouter()


@ws_router.websocket("/ws/simulations/{session_id}")
async def simulation_websocket(websocket: WebSocket, session_id: str) -> None:
    """Real-time simulation event stream — business logic pending."""
    await manager.connect(session_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    finally:
        manager.disconnect(session_id, websocket)
