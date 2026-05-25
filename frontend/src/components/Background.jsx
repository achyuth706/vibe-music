import { motion } from 'framer-motion'

// Slow-drifting radial gradient orbs in the background.
// They move on a looping path so the scene never feels fully static.
export default function Background() {
  return (
    <div className="fixed inset-0 overflow-hidden pointer-events-none" style={{ zIndex: 0 }}>
      {/* Warm amber orb — top-left area */}
      <motion.div
        className="absolute rounded-full"
        style={{
          width: 600,
          height: 600,
          top: '-10%',
          left: '-15%',
          background: 'radial-gradient(circle, rgba(244,164,67,0.12) 0%, transparent 70%)',
          filter: 'blur(40px)',
        }}
        animate={{ x: [0, 40, 0], y: [0, 30, 0] }}
        transition={{ duration: 18, repeat: Infinity, ease: 'easeInOut' }}
      />

      {/* Electric violet orb — bottom-right area */}
      <motion.div
        className="absolute rounded-full"
        style={{
          width: 700,
          height: 700,
          bottom: '-20%',
          right: '-20%',
          background: 'radial-gradient(circle, rgba(155,109,255,0.10) 0%, transparent 70%)',
          filter: 'blur(60px)',
        }}
        animate={{ x: [0, -30, 0], y: [0, -40, 0] }}
        transition={{ duration: 22, repeat: Infinity, ease: 'easeInOut', delay: 4 }}
      />

      {/* Faint centre bloom — gives a sense of depth */}
      <motion.div
        className="absolute rounded-full"
        style={{
          width: 500,
          height: 500,
          top: '40%',
          left: '40%',
          transform: 'translate(-50%, -50%)',
          background: 'radial-gradient(circle, rgba(196,144,255,0.05) 0%, transparent 70%)',
          filter: 'blur(80px)',
        }}
        animate={{ scale: [1, 1.2, 1], opacity: [0.5, 1, 0.5] }}
        transition={{ duration: 12, repeat: Infinity, ease: 'easeInOut', delay: 2 }}
      />
    </div>
  )
}
