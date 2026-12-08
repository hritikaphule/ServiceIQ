"""Run against a dedicated, fresh local ServiceIQ benchmark instance only."""
import asyncio, json, time, statistics, uuid, argparse
from datetime import datetime, timezone
from urllib.request import urlopen
import aiomqtt

def get(path):
    with urlopen('http://127.0.0.1:8000/api/'+path, timeout=10) as r:
        return json.load(r)

async def run(n):
    assert get('health')['storage']=='postgresql', 'PostgreSQL required'
    assert not get('serial')['enabled'], 'Disable serial for benchmark'
    assert not get('machines'), 'Use a fresh benchmark database and stop simulators'
    mid='benchmark-'+uuid.uuid4().hex[:8]
    start=time.perf_counter()
    async with aiomqtt.Client('127.0.0.1',port=1883) as client:
        for i in range(n):
            await client.publish(f'plant/{mid}/telemetry', json.dumps(dict(machine_id=mid,timestamp=datetime.now(timezone.utc).isoformat(),temperature_c=55,vibration_mm_s=1.2,cycle_count=i,status='OK')),qos=1)
        deadline=time.monotonic()+300
        while get('diagnostics')['processed']<n:
            if time.monotonic()>deadline: raise TimeoutError('Ingestion did not finish')
            await asyncio.sleep(.5)
    elapsed=time.perf_counter()-start
    ids=[]
    for offset in range(0,n+500,500):
        rows=get(f'archive/telemetry?machine_id={mid}&limit=500&offset={offset}')
        ids.extend(r['cycle_count'] for r in rows)
        if len(rows)<500: break
    assert sorted(ids)==list(range(n)), 'Missing or duplicate archived readings'
    report=dict(published=n,verified_archived=len(ids),elapsed_seconds=round(elapsed,3),events_per_second=round(n/elapsed,2),machine_id=mid)
    print(json.dumps(report,indent=2))
    with open('benchmark-results.json','w') as f: json.dump(report,f,indent=2)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--events',type=int,default=10000); a=p.parse_args()
    assert a.events>0
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner: runner.run(run(a.events))
