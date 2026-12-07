import { useTelemetrySocket } from './hooks/useTelemetrySocket'
import MachineCard from './components/MachineCard'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export default function App() {
  const { machines, connected, diagnostics } = useTelemetrySocket(API_BASE)
  const machineIds = Object.keys(machines).sort()

  return (
    <div className="app">
      <header className="app__header">
        <div>
          <h1>ServiceIQ | Device Diagnostics</h1>
          <p className="app__subtitle">
            Live machine telemetry streamed over MQTT into FastAPI, pushed here over WebSockets.
          </p>
        </div>
        <div className={`connection-badge ${connected ? 'connection-badge--up' : 'connection-badge--down'}`}>
          ● {connected ? 'LIVE' : 'RECONNECTING'}
        </div>
      </header>

      {machineIds.length === 0 ? (
        <p className="app__empty">
          Waiting for telemetry — is the simulator running? (<code>python simulator/simulate.py</code>)
        </p>
      ) : (
        <div className="machine-grid">
          {machineIds.map((id) => (
            <MachineCard key={id} id={id} state={machines[id]} />
          ))}
        </div>
      )}
      <section className="diagnostics">
        <h2>Diagnostics</h2>
        <p>Processed samples: {diagnostics.processed.toLocaleString()} · Active incidents: {diagnostics.active.length}</p>
        <div className="machine-grid">{diagnostics.active.map(i => <article className="machine-card status-warning" key={i.id}>
          <strong>{i.machine_id} · {i.code} · {i.severity}</strong><h3>{i.title}</h3>
          <p>{i.possible_cause}</p><p>Correlated samples: {i.samples}</p>
          <h4>Guided troubleshooting (simulation)</h4><ol>{i.steps.map(step => <li key={step}>{step}</li>)}</ol>
        </article>)}</div>
        <h2>Fault timeline</h2>
        {diagnostics.events.length === 0 && <p>No diagnostic events yet.</p>}
        {diagnostics.events.slice(0, 30).map((e, index) => <div className="event-row" key={`${e.timestamp}-${index}`}><time>{new Date(e.timestamp).toLocaleTimeString()}</time> <strong>{e.machine_id}</strong> {e.message}</div>)}
        <h2>Resolved incidents</h2>
        {diagnostics.history.slice(0, 20).map(i => <div className="event-row" key={i.id}>{i.machine_id} · {i.code} · {i.title} · {i.samples} samples</div>)}
      </section>
    </div>
  )
}
