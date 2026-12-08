import asyncio
import logging
from collections import deque
from typing import Deque, Dict, List

from fastapi import WebSocket

from . import config
from .models import TelemetryReading
from .diagnostics import DiagnosticEngine
from .database import db
from . import fault_lab

logger = logging.getLogger("plc_dashboard.state")


class TelemetryStore:
    """In-memory latest-value + rolling-history store, fanned out over WebSockets.

    Good enough for a demo/dashboard workload; swap for a time-series DB
    (TimescaleDB, InfluxDB) if this needed to retain history past a restart.
    """

    def __init__(self, history_length: int = config.HISTORY_LENGTH) -> None:
        self.diagnostics = DiagnosticEngine()
        self._history_length = history_length
        self._latest: Dict[str, TelemetryReading] = {}
        self._history: Dict[str, Deque[TelemetryReading]] = {}
        self._connections: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def restore(self):
        checkpoint, rows = await db.restore(self._history_length)
        for payload in rows:
            reading = TelemetryReading.model_validate(payload)
            self._latest[reading.machine_id] = reading
            self._history.setdefault(reading.machine_id, deque(maxlen=self._history_length)).append(reading)
            self.diagnostics.last[reading.machine_id] = reading.timestamp
        if checkpoint:
            self.diagnostics.processed = checkpoint['processed']
            self.diagnostics.active = {i['machine_id']: i for i in checkpoint['active']}
            self.diagnostics.incidents.extend(checkpoint['history'])
            self.diagnostics.events.extend(checkpoint['events'])

    async def ingest(self, reading: TelemetryReading) -> None:
        reading = fault_lab.apply(reading)
        async with self._lock:
            self._latest[reading.machine_id] = reading
            history = self._history.setdefault(
                reading.machine_id, deque(maxlen=self._history_length)
            )
            history.append(reading)
            self.diagnostics.ingest(reading)
            await db.save(reading, self.diagnostics.snapshot())
        await self._broadcast(reading)

    def snapshot(self) -> Dict[str, dict]:
        return {
            machine_id: {
                "latest": reading.model_dump(mode="json"),
                "history": [
                    r.model_dump(mode="json") for r in self._history.get(machine_id, [])
                ],
            }
            for machine_id, reading in self._latest.items()
        }

    def machine_history(self, machine_id: str) -> List[dict]:
        return [r.model_dump(mode="json") for r in self._history.get(machine_id, [])]

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._connections.append(ws)

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            if ws in self._connections:
                self._connections.remove(ws)

    async def _broadcast(self, reading: TelemetryReading) -> None:
        message = {"type": "telemetry", "data": reading.model_dump(mode="json"), "diagnostics": self.diagnostics.snapshot()}
        async with self._lock:
            connections = list(self._connections)

        stale: List[WebSocket] = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:  # noqa: BLE001 - a dead socket shouldn't kill the broadcast
                stale.append(ws)

        if stale:
            async with self._lock:
                for ws in stale:
                    if ws in self._connections:
                        self._connections.remove(ws)


store = TelemetryStore()
