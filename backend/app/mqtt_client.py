import asyncio
import json
import logging

import aiomqtt

from . import config
from .models import TelemetryReading
from .state import store

logger = logging.getLogger("plc_dashboard.mqtt")


async def _run_embedded_broker_forever() -> None:
    """Runs an in-process MQTT broker (amqtt) for zero-dependency local dev.

    Not used when MQTT_EMBED_BROKER=false (e.g. in Docker Compose, where a
    real Mosquitto broker is used instead). Requires the process to be
    running on a selector event loop — see run.py.
    """
    from amqtt.broker import Broker
    from amqtt.contexts import BrokerConfig, ListenerConfig

    broker_config = BrokerConfig(
        listeners={"default": ListenerConfig(bind=f"0.0.0.0:{config.MQTT_PORT}")}
    )
    broker = Broker(broker_config)
    await broker.start()
    logger.info("Embedded MQTT broker listening on 0.0.0.0:%s", config.MQTT_PORT)
    try:
        await asyncio.Event().wait()  # run until cancelled
    finally:
        await broker.shutdown()


async def _subscribe_forever() -> None:
    while True:
        try:
            async with aiomqtt.Client(config.MQTT_HOST, port=config.MQTT_PORT) as client:
                logger.info(
                    "Connected to MQTT broker at %s:%s", config.MQTT_HOST, config.MQTT_PORT
                )
                await client.subscribe(config.TELEMETRY_TOPIC)
                async for message in client.messages:
                    try:
                        payload = json.loads(message.payload)
                        reading = TelemetryReading(**payload)
                        await store.ingest(reading)
                    except Exception:  # noqa: BLE001 - one bad message shouldn't kill the loop
                        logger.exception(
                            "Failed to process telemetry message: %r", message.payload
                        )
        except aiomqtt.MqttError as exc:
            logger.warning("MQTT connection lost (%s); retrying in 2s", exc)
            await asyncio.sleep(2)


def start_background_tasks() -> list[asyncio.Task]:
    """Kicks off the (optional) embedded broker and the telemetry subscriber."""
    tasks: list[asyncio.Task] = []
    if config.EMBED_BROKER:
        tasks.append(asyncio.create_task(_run_embedded_broker_forever()))
    tasks.append(asyncio.create_task(_subscribe_forever()))
    return tasks
