import { motion, AnimatePresence } from 'framer-motion'

// Derive a clean, human-friendly status line for the done state.
// Reads structured fields from `data` (the SSE state delta) instead of
// the raw backend log string. Falls back to rawStatusText if data is missing.
function getFriendlyDoneText(agentId, data, rawStatusText) {
  switch (agentId) {
    case 'vibe_interpreter':
      // BriefSummary already renders the full detail below — no text needed here.
      return null

    case 'scout': {
      const count = data?.candidates_count
      return count != null
        ? `Surfaced ${count} candidate tracks from Last.fm`
        : rawStatusText
    }

    case 'flow_architect': {
      const seq = data?.sequenced?.length
      const rej = data?.rejected?.length
      return seq != null
        ? `Sequenced ${seq} tracks into the energy arc · cut ${rej ?? 0}`
        : rawStatusText
    }

    case 'curator':
      return 'Finalised the playlist and wrote the liner notes.'

    default:
      return rawStatusText
  }
}

// Formats the brief's tag/tempo/arc data as a small inline summary
function BriefSummary({ data }) {
  const brief = data?.brief
  if (!brief || !brief.tags) return null

  return (
    <motion.div
      initial={{ opacity: 0, height: 0 }}
      animate={{ opacity: 1, height: 'auto' }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
      className="mt-3 pt-3 border-t border-white/6"
    >
      {/* Tag pills */}
      <div className="flex flex-wrap gap-1.5 mb-2">
        {brief.tags?.map((tag) => (
          <span
            key={tag}
            className="px-2 py-0.5 rounded-full text-xs font-medium bg-gold/10 text-gold border border-gold/20"
          >
            {tag}
          </span>
        ))}
      </div>
      {/* Metadata row */}
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-silver/70 font-body">
        {brief.tempo_range && (
          <span>{brief.tempo_range[0]}–{brief.tempo_range[1]} BPM</span>
        )}
        {brief.era && brief.era !== 'any' && <span>{brief.era}</span>}
        {brief.obscurity && <span className="capitalize">{brief.obscurity}</span>}
      </div>
      {/* Arc */}
      {brief.arc && (
        <p className="mt-1.5 text-xs text-silver/60 font-display italic" style={{ fontVariationSettings: '"opsz" 12' }}>
          "{brief.arc}"
        </p>
      )}
    </motion.div>
  )
}

// Shows count of candidates found by Scout
function ScoutSummary({ data }) {
  const count = data?.candidates_count
  if (!count) return null
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="mt-2 text-xs text-silver/60"
    >
      {count} tracks surfaced from Last.fm
    </motion.div>
  )
}

// Shows sequenced / rejected count from Flow Architect
function FlowSummary({ data }) {
  const sequenced = data?.sequenced?.length
  const rejected  = data?.rejected?.length
  if (!sequenced) return null
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.3 }}
      className="mt-2 text-xs text-silver/60"
    >
      {sequenced} tracks sequenced · {rejected ?? 0} cut
    </motion.div>
  )
}

const DATA_SUMMARIES = {
  vibe_interpreter: BriefSummary,
  scout:            ScoutSummary,
  flow_architect:   FlowSummary,
  curator:          () => null,
}

// Status indicator — spinner, checkmark, or dim dot
function StatusDot({ status }) {
  if (status === 'done') {
    return (
      <motion.div
        initial={{ scale: 0, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: 'spring', stiffness: 260, damping: 18 }}
        className="w-5 h-5 rounded-full bg-gold/20 border border-gold/50 flex items-center justify-center flex-shrink-0"
      >
        <svg className="w-2.5 h-2.5 text-gold" fill="none" viewBox="0 0 12 10">
          <path d="M1 5l3.5 3.5L11 1" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
        </svg>
      </motion.div>
    )
  }
  if (status === 'active') {
    return (
      <div className="w-5 h-5 flex items-center justify-center flex-shrink-0">
        <motion.div
          className="w-2 h-2 rounded-full bg-gold"
          animate={{ opacity: [1, 0.3, 1], scale: [1, 0.8, 1] }}
          transition={{ duration: 1.4, repeat: Infinity, ease: 'easeInOut' }}
        />
      </div>
    )
  }
  // waiting
  return (
    <div className="w-5 h-5 flex items-center justify-center flex-shrink-0">
      <div className="w-1.5 h-1.5 rounded-full bg-faint/40" />
    </div>
  )
}

