import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException
from .database import db
from fastapi.middleware.cors import CORSMiddleware

from . import mqtt_client, serial_link
from .state import store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

_background_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.start()
    await store.restore()
    _background_tasks.extend(mqtt_client.start_background_tasks())
    _background_tasks.append(asyncio.create_task(serial_link.run()))
    try:
        yield
    finally:
        for task in _background_tasks:
            task.cancel()
        await asyncio.gather(*_background_tasks, return_exceptions=True)
        _background_tasks.clear()
        await db.close()


app = FastAPI(title="ServiceIQ", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo project — lock this down before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "storage": "postgresql" if db.engine else "memory"}


@app.get("/api/machines")
async def list_machines() -> dict:
    """Current snapshot (latest reading + recent history) for every known machine."""
    return store.snapshot()


@app.get("/api/machines/{machine_id}/history")
async def machine_history(machine_id: str) -> list:
    return store.machine_history(machine_id)


@app.get("/api/diagnostics")
async def diagnostics() -> dict:
    return store.diagnostics.snapshot()


@app.websocket("/ws")
async def telemetry_ws(websocket: WebSocket) -> None:
    await store.connect(websocket)
    try:
        # Prime the client immediately instead of making it wait for the next tick.
        await websocket.send_json({"type": "snapshot", "data": store.snapshot(), "diagnostics": store.diagnostics.snapshot()})
        while True:
            # The client doesn't need to send anything; this just keeps the
            # handler alive until the socket closes.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await store.disconnect(websocket)


@app.get('/api/archive/{kind}')
async def archive(kind: str, machine_id: str | None = None, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    if kind not in ('telemetry', 'incidents'):
        raise HTTPException(404, 'Unknown archive')
    rows = await db.history(kind, machine_id, limit, offset)
    if rows is None:
        raise HTTPException(503, 'PostgreSQL not configured')
    return rows


@app.get("/api/serial")
async def serial_status():
    return {**serial_link.status, "events": list(serial_link.events)}


from pydantic import BaseModel, Field
from typing import Literal
from . import fault_lab

class FaultRequest(BaseModel):
    device: str
    scenario: Literal['thermal', 'vibration', 'combined']
    duration: int = Field(ge=10, le=120)

@app.get('/api/fault-lab')
async def fault_status():
    return fault_lab.snapshot()

@app.post('/api/fault-lab')
async def inject_fault(request: FaultRequest):
    if request.device not in fault_lab.DEVICES or request.device not in store.snapshot():
        raise HTTPException(400, 'Device must be observed in the simulator')
    fault_lab.start(request.device, request.scenario, request.duration)
    return fault_lab.snapshot()

@app.delete('/api/fault-lab/{device}')
async def clear_fault(device: str):
    fault_lab.active.pop(device, None)
    return fault_lab.snapshot()
