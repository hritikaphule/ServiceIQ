import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from . import mqtt_client
from .state import store

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

_background_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    _background_tasks.extend(mqtt_client.start_background_tasks())
    try:
        yield
    finally:
        for task in _background_tasks:
            task.cancel()
        await asyncio.gather(*_background_tasks, return_exceptions=True)


app = FastAPI(title="ServiceIQ", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # demo project — lock this down before any real deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}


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
