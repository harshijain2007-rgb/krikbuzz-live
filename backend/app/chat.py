import asyncio
import sqlite3
import time
from collections import defaultdict
from pathlib import Path

from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect,
    HTTPException,
    Depends
)

from pydantic import BaseModel
from jose import jwt, JWTError

from app.auth import (
    get_current_user,
    SECRET_KEY,
    ALGORITHM
)

from app.ai_service import moderate_chat_message


DB_PATH = Path(__file__).resolve().parent.parent / "krikbuzz.db"

chat_router = APIRouter()

chat_connections = set()
message_times = defaultdict(list)


# Request model
class ChatRequest(BaseModel):
    message: str
class CompetitionChatRequest(BaseModel):
    text: str


# Database initialization
def initialize_chat_database():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.commit()


# Save message
def save_chat_message(username, message):
    with sqlite3.connect(DB_PATH) as db:
        cursor = db.execute(
            """
            INSERT INTO chat_messages (username, message)
            VALUES (?, ?)
            """,
            (username, message)
        )
        db.commit()
        return cursor.lastrowid


# Get previous messages
def get_recent_messages():
    with sqlite3.connect(DB_PATH) as db:
        rows = db.execute(
            """
            SELECT id, username, message, created_at
            FROM chat_messages
            ORDER BY id DESC
            LIMIT 50
            """
        ).fetchall()

    return [
        {
            "id": row[0],
            "username": row[1],
            "message": row[2],
            "created_at": row[3]
        }
        for row in reversed(rows)
    ]


# Rate limiting
def check_rate_limit(user_id):

    now = time.time()

    message_times[user_id] = [
        t for t in message_times[user_id]
        if now - t < 10
    ]

    if len(message_times[user_id]) >= 5:
        return False

    message_times[user_id].append(now)

    return True


# Broadcast to connected users
async def broadcast_message(chat_data):

    disconnected = []

    for connection in chat_connections.copy():
        try:
            await connection.send_json(chat_data)
        except Exception:
            disconnected.append(connection)

    for connection in disconnected:
        chat_connections.discard(connection)


# Send a chat message through HTTP
@chat_router.post("/api/chat")
async def send_chat_message(
    data: ChatRequest,
    user=Depends(get_current_user)
):

    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    if len(message) > 500:
        raise HTTPException(
            status_code=400,
            detail="Message is too long."
        )

    if not check_rate_limit(user["id"]):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Maximum 5 messages per 10 seconds."
        )

    try:
      is_allowed = await asyncio.to_thread(
        moderate_chat_message,
        message
    )

    except Exception:
              raise HTTPException(
        status_code=503,
        detail="Chat moderation is temporarily unavailable."
    )

    if not is_allowed:
        raise HTTPException(
            status_code=422,
            detail="Message rejected by AI moderation."
        )

    username = user["username"]

    message_id = save_chat_message(username, message)

    chat_data = {
        "type": "message",
        "id": message_id,
        "username": username,
        "message": message
    }

    await broadcast_message(chat_data)

    return chat_data



# Authenticated chat WebSocket
@chat_router.websocket("/ws/chat")
async def chat_socket(websocket: WebSocket):

    token = websocket.query_params.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = int(payload["sub"])

        with sqlite3.connect(DB_PATH) as db:
            user = db.execute(
                "SELECT username FROM users WHERE id = ?",
                (user_id,)
            ).fetchone()

        if not user:
            await websocket.close(code=1008)
            return

        username = user[0]

    except (JWTError, ValueError, KeyError, TypeError):
        await websocket.close(code=1008)
        return

    await websocket.accept()
    chat_connections.add(websocket)

    try:
        await websocket.send_json({
            "type": "history",
            "messages": get_recent_messages()
        })

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        chat_connections.discard(websocket)

    except Exception as e:
        print("Chat WebSocket error:", e)
        chat_connections.discard(websocket)


class CompetitionChatRequest(BaseModel):
    text: str


@chat_router.post("/api/matches/{match_id}/chat")
async def competition_chat(
    match_id: str,
    data: CompetitionChatRequest,
    user=Depends(get_current_user)
):
    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    return await send_chat_message(
        ChatRequest(message=data.text),
        user
    )