export default function AgentCard({ agent, status, statusText, data, index }) {
  const DataSummary = DATA_SUMMARIES[agent.id]

  // Border and background shift based on status
  const borderStyle =
    status === 'active'
      ? '1px solid rgba(244,164,67,0.5)'
      : status === 'done'
      ? '1px solid rgba(244,164,67,0.18)'
      : '1px solid rgba(255,255,255,0.05)'

  const bgStyle =
    status === 'active'
      ? 'rgba(36, 30, 46, 0.95)'
      : status === 'done'
      ? 'rgba(28, 25, 36, 0.9)'
      : 'rgba(26, 23, 32, 0.75)'

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.07, duration: 0.4 }}
    >
      <motion.div
        className="relative rounded-xl p-4 overflow-hidden"
        animate={{
          border: borderStyle,
          backgroundColor: bgStyle,
          boxShadow:
            status === 'active'
              ? [
                  '0 0 0 0 rgba(244,164,67,0)',
                  '0 0 24px 0 rgba(244,164,67,0.12), 0 0 8px 0 rgba(155,109,255,0.08)',
                  '0 0 24px 0 rgba(155,109,255,0.12), 0 0 8px 0 rgba(244,164,67,0.08)',
                  '0 0 0 0 rgba(244,164,67,0)',
                ]
              : status === 'done'
              ? '0 0 16px 0 rgba(244,164,67,0.06)'
              : '0 0 0 0 rgba(0,0,0,0)',
        }}
        transition={{
          boxShadow: status === 'active' ? { duration: 2.5, repeat: Infinity } : { duration: 0.4 },
          border:          { duration: 0.35 },
          backgroundColor: { duration: 0.35 },
        }}
        style={{ border: borderStyle, backgroundColor: bgStyle }}
      >
        {/* Shimmer sweep when active */}
        {status === 'active' && (
          <div className="absolute inset-0 shimmer pointer-events-none" />
        )}

        <div className="relative flex items-start gap-3">
          {/* Icon */}
          <div className={`text-xl mt-0.5 flex-shrink-0 transition-opacity duration-300 ${status === 'waiting' ? 'opacity-25' : 'opacity-100'}`}>
            {agent.icon}
          </div>

          {/* Content */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between gap-2">
              <span
                className={`text-xs font-body font-medium tracking-widest uppercase transition-colors duration-300 ${
                  status === 'waiting' ? 'text-faint' : status === 'active' ? 'text-gold' : 'text-silver'
                }`}
              >
                {agent.label}
              </span>
              <StatusDot status={status} />
            </div>

            {/* Live status text — friendly for done, raw activeText/idleText otherwise */}
            {(() => {
              const display = status === 'done'
                ? getFriendlyDoneText(agent.id, data, statusText)
                : statusText
              if (!display) return null
              return (
                <AnimatePresence mode="wait">
                  <motion.p
                    key={display}
                    initial={{ opacity: 0, y: 4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.25 }}
                    className={`mt-1 text-sm font-body leading-relaxed transition-colors ${
                      status === 'waiting' ? 'text-faint/60' : 'text-silver/80'
                    }`}
                  >
                    {display}
                  </motion.p>
                </AnimatePresence>
              )
            })()}

            {/* Agent-specific data reveal when done */}
            <AnimatePresence>
              {status === 'done' && DataSummary && (
                <DataSummary data={data} />
              )}
            </AnimatePresence>
          </div>
        </div>
      </motion.div>
    </motion.div>
  )
}
