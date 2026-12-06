# -*- coding: utf-8 -*-
"""WebSocket 告警连接管理：维护在线连接，广播告警消息"""
import asyncio
import json
from typing import List

from fastapi import WebSocket


class AlarmManager:
    def __init__(self):
        self._connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self._lock:
            self._connections.append(ws)

    async def disconnect(self, ws: WebSocket):
        async with self._lock:
            if ws in self._connections:
                self._connections.remove(ws)

    async def broadcast(self, message: dict):
        """向所有在线连接推送告警，断开的连接自动清理"""
        dead = []
        for ws in self._connections:
            try:
                await ws.send_text(json.dumps(message, ensure_ascii=False))
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    if ws in self._connections:
                        self._connections.remove(ws)


alarm_manager = AlarmManager()
