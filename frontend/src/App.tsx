import { useState } from 'react'
import { useTelemetrySocket } from './hooks/useTelemetrySocket'
import BenchmarkLab from './BenchmarkLab'
import FaultLab from './FaultLab'
import MachineCard from './components/MachineCard'
import Sparkline from './components/Sparkline'
import type { Incident } from './types'
const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'
const pages = ['Overview', 'Devices', 'Diagnostics', 'Logs', 'History', 'Fault Lab', 'Benchmark Lab'] as const
export default function App() {
 const { machines, connected, diagnostics } = useTelemetrySocket(API_BASE)
 const [page,setPage] = useState<typeof pages[number]>('Overview')
 const [device,setDevice] = useState('')
 const [query,setQuery] = useState('')
 const [severity,setSeverity] = useState('All')
 const [selected,setSelected] = useState('')
 const [checks,setChecks] = useState<Record<string,boolean>>({})
 const ids=Object.keys(machines).sort()
 const current=machines[device || ids[0]]
 const incidents=[...diagnostics.active,...diagnostics.history]
 const incident=incidents.find(i=>i.id===selected)
 const matches=(s:string)=>s.toLowerCase().includes(query.toLowerCase())
 const filtered=(items:Incident[])=>items.filter(i=>(!device||i.machine_id===device)&&(severity==='All'||i.severity===severity)&&matches(`${i.machine_id} ${i.code} ${i.title}`))
 const events=diagnostics.events.filter(e=>(!device||e.machine_id===device)&&matches(`${e.machine_id} ${e.message}`))
 const table=(items:Incident[]) => <div className="table-wrap"><table><thead><tr><th>Device</th><th>Code</th><th>Severity</th><th>Condition</th><th>Opened</th><th>Samples</th></tr></thead><tbody>{filtered(items).map(i=><tr key={i.id}><td>{i.machine_id}</td><td><button className="link" onClick={()=>setSelected(i.id)}>{i.code}</button></td><td><span className={`pill ${i.severity.toLowerCase()}`}>{i.severity}</span></td><td>{i.title}</td><td>{new Date(i.opened_at).toLocaleTimeString()}</td><td>{i.samples}</td></tr>)}</tbody></table>{!filtered(items).length&&<p className="muted">No matching incidents.</p>}</div>
 const timeline=()=> <div className="timeline">{events.slice(0,100).map((e,n)=><div className="event-row" key={`${e.timestamp}-${n}`}><time>{new Date(e.timestamp).toLocaleTimeString()}</time><strong>{e.machine_id}</strong><span>{e.message}</span></div>)}{!events.length&&<p className="muted">No matching events.</p>}</div>
 return <div className="shell"><aside className="sidebar"><div className="brand">Service<span>IQ</span><small>DEVICE SERVICE CONSOLE</small></div><nav>{pages.map((p,n)=><button key={p} className={page===p?'nav active':'nav'} onClick={()=>{setPage(p);setQuery('');setDevice('');setSeverity('All')}}><span>{['◈','▣','⊕','≡','◷','⚡','◴'][n]}</span>{p}</button>)}</nav><div className="sidefoot">SIMULATION ENVIRONMENT<br/>MQTT / FastAPI / WebSocket</div></aside><main className="workspace"><header className="app__header"><div><div className="eyebrow">SERVICE OPERATIONS / {page.toUpperCase()}</div><h1>{page==='Overview'?'Equipment health':page}</h1><p className="app__subtitle">Live device telemetry and diagnostic intelligence</p></div><div className={`connection-badge ${connected?'connection-badge--up':'connection-badge--down'}`}>● {connected?'LIVE':'RECONNECTING'}</div></header>
 {page==='Overview'&&<><div className="kpis">{[['Devices observed',ids.length],['Healthy',ids.filter(id=>machines[id].latest.status==='OK').length],['Active incidents',diagnostics.active.length],['Samples processed',diagnostics.processed.toLocaleString()]].map(([label,value])=><div className="panel kpi" key={label}><small>{label}</small><strong>{value}</strong></div>)}</div><h2>Equipment fleet</h2><div className="machine-grid">{ids.map(id=><button className="machine-select" key={id} onClick={()=>{setDevice(id);setPage('Devices')}}><MachineCard id={id} state={machines[id]}/></button>)}</div>{!ids.length&&<p>Waiting for simulator telemetry.</p>}<section className="panel"><h2>Active diagnostics</h2>{table(diagnostics.active)}</section><section className="panel"><h2>Recent fault activity</h2>{timeline()}</section></>}
 {page!=='Overview'&&page!=='Fault Lab'&&page!=='Benchmark Lab'&&<div className="filters"><select aria-label="Device filter" value={device} onChange={e=>setDevice(e.target.value)}><option value="">{page==='Devices'?'First available device':'All devices'}</option>{ids.map(id=><option key={id}>{id}</option>)}</select>{page!=='Devices'&&<input aria-label="Search" placeholder="Search device, code or message" value={query} onChange={e=>setQuery(e.target.value)}/>} {(page==='Diagnostics'||page==='History')&&<select aria-label="Severity" value={severity} onChange={e=>setSeverity(e.target.value)}>{['All','WARNING','FAULT'].map(s=><option key={s}>{s}</option>)}</select>}</div>}
 {page==='Devices'&&current&&<><MachineCard id={current.latest.machine_id} state={current}/><div className="charts">{(['temperature_c','vibration_mm_s'] as const).map((key,n)=><section className="panel" key={key}><h2>{n?'Vibration (mm/s)':'Temperature (°C)'}</h2><strong className="reading">{current.latest[key].toFixed(2)}</strong><div className="chart"><Sparkline values={current.history.map(r=>r[key])} color={n?'#a78bfa':'#22d3c8'} width={320} height={110}/></div><small className="muted">Recent {current.history.length} readings · auto-scaled</small></section>)}</div><section className="panel"><h2>Device incidents</h2>{table(incidents.filter(i=>i.machine_id===current.latest.machine_id))}</section></>}
 {page==='Diagnostics'&&<section className="panel"><h2>Active incidents</h2>{table(diagnostics.active)}</section>}
 {page==='Logs'&&<section className="panel"><h2>Diagnostic event log</h2>{timeline()}</section>}
 {page==='History'&&<section className="panel"><h2>Resolved incidents</h2>{table(diagnostics.history)}</section>}
 {page==='Fault Lab'&&<FaultLab api={API_BASE} devices={ids}/>}
 {page==='Benchmark Lab'&&<BenchmarkLab/>}
 {incident&&page!=='Benchmark Lab'&&<section className="panel detail" aria-label="Incident details"><button className="close" onClick={()=>setSelected('')}>Close ×</button><div className="eyebrow">{incident.machine_id} / {incident.code}</div><h2>{incident.title}</h2><span className={`pill ${incident.severity.toLowerCase()}`}>{incident.severity}</span><p>{incident.resolved_at?'Resolved '+new Date(incident.resolved_at).toLocaleTimeString():'Active incident'}</p><h3>Possible root cause</h3><p>{incident.possible_cause}</p><p>Correlated samples: {incident.samples}</p><h3>Guided troubleshooting</h3><p className="muted">Simulation only · checklist stored in this browser session</p><progress max={incident.steps.length} value={incident.steps.filter((_,n)=>checks[`${incident.id}-${n}`]).length}/>{incident.steps.map((step,n)=><label className="check" key={n}><input type="checkbox" checked={!!checks[`${incident.id}-${n}`]} onChange={e=>setChecks(old=>({...old,[`${incident.id}-${n}`]:e.target.checked}))}/>{step}</label>)}</section>}
 <footer>ServiceIQ · Synthetic equipment data · Not for real equipment servicing</footer></main></div>
}
