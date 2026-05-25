import { useState, useRef, useEffect } from 'react'
import { motion } from 'framer-motion'
import TrackRow from './TrackRow'

export default function PlaylistReveal({ playlist, linerNotes, brief, rejectedCount, prompt, onNewPlaylist }) {
  const [playingId, setPlayingId] = useState(null)
  const audioRef = useRef(null)

  // Stop audio when the component unmounts (user navigates away or a new
  // generation starts and AnimatePresence removes this component).
  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause()
        audioRef.current.currentTime = 0
        audioRef.current = null
      }
    }
  }, [])

  const stopAudio = () => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current.currentTime = 0
      audioRef.current = null
    }
    setPlayingId(null)
  }

  const handlePlay = (track, id) => {
    // Toggle: click the same track to pause
    if (playingId === id) {
      stopAudio()
      return
    }
    // Stop anything currently playing
    stopAudio()
    const audio = new Audio(track.preview_url)
    audio.play().catch(() => {})
    audio.onended = () => setPlayingId(null)
    audioRef.current = audio
    setPlayingId(id)
  }

  const handleNew = () => {
    stopAudio()
    onNewPlaylist()
  }

  const tags = brief?.tags ?? []

  return (
    <motion.div
      className="relative z-10 min-h-screen px-6 py-16"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.5 }}
    >
      <div className="w-full max-w-2xl mx-auto">

        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-10"
        >
          <div className="flex items-start justify-between gap-4 mb-3">
            <div>
              <p className="text-faint font-body text-xs tracking-widest uppercase mb-2">
                Your playlist
              </p>
              <h1
                className="font-display font-bold text-cream leading-tight"
                style={{ fontSize: 'clamp(1.75rem, 5vw, 2.75rem)', letterSpacing: '-0.02em' }}
              >
                {prompt}
              </h1>
            </div>
            <button
              onClick={handleNew}
              className="flex-shrink-0 mt-1 text-xs font-body text-faint hover:text-silver border border-white/8 hover:border-white/15 px-3 py-1.5 rounded transition-all"
            >
              ← New
            </button>
          </div>

          {/* Tag pills */}
          {tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mt-3">
              {tags.map((tag) => (
                <span key={tag} className="px-2 py-0.5 rounded-full text-xs font-body bg-electric/8 text-electric/80 border border-electric/15">
                  {tag}
                </span>
              ))}
            </div>
          )}
        </motion.div>

        {/* Liner notes — styled like the back of a vinyl sleeve */}
        {linerNotes && (
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.5 }}
            className="mb-10 relative"
          >
            <div className="absolute -left-3 top-0 bottom-0 w-px bg-gradient-to-b from-gold/40 via-gold/20 to-transparent" />
            <p
              className="font-display italic text-silver/80 leading-relaxed pl-4"
              style={{ fontSize: 'clamp(0.95rem, 2vw, 1.1rem)', fontVariationSettings: '"opsz" 24' }}
            >
              {linerNotes}
            </p>
          </motion.div>
        )}

        {/* Section label */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.25 }}
          className="flex items-center gap-3 mb-4"
        >
          <div className="h-px flex-1 bg-white/6" />
          <span className="text-xs font-body text-faint/60 tracking-widest uppercase">
            {playlist.length} tracks
          </span>
          <div className="h-px flex-1 bg-white/6" />
        </motion.div>

        {/* Track list */}
        <div className="flex flex-col gap-1">
          {playlist.map((track, i) => (
            <TrackRow
              key={`${track.name}-${track.artist}-${i}`}
              track={track}
              position={i + 1}
              isPlaying={playingId === i + 1}
              onPlay={handlePlay}
              custom={i}
            />
          ))}
        </div>

        {/* Footer — subtle curation note */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: playlist.length * 0.045 + 0.4 }}
          className="mt-8 pt-6 border-t border-white/6 flex items-center justify-between gap-4"
        >
          <p className="text-xs font-body text-faint/50">
            {rejectedCount > 0 && (
              <>{rejectedCount} tracks considered and cut by the Flow Architect.</>
            )}
          </p>
          <span className="text-xs font-body text-faint/30 tracking-wider uppercase">
            VibeMusic
          </span>
        </motion.div>
      </div>
    </motion.div>
  )
}
