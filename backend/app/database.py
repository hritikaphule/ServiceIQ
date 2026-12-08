"""Optional PostgreSQL persistence; one writer process for this demo."""
import os
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

class Database:
    def __init__(self):
        self.engine = None

    async def start(self):
        url = os.getenv('DATABASE_URL')
        if not url:
            return
        self.engine = create_async_engine(url, pool_pre_ping=True)
        async with self.engine.begin() as conn:
            await conn.execute(text('CREATE TABLE IF NOT EXISTS telemetry (id BIGSERIAL PRIMARY KEY, machine_id TEXT NOT NULL, recorded_at TIMESTAMPTZ NOT NULL, payload JSONB NOT NULL)'))
            await conn.execute(text('CREATE INDEX IF NOT EXISTS telemetry_machine_time ON telemetry(machine_id, recorded_at DESC, id DESC)'))
            await conn.execute(text('CREATE TABLE IF NOT EXISTS diagnostic_checkpoint (id INTEGER PRIMARY KEY, payload JSONB NOT NULL)'))
            await conn.execute(text('CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, machine_id TEXT NOT NULL, opened_at TIMESTAMPTZ NOT NULL, payload JSONB NOT NULL)'))
            await conn.execute(text('CREATE INDEX IF NOT EXISTS incidents_machine_time ON incidents(machine_id, opened_at DESC)'))

    async def save(self, reading, snapshot):
        if not self.engine:
            return
        import json
        async with self.engine.begin() as conn:
            await conn.execute(text('INSERT INTO telemetry(machine_id, recorded_at, payload) VALUES (:m,:t,CAST(:p AS jsonb))'), {'m':reading.machine_id,'t':reading.timestamp,'p':reading.model_dump_json()})
            await conn.execute(text('INSERT INTO diagnostic_checkpoint VALUES (1,CAST(:p AS jsonb)) ON CONFLICT (id) DO UPDATE SET payload=EXCLUDED.payload'), {'p':json.dumps(snapshot)})
            from datetime import datetime
            for incident in snapshot['active'] + snapshot['history'][:1]:
                await conn.execute(text('INSERT INTO incidents VALUES (:id,:m,:t,CAST(:p AS jsonb)) ON CONFLICT (id) DO UPDATE SET payload=EXCLUDED.payload'), {'id':incident['id'],'m':incident['machine_id'],'t':datetime.fromisoformat(incident['opened_at']),'p':json.dumps(incident)})

    async def restore(self, limit):
        if not self.engine:
            return None, []
        async with self.engine.connect() as conn:
            checkpoint = (await conn.execute(text('SELECT payload FROM diagnostic_checkpoint WHERE id=1'))).scalar_one_or_none()
            rows = (await conn.execute(text('SELECT payload FROM (SELECT payload, recorded_at, id, row_number() OVER (PARTITION BY machine_id ORDER BY recorded_at DESC,id DESC) AS rn FROM telemetry) q WHERE rn<=:n ORDER BY recorded_at,id'), {'n':limit})).scalars().all()
        return checkpoint, rows

    async def history(self, kind, machine_id, limit, offset):
        if not self.engine:
            return None
        table, stamp = {'telemetry':('telemetry','recorded_at'),'incidents':('incidents','opened_at')}[kind]
        where = 'WHERE machine_id=:m' if machine_id else ''
        async with self.engine.connect() as conn:
            return (await conn.execute(text(f'SELECT payload FROM {table} {where} ORDER BY {stamp} DESC,id DESC LIMIT :n OFFSET :o'), {'m':machine_id,'n':limit,'o':offset})).scalars().all()

    async def close(self):
        if self.engine:
            await self.engine.dispose()
            self.engine = None

db = Database()
