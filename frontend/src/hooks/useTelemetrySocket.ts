import { useEffect, useRef, useState } from 'react'
import type { MachinesSnapshot, ServerMessage, Diagnostics } from '../types'

const HISTORY_LIMIT = 60
const RECONNECT_DELAY_MS = 2000

function wsUrlFromApiBase(apiBase: string): string {
  const url = new URL(apiBase)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.pathname = '/ws'
  return url.toString()
}

export function useTelemetrySocket(apiBase: string) {
  const [machines, setMachines] = useState<MachinesSnapshot>({})
  const [diagnostics, setDiagnostics] = useState<Diagnostics>({processed: 0, active: [], history: [], events: []})
  const [connected, setConnected] = useState(false)
  const reconnectTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    let cancelled = false
    let socket: WebSocket | null = null

    const connect = () => {
      if (cancelled) return
      socket = new WebSocket(wsUrlFromApiBase(apiBase))

      socket.onopen = () => setConnected(true)

      socket.onmessage = (event) => {
        const message: ServerMessage = JSON.parse(event.data)
        if (message.diagnostics) setDiagnostics(message.diagnostics)
        if (message.type === 'snapshot') {
          setMachines(message.data)
        } else if (message.type === 'telemetry') {
          const reading = message.data
          setMachines((prev) => {
            const existing = prev[reading.machine_id]
            const history = [...(existing?.history ?? []), reading].slice(-HISTORY_LIMIT)
            return { ...prev, [reading.machine_id]: { latest: reading, history } }
          })
        }
      }

      socket.onclose = () => {
        setConnected(false)
        if (!cancelled) {
          reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY_MS)
        }
      }

      socket.onerror = () => {
        socket?.close()
      }
    }

    connect()

    return () => {
      cancelled = true
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
      socket?.close()
    }
  }, [apiBase])

  return { machines, connected, diagnostics }
}
