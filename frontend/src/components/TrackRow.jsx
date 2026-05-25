import { useState } from 'react'
import { motion } from 'framer-motion'

// Placeholder shown when cover_url is absent or fails to load.
// Matches the app's dark/amber palette rather than a flat grey box.
function CoverPlaceholder() {
  return (
    <div
      className="w-full h-full flex items-center justify-center"
      style={{
        background: 'linear-gradient(135deg, rgba(36,30,46,1) 0%, rgba(20,17,28,1) 100%)',
      }}
    >
      {/* Inline music-note SVG — no extra dependency needed */}
      <svg
        className="w-4 h-4"
        viewBox="0 0 24 24"
        fill="none"
        stroke="rgba(244,164,67,0.25)"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M9 18V5l12-2v13" />
        <circle cx="6" cy="18" r="3" />
        <circle cx="18" cy="16" r="3" />
      </svg>
    </div>
  )
}

function formatDuration(seconds) {
  if (!seconds) return '--:--'
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${m}:${s.toString().padStart(2, '0')}`
}

// Play / pause icon SVGs — kept inline to avoid adding an icon library
function PlayIcon() {
  return (
    <svg className="w-3.5 h-3.5" viewBox="0 0 12 14" fill="currentColor">
      <path d="M1.5 1.5l9 5-9 5V1.5z" />
    </svg>
  )
}
function PauseIcon() {
  return (
    <svg className="w-3.5 h-3.5" viewBox="0 0 12 14" fill="currentColor">
      <rect x="1.5" y="1.5" width="3" height="11" rx="1" />
      <rect x="7.5" y="1.5" width="3" height="11" rx="1" />
    </svg>
  )
}

export default function TrackRow({ track, position, isPlaying, onPlay, custom }) {
  const hasPreview = Boolean(track.preview_url)
  const hasCover   = Boolean(track.cover_url)
  const [imgError, setImgError] = useState(false)
  const showPlaceholder = !hasCover || imgError

  return (
    <motion.div
      custom={custom}
      variants={{
        hidden:  { opacity: 0, y: 16 },
        visible: (i) => ({
          opacity: 1,
          y: 0,
          transition: { delay: i * 0.045, duration: 0.35, ease: 'easeOut' },
        }),
      }}
      initial="hidden"
      animate="visible"
      className={`
        group flex items-center gap-4 px-4 py-3 rounded-xl
        border border-transparent
        transition-all duration-200
        ${isPlaying
          ? 'bg-gold/6 border-gold/15'
          : 'hover:bg-white/3 hover:border-white/6'
        }
      `}
    >
      {/* Track number */}
      <span className="w-6 text-right text-xs font-body text-faint/50 flex-shrink-0 tabular-nums">
        {isPlaying
          ? <motion.span animate={{ opacity: [1, 0.3, 1] }} transition={{ duration: 1.2, repeat: Infinity }} className="text-gold text-xs">♪</motion.span>
          : position
        }
      </span>

      {/* Cover art — placeholder if url is absent or returns a 404 */}
      <div className="w-10 h-10 rounded-lg overflow-hidden flex-shrink-0 bg-studio border border-white/6">
        {showPlaceholder ? (
          <CoverPlaceholder />
        ) : (
          <img
            src={track.cover_url}
            alt=""
            className="w-full h-full object-cover"
            loading="lazy"
            onError={() => setImgError(true)}
          />
        )}
      </div>

      {/* Title + artist */}
      <div className="flex-1 min-w-0">
        <p className={`text-sm font-body font-medium truncate transition-colors ${isPlaying ? 'text-gold' : 'text-cream'}`}>
          {track.name}
        </p>
        <p className="text-xs font-body text-silver/60 truncate mt-0.5">
          {track.artist}
        </p>
      </div>

      {/* Duration */}
      <span className="text-xs font-body text-faint/50 tabular-nums flex-shrink-0 w-10 text-right">
        {formatDuration(track.duration)}
      </span>

      {/* Play button */}
      <motion.button
        onClick={() => hasPreview && onPlay(track, position)}
        disabled={!hasPreview}
        className={`
          w-7 h-7 rounded-full flex items-center justify-center flex-shrink-0
          border transition-all duration-200
          ${isPlaying
            ? 'bg-gold text-night border-gold'
            : hasPreview
            ? 'border-white/10 text-silver/40 group-hover:border-gold/40 group-hover:text-gold'
            : 'border-white/5 text-faint/20 cursor-not-allowed'
          }
        `}
        whileHover={hasPreview ? { scale: 1.12 } : {}}
        whileTap={hasPreview ? { scale: 0.92 } : {}}
        title={hasPreview ? (isPlaying ? 'Pause preview' : 'Play 30s preview') : 'No preview available'}
      >
        {isPlaying ? <PauseIcon /> : <PlayIcon />}
      </motion.button>
    </motion.div>
  )
}
