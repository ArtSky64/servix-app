import functools
import traceback
from uuid import UUID

import socketio
from socketio.exceptions import ConnectionRefusedError
from pydantic import ValidationError

from src.services.chat_core import ChatCore
from src.services.ticket import TicketService
from src.services.auth import AuthService
from src.services.access_control import AccessControlService
from src.transport.socket_emitter import SocketEmitter
from src.transport.rooms import ChatRooms
from src.transport.models.server import ErrorPayload 
from src.transport.models.client import (
    JoinTicketPayload, JoinDepartmentPayload, SendMessagePayload,
    AnswerResolutionPayload, AnswerRatingPayload
)


def handle_chat_errors(func):
    @functools.wraps(func)
    async def wrapper(self: "SocketHandler", sid, *args, **kwargs):
        try:
            return await func(self, sid, *args, **kwargs)
        except ValidationError as e:
            payload = ErrorPayload(message=f"Invalid data: {e.errors()}")
            await self.socket_emitter.send_server_error(sid, payload)
        except PermissionError as e:
            payload = ErrorPayload(message=f"Access Denied: {str(e)}")
            await self.socket_emitter.send_server_error(sid, payload)
        except ValueError as e:
            payload = ErrorPayload(message=f"Not Found: {str(e)}")
            await self.socket_emitter.send_server_error(sid, payload)
        except Exception as e:
            payload = ErrorPayload(message="Internal server error")
            await self.socket_emitter.send_server_error(sid, payload)
            traceback.print_exc()
    return wrapper

def validate_event(payload_model):
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(self: "SocketHandler", sid, data: dict):
            payload = payload_model.model_validate(data)
            return await func(self, sid, payload)
        return wrapper
    return decorator

def inject_user(func):
    @functools.wraps(func)
    async def wrapper(self: "SocketHandler", sid, *args, **kwargs):
        user = await self._get_user_context(sid)
        return await func(self, sid, user, *args, **kwargs)
    return wrapper


class SocketHandler(socketio.AsyncNamespace):
    def __init__(
        self, 
        namespace: str, 
        chat_core: ChatCore, 
        ticket_service: TicketService, 
        socket_emitter: SocketEmitter, 
        auth_service: AuthService,
        access_control: AccessControlService
    ):
        super().__init__(namespace)
        self.chat_core = chat_core
        self.ticket_service = ticket_service
        self.socket_emitter = socket_emitter
        self.auth_service = auth_service
        self.access_control = access_control

    async def on_connect(self, sid, environ, auth: dict):
        if not auth or "token" not in auth:
            raise ConnectionRefusedError("Authentication token is missing")

        token_payload = self.auth_service.decode_token(auth["token"])
        if not token_payload:
            raise ConnectionRefusedError("Invalid or expired token")

        user_context = {
            "id": UUID(token_payload["sub"]),
            "role": token_payload["role"]
        }
        await self.save_session(sid, {"user": user_context})

    async def on_disconnect(self, sid):
        pass

    async def _get_user_context(self, sid) -> dict:
        async with self.session(sid) as session:
            user = session.get("user")
            if not user:
                raise PermissionError("Unauthorized session context")
            return user

    @handle_chat_errors
    @validate_event(JoinTicketPayload)
    @inject_user
    async def on_join_ticket(self, sid, user: dict, payload: JoinTicketPayload):
        await self.access_control.assert_can_read_ticket(user["id"], user["role"], payload.ticket_id)

        room = ChatRooms.ticket(payload.ticket_id)
        await self.enter_room(sid, room)
        await self.chat_core.handle_client_joined(payload.ticket_id)
        print(f"User {user['id']} joined ticket {payload.ticket_id}")

    @handle_chat_errors
    @validate_event(JoinDepartmentPayload)
    @inject_user
    async def on_join_department(self, sid, user: dict, payload: JoinDepartmentPayload):
        await self.access_control.assert_can_access_department(user["id"], user["role"], payload.department_id)
            
        room = ChatRooms.department(payload.department_id)
        await self.enter_room(sid, room)
        print(f"User {user['id']} joined department {payload.department_id}")

    @handle_chat_errors
    @validate_event(SendMessagePayload)
    @inject_user
    async def on_send_message(self, sid, user: dict, payload: SendMessagePayload):
        await self.access_control.assert_can_write_ticket(user["id"], user["role"], payload.ticket_id)
        
        if user["role"] == "operator":
            await self.chat_core.handle_operator_message(payload.ticket_id, payload.text, user["id"])
            print(f"Operator {user['id']} sent a message to ticket {payload.ticket_id}")
        else:
            await self.chat_core.handle_user_message(payload.ticket_id, payload.text, user["id"])
            print(f"User {user['id']} sent a message to ticket {payload.ticket_id}")

    @handle_chat_errors
    @validate_event(AnswerResolutionPayload)
    @inject_user
    async def on_answer_resolution(self, sid, user: dict, payload: AnswerResolutionPayload):
        await self.access_control.assert_can_write_ticket(user["id"], user["role"], payload.ticket_id)
        self.access_control.assert_is_user(user["role"])
        
        await self.chat_core.handle_resolution(payload.ticket_id, payload.is_resolved)
        print(f"User {user['id']} resolved ticket {payload.ticket_id}")

    @handle_chat_errors
    @validate_event(AnswerRatingPayload)
    @inject_user
    async def on_answer_rating(self, sid, user: dict, payload: AnswerRatingPayload):
        await self.access_control.assert_can_rate_ticket(user["id"], user["role"], payload.ticket_id)
        
        await self.ticket_service.rate_service(payload.ticket_id, payload.rating)
        print(f"User {user['id']} rated ticket {payload.ticket_id}")
