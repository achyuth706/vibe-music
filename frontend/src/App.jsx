import { useState, useRef } from 'react'
import { AnimatePresence } from 'framer-motion'

import Background from './components/Background'
import HeroInput from './components/HeroInput'
import AgentPanel from './components/AgentPanel'
import PlaylistReveal from './components/PlaylistReveal'
import { API_BASE, AGENTS } from './constants'

// --------------------------------------------------------------------------
// Initial agent state — all four agents start waiting
// --------------------------------------------------------------------------
const makeInitialAgents = () =>
  Object.fromEntries(
    AGENTS.map((a) => [a.id, { status: 'waiting', statusText: a.idleText, data: {} }])
  )

// Agent order for computing which one to activate next
const AGENT_ORDER = AGENTS.map((a) => a.id)

// --------------------------------------------------------------------------
// App
// --------------------------------------------------------------------------
export default function App() {
  const [phase, setPhase]               = useState('idle')      // idle | generating | done | error
  const [agentStates, setAgentStates]   = useState(makeInitialAgents)
  const [brief, setBrief]               = useState(null)
  const [playlist, setPlaylist]         = useState([])
  const [linerNotes, setLinerNotes]     = useState('')
  const [rejectedCount, setRejectedCount] = useState(0)
  const [error, setError]               = useState('')
  const [prompt, setPrompt]             = useState('')
  const esRef                           = useRef(null)

  // ---- Generate -----------------------------------------------------------
  const handleGenerate = (userPrompt) => {
    // Close any prior connection
    esRef.current?.close()

    setPrompt(userPrompt)
    setPhase('generating')
    setAgentStates(makeInitialAgents())
    setBrief(null)
    setPlaylist([])
    setLinerNotes('')
    setRejectedCount(0)
    setError('')

    // Mark the first agent active immediately so the panel isn't all grey
    setAgentStates((prev) => ({
      ...prev,
      vibe_interpreter: {
        ...prev.vibe_interpreter,
        status:     'active',
        statusText: AGENTS[0].activeText,
      },
    }))

    const url = `${API_BASE}/generate?prompt=${encodeURIComponent(userPrompt)}`
    const es  = new EventSource(url)
    esRef.current = es

    es.onmessage = (event) => {
      let payload
      try { payload = JSON.parse(event.data) } catch { return }

      const { agent, status: statusText, state = {} } = payload

      if (agent === 'error') {
        setError(statusText || 'Something went wrong.')
        setPhase('error')
        es.close()
        return
      }

      if (agent === 'done') {
        setPlaylist(state.final_playlist  ?? [])
        setLinerNotes(state.liner_notes   ?? '')
        setRejectedCount((state.rejected  ?? []).length)
        setBrief(state.brief              ?? null)
        setPhase('done')
        es.close()
        return
      }

      // For a normal agent event: the node just FINISHED.
      // Mark it done, activate the next one.
      setAgentStates((prev) => {
        const updated = { ...prev }

        updated[agent] = {
          status:     'done',
          statusText: statusText || `${agent} completed`,
          data:       state,
        }

        // Also cache the brief directly so AgentCard can show tag pills
        if (agent === 'vibe_interpreter' && state.brief) {
          setBrief(state.brief)
        }

        // Activate the next agent in line
        const idx  = AGENT_ORDER.indexOf(agent)
        const next = AGENT_ORDER[idx + 1]
        if (next) {
          const nextMeta = AGENTS.find((a) => a.id === next)
          updated[next] = {
            ...updated[next],
            status:     'active',
            statusText: nextMeta?.activeText ?? 'Working...',
          }
        }

        return updated
      })
    }

    es.onerror = () => {
      setError('Lost connection to the backend. Is the server running on port 8000?')
      setPhase('error')
      es.close()
    }
  }

  // ---- Reset --------------------------------------------------------------
  const handleReset = () => {
    esRef.current?.close()
    setPhase('idle')
    setPrompt('')
  }

  // ---- Render -------------------------------------------------------------
  return (
    <div className="relative min-h-screen bg-night text-cream font-body overflow-x-hidden">
      {/* Film grain overlay */}
      <div className="grain" aria-hidden="true" />

      {/* Drifting gradient background */}
      <Background />

      {/* Page transitions */}
      <AnimatePresence mode="wait">
        {phase === 'idle' && (
          <HeroInput key="hero" onGenerate={handleGenerate} />
        )}

        {(phase === 'generating' || phase === 'error') && (
          <AgentPanel
            key="agents"
            agentStates={agentStates}
            brief={brief}
            prompt={prompt}
            error={error}
            onRetry={handleReset}
          />
        )}

        {phase === 'done' && (
          <PlaylistReveal
            key="playlist"
            playlist={playlist}
            linerNotes={linerNotes}
            brief={brief}
            rejectedCount={rejectedCount}
            prompt={prompt}
            onNewPlaylist={handleReset}
          />
        )}
      </AnimatePresence>
    </div>
  )
}
