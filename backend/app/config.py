"""Environment-driven configuration.

Local dev (no external services): leave everything at its default and the
backend spins up its own in-process MQTT broker.

Docker Compose / production: set MQTT_BROKER_HOST to point at a real broker
(e.g. the `mosquitto` service) and MQTT_EMBED_BROKER=false.
"""

import os

MQTT_HOST = os.getenv("MQTT_BROKER_HOST", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
EMBED_BROKER = os.getenv("MQTT_EMBED_BROKER", "true").lower() == "true"
TELEMETRY_TOPIC = os.getenv("MQTT_TELEMETRY_TOPIC", "plant/+/telemetry")
HISTORY_LENGTH = int(os.getenv("TELEMETRY_HISTORY_LENGTH", "200"))
