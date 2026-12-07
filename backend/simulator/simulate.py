"""Publishes synthetic PLC telemetry over MQTT.

Stands in for real PLC/assembly-equipment traffic (the kind normally pulled
over MQTT/OPC-UA off the factory floor) so the dashboard has something to
show without needing real hardware. Point MQTT_BROKER_HOST at whatever
broker the backend is using — the embedded one for local dev, or the
`mosquitto` Compose service.
"""

import asyncio
import json
import logging
import os
import random
import sys
from datetime import datetime, timezone

import aiomqtt

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("plc_dashboard.simulator")

MQTT_HOST = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
PUBLISH_INTERVAL = float(os.getenv("SIMULATOR_INTERVAL_SECONDS", "1.5"))

MACHINES = [
    {"id": "press-01", "base_temp": 62.0, "base_vibration": 1.8},
    {"id": "weld-02", "base_temp": 78.0, "base_vibration": 2.4},
    {"id": "cnc-03", "base_temp": 55.0, "base_vibration": 1.2},
    {"id": "conveyor-04", "base_temp": 40.0, "base_vibration": 0.6},
]


class MachineSimState:
    """Random-walks a machine's readings and occasionally injects a fault window."""

    def __init__(self, machine_id: str, base_temp: float, base_vibration: float) -> None:
        self.machine_id = machine_id
        self.base_temp = base_temp
        self.base_vibration = base_vibration
        self.cycle_count = 0
        self.fault_ticks_remaining = 0

    def tick(self) -> dict:
        self.cycle_count += 1

        if self.fault_ticks_remaining == 0 and random.random() < 0.03:
            self.fault_ticks_remaining = random.randint(3, 6)

        temperature = self.base_temp + random.uniform(-1.5, 1.5)
        vibration = max(0.0, self.base_vibration + random.uniform(-0.3, 0.3))
        status = "OK"

        if self.fault_ticks_remaining > 0:
            self.fault_ticks_remaining -= 1
            temperature += random.uniform(8, 20)
            vibration += random.uniform(1.5, 3.5)
            status = "FAULT" if self.fault_ticks_remaining > 2 else "WARNING"

        return {
            "machine_id": self.machine_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature_c": round(temperature, 1),
            "vibration_mm_s": round(vibration, 2),
            "cycle_count": self.cycle_count,
            "status": status,
        }


async def main() -> None:
    states = [
        MachineSimState(m["id"], m["base_temp"], m["base_vibration"]) for m in MACHINES
    ]
    while True:
        try:
            async with aiomqtt.Client(MQTT_HOST, port=MQTT_PORT) as client:
                logger.info("Connected to broker at %s:%s", MQTT_HOST, MQTT_PORT)
                while True:
                    for state in states:
                        reading = state.tick()
                        topic = f"plant/{state.machine_id}/telemetry"
                        await client.publish(topic, payload=json.dumps(reading))
                    await asyncio.sleep(PUBLISH_INTERVAL)
        except aiomqtt.MqttError as exc:
            logger.warning("Lost connection to broker (%s); retrying in 2s", exc)
            await asyncio.sleep(2)


if __name__ == "__main__":
    # aiomqtt needs add_reader/add_writer support, which Windows' default
    # Proactor loop doesn't provide — force a selector loop there. See
    # backend/run.py for the fuller explanation.
    if sys.platform == "win32":
        asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
    else:
        asyncio.run(main())
