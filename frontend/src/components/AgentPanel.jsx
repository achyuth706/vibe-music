import { motion } from 'framer-motion'
import AgentCard from './AgentCard'
import { AGENTS } from '../constants'

export default function AgentPanel({ agentStates, brief, prompt, error, onRetry }) {
  return (
    <motion.div
      className="relative z-10 flex flex-col items-center justify-center min-h-screen px-6 py-12"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.4 }}
    >
      <div className="w-full max-w-xl">

        {/* Header */}
        <motion.div
          className="mb-8"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
        >
          <p className="text-faint font-body text-xs tracking-widest uppercase mb-2">
            Generating
          </p>
          <h2 className="font-display font-bold text-cream text-2xl leading-tight" style={{ letterSpacing: '-0.02em' }}>
            "{prompt}"
          </h2>
          <div className="mt-4 border-t border-white/6" />
        </motion.div>

        {/* Agent cards */}
        <div className="flex flex-col gap-3">
          {AGENTS.map((agent, i) => {
            const s = agentStates[agent.id]
            return (
              <AgentCard
                key={agent.id}
                agent={agent}
                status={s.status}
                statusText={s.statusText}
                data={s.data}
                index={i}
              />
            )
          })}
        </div>

        {/* Error state */}
        {error && (
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-6 p-4 rounded-xl border border-red-500/20 bg-red-500/5"
          >
            <p className="text-red-400 text-sm font-body mb-3">{error}</p>
            <button
              onClick={onRetry}
              className="text-xs font-body font-medium text-gold border border-gold/40 px-4 py-1.5 rounded hover:bg-gold/10 transition-colors"
            >
              ← Try again
            </button>
          </motion.div>
        )}

        {/* Subtle footer note — sets expectations for timing */}
        {!error && (
          <motion.p
            className="mt-6 text-center text-xs text-faint/50 font-body"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.8 }}
          >
            Scout and Flow Architect make live API calls — this takes 20–40 seconds.
          </motion.p>
        )}
      </div>
    </motion.div>
  )
}
