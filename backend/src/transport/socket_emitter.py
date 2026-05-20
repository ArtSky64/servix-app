import traceback
from typing import Any

import socketio

from src.transport.models.server import (
    MessagePayload, StreamChunkPayload, UIActionPayload, TicketUpdatePayload, ErrorPayload
)

class SocketEmitter:
    def __init__(self, sio: socketio.AsyncServer):
        self.sio = sio

    async def _emit(self, target: str, event_name: str, payload: Any):
        try:
            await self.sio.emit(
                event_name, 
                payload.model_dump(mode="json"),
                to=target
            )
        except Exception:
            traceback.print_exc()

    async def send_chat_message(self, room: str, payload: MessagePayload):
        await self._emit(room, "chat_message", payload)
        print(f"Message sent to {room}: {payload.text}")

    async def send_stream_chunk(self, room: str, payload: StreamChunkPayload):
        await self._emit(room, "stream_chunk", payload)
        print(f"Stream chunk sent to {room}: {payload.chunk}")

    async def send_ui_action(self, room: str, payload: UIActionPayload):
        await self._emit(room, "ui_action", payload)
        print(f"UI action sent to {room}: {payload.action_type}")

    async def send_ticket_update(self, room: str, payload: TicketUpdatePayload):
        await self._emit(room, "ticket_update", payload)
        print(f"Ticket update sent to {room}: {payload.status}")

    async def send_server_error(self, sid, payload: ErrorPayload):
        await self._emit(sid, "server_error", payload)
        print(f"Error sent to {sid}: {payload.message}")
