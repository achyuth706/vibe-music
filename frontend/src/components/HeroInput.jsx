import { useState } from 'react'
import { motion } from 'framer-motion'

const EXAMPLES = [
  'late night coding',
  'sunday morning slow burn',
  'gym session that builds then explodes',
  'rainy afternoon with a book',
  'pre-show backstage nerves',
]

export default function HeroInput({ onGenerate }) {
  const [value, setValue] = useState('')

  const submit = () => {
    const trimmed = value.trim()
    if (trimmed) onGenerate(trimmed)
  }

  const handleKey = (e) => {
    if (e.key === 'Enter') submit()
  }

  return (
    <motion.div
      className="relative z-10 flex flex-col items-center justify-center min-h-screen px-6"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0, y: -20 }}
      transition={{ duration: 0.5 }}
    >
      <div className="w-full max-w-2xl">

        {/* Wordmark */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1, duration: 0.6 }}
        >
          <p className="text-faint font-body text-xs tracking-[0.25em] uppercase mb-4">
            Multi-agent playlist generator
          </p>
          <h1
            className="gradient-text font-display font-black leading-none mb-3"
            style={{ fontSize: 'clamp(4rem, 12vw, 8rem)', letterSpacing: '-0.02em' }}
          >
            VibeMusic
          </h1>
          <p className="font-display italic font-light text-silver text-xl md:text-2xl mb-12" style={{ fontVariationSettings: '"opsz" 72' }}>
            A crew of AI agents. One perfect playlist.
          </p>
        </motion.div>

        {/* Divider */}
        <motion.div
          className="border-t border-white/8 mb-10"
          initial={{ scaleX: 0 }}
          animate={{ scaleX: 1 }}
          transition={{ delay: 0.35, duration: 0.6, ease: 'easeOut' }}
          style={{ transformOrigin: 'left' }}
        />

        {/* Input row */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.45, duration: 0.5 }}
          className="flex items-end gap-4 mb-6"
        >
          <div className="flex-1 relative group">
            <input
              type="text"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={handleKey}
              placeholder="describe a vibe or moment..."
              className="
                w-full bg-transparent text-cream text-xl font-body font-light
                pb-3 border-b border-white/12
                placeholder-faint
                focus:outline-none focus:border-gold/60
                transition-colors duration-300
              "
              style={{ caretColor: '#f4a443' }}
              autoFocus
            />
            {/* Animated focus underline */}
            <motion.div
              className="absolute bottom-0 left-0 h-px bg-gradient-to-r from-gold to-electric"
              initial={{ scaleX: 0, opacity: 0 }}
              whileFocus={{ scaleX: 1, opacity: 1 }}
              style={{ transformOrigin: 'left', width: '100%' }}
            />
          </div>

          <motion.button
            onClick={submit}
            disabled={!value.trim()}
            className="
              px-6 py-2.5 mb-1
              border border-gold/60 text-gold
              font-body font-medium text-sm tracking-widest uppercase
              rounded transition-all duration-200
              hover:bg-gold hover:text-night hover:border-gold
              disabled:opacity-25 disabled:cursor-not-allowed
              whitespace-nowrap
            "
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.97 }}
          >
            Generate →
          </motion.button>
        </motion.div>

        {/* Example pills */}
        <motion.div
          className="flex flex-wrap gap-2"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.65, duration: 0.5 }}
        >
          <span className="text-faint text-xs font-body self-center mr-1">Try:</span>
          {EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => setValue(ex)}
              className="
                px-3 py-1 rounded-full
                text-xs font-body text-silver/70
                border border-white/8
                hover:border-gold/30 hover:text-cream
                transition-all duration-200
              "
            >
              {ex}
            </button>
          ))}
        </motion.div>
      </div>
    </motion.div>
  )
}
