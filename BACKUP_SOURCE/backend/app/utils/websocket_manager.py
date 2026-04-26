"""
WebSocket Manager for Real-time Notifications
"""
from fastapi import WebSocket
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

from app.utils.config import settings

class ConnectionManager:
    def __init__(self):
        # Map user_id to their active websocket connections
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        # 1. Check max connections per user
        user_connections = self.active_connections.get(user_id, [])
        if len(user_connections) >= settings.WS_MAX_CONNECTIONS_PER_USER:
            logger.warning(f"User {user_id} exceeded max WebSocket connections ({settings.WS_MAX_CONNECTIONS_PER_USER}). Closing oldest.")
            # Optional: Close oldest connection to make room
            oldest = user_connections.pop(0)
            try:
                await oldest.close(code=1008) # Policy Violation
            except:
                pass

        # 2. Accept and store
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
        logger.info(f"User {user_id} connected. Active connections: {len(self.active_connections[user_id])}")

    def disconnect(self, websocket: WebSocket, user_id: int):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
        logger.info(f"User {user_id} disconnected.")

    async def send_personal_message(self, message: dict, user_id: int):
        if user_id in self.active_connections:
            # We copy to avoid modification during iteration
            for connection in self.active_connections[user_id][:]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to user {user_id}: {e}")
                    # Auto Cleanup on failure
                    self.disconnect(connection, user_id)

    async def broadcast(self, message: dict):
        for user_id in list(self.active_connections.keys()):
            for connection in self.active_connections[user_id][:]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Broadcast failed to user {user_id}: {e}")
                    self.disconnect(connection, user_id)

# Global instance
manager = ConnectionManager()
