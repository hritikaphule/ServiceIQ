"""Optional serial telemetry source; loop:// is a local software simulation."""
import asyncio
import json
import os
import zlib
from datetime import datetime, timezone
from collections import deque
import serial
from .models import TelemetryReading
from .state import store

status = {'enabled': False, 'connected': False, 'accepted': 0, 'errors': 0}
events = deque(maxlen=100)

def report(code, message):
    status['errors'] += 1
    events.appendleft({'timestamp': datetime.now(timezone.utc).isoformat(), 'code': code, 'message': message})

def encode(payload):
    body = json.dumps(payload, separators=(',', ':')).encode()
    return body + b'|' + f'{zlib.crc32(body):08x}'.encode() + b'\n'

def decode(packet):
    body, checksum = packet.rstrip(b'\r\n').rsplit(b'|', 1)
    if checksum != f'{zlib.crc32(body):08x}'.encode():
        raise ValueError('checksum mismatch')
    return TelemetryReading.model_validate_json(body)

async def run():
    port = os.getenv('SERIAL_PORT')
    if not port:
        return
    status['enabled'] = True
    count = 0
    while True:
        link = None
        try:
            link = await asyncio.to_thread(serial.serial_for_url, port, baudrate=115200, timeout=1, write_timeout=1)
            status['connected'] = True
            while True:
                if port == 'loop://':
                    count += 1
                    payload = {'machine_id':'serial-05','timestamp':datetime.now(timezone.utc).isoformat(),'temperature_c':55,'vibration_mm_s':1.2,'cycle_count':count,'status':'OK'}
                    packet = encode(payload)
                    if count % 10 == 0:
                        packet = packet[:-9] + b'xxxxxxxx\n'
                    await asyncio.to_thread(link.write, packet)
                packet = await asyncio.to_thread(link.read_until, b'\n', 4096)
                if not packet:
                    report('D202','Serial read timeout')
                else:
                    try:
                        reading = decode(packet)
                    except ValueError as exc:
                        report('D203' if 'checksum mismatch' in str(exc) else 'D204', str(exc))
                    else:
                        await store.ingest(reading)
                        status['accepted'] += 1
                await asyncio.sleep(1 if port == 'loop://' else 0)
        except (serial.SerialException, OSError) as exc:
            report('D201' if status['connected'] else 'D205', str(exc))
        finally:
            status['connected'] = False
            if link is not None:
                await asyncio.to_thread(link.close)
        await asyncio.sleep(2)
