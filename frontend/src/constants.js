// Backend URL — set VITE_API_BASE at build time for production deployments.
// Falls back to localhost for local development.
export const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

// Agent metadata — display names, icons, descriptions shown in the panel
export const AGENTS = [
  {
    id:          'vibe_interpreter',
    label:       'Vibe Interpreter',
    icon:        '🎧',
    idleText:    'Waiting to parse your vibe...',
    activeText:  'Reading the room...',
  },
  {
    id:          'scout',
    label:       'Scout',
    icon:        '🔍',
    idleText:    'Waiting for the brief...',
    activeText:  'Digging through Last.fm...',
  },
  {
    id:          'flow_architect',
    label:       'Flow Architect',
    icon:        '🏗',
    idleText:    'Waiting for candidates...',
    activeText:  'Building the energy arc...',
  },
  {
    id:          'curator',
    label:       'Curator',
    icon:        '✍️',
    idleText:    'Waiting for the playlist...',
    activeText:  'Writing liner notes...',
  },
]
