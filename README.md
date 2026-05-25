# Curator

**Describe a vibe. A crew of AI agents builds the playlist.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-SSE_streaming-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF6B35?style=flat-square)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?style=flat-square&logo=vite&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Cerebras](https://img.shields.io/badge/Cerebras-Qwen_3_235B-00C9A7?style=flat-square)

---

## What It Does

Type a mood — *"late night coding"*, *"sunday morning slow burn"*, *"pre-show backstage nerves"* — and Curator assembles a sequenced playlist tailored to it. Four specialized AI agents divide the work: one interprets your intent, one digs through Last.fm for candidates, one arranges them into a coherent energy arc, and one arbitrates the final cut and writes liner notes. The result arrives in real time in the browser, complete with cover art and 30-second playable previews.

---

## Multi-Agent Architecture

This is the engineering heart of the project. Rather than a single LLM call that returns a playlist, Curator decomposes the problem into four agents with distinct responsibilities, coordinated by a [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph`. Each agent reads from and writes to a shared typed state; LangGraph manages execution order and the conditional feedback loop.

### The Four Agents

**1 — Vibe Interpreter**
Receives the raw user prompt and calls a Qwen 3 235B model (via Cerebras) to produce a structured *musical brief*: mood/genre tags suitable for querying Last.fm, a BPM range, a target era, an obscurity preference, and a one-sentence *arc* describing the energy journey (e.g. `"quiet open → steady build → soft wind-down"`). Everything downstream is derived from this brief.

**2 — Scout**
Queries Last.fm in parallel across all tags from the brief (tag charts + similar-track discovery seeded from top results) to assemble a candidate pool. On a second pass the seeds shift toward the middle of the pool, surfacing genuinely different recommendations rather than variations of the same cluster. Returns raw track metadata (name, artist, Last.fm tags).

**3 — Flow Architect**
Enriches each candidate with Deezer metadata — cover art URL, 30-second preview URL, duration, BPM when available. Tracks that are BPM outliers or missing required fields are rejected with a reason. Remaining tracks are scored by energy and arranged into the brief's arc shape (quiet open → ascending core → soft close), then the no-consecutive-same-artist rule is applied.

**4 — Curator**
Applies a per-artist diversity cap (max 2 tracks per artist, normalized and case-insensitive) to the sequenced list, rejecting surplus tracks. If the cap leaves the playlist short of its target, it backfills from overflow rejects (enriched tracks the Flow Architect bumped due to pool size) before drawing from raw candidates. Finally it calls the LLM again to write vinyl-sleeve liner notes for the finished playlist.

### The Feedback Loop

The conditional edge after the Flow Architect is what makes this genuine multi-agent orchestration rather than a linear pipeline:

```
if len(sequenced) < target AND scout_iterations < 2:
    → route back to Scout
else:
    → route forward to Curator
```

When the Flow Architect rejects too many candidates — because they break the energy arc, fail BPM constraints, or lack metadata — the playlist falls short of the target length. Instead of returning an incomplete result, control loops back to Scout with a shifted seed strategy to find a fresh batch of candidates. This can happen up to twice before the graph commits to whatever it has. The mechanism is a LangGraph [conditional edge](https://langchain-ai.github.io/langgraph/concepts/low_level/#conditional-edges) that inspects state after each Flow Architect run.

### Architecture Diagram

```mermaid
flowchart TD
    A([User Prompt]) --> B

    subgraph graph["LangGraph StateGraph"]
        direction TB
        B["Vibe Interpreter\nNL → musical brief\ntags · BPM · arc"]
        C["Scout\nLast.fm discovery\ntag charts + similar tracks"]
        D["Flow Architect\nDeezer enrichment\nenergy-arc sequencing"]
        E{Playlist\nlong enough?}
        F["Curator\nper-artist cap · backfill\nliner notes"]

        B --> C
        C --> D
        D --> E
        E -- "No — re-scout\nup to 2×" --> C
        E -- Yes --> F
    end

    subgraph mcp["MCP Tool Layer"]
        G[(Last.fm API)]
        H[(Deezer API\nno key required)]
    end

    C -. "tracks_by_tag\nsimilar_tracks" .-> G
    D -. "cover_art · preview_url\nduration" .-> H

    F --> Z([Playlist + Liner Notes])
    Z --> UI([React Frontend\nSSE stream])
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Orchestration** | [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph` with conditional edges and typed shared state |
| **LLM** | Qwen 3 235B via [Cerebras Cloud SDK](https://cloud.cerebras.ai) — used for brief interpretation and liner notes |
| **Music data** | [Last.fm API](https://www.last.fm/api) (tag charts, similar tracks) · [Deezer API](https://developers.deezer.com) (cover art, previews, BPM) |
| **Tool layer** | [FastMCP](https://github.com/jlowin/fastmcp) — music API functions exposed as MCP tools and imported directly by agents |
| **Backend** | [FastAPI](https://fastapi.tiangolo.com) with [Server-Sent Events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) for real-time agent progress streaming |
| **Frontend** | React 19 · Vite · Tailwind CSS 3 · Framer Motion — animated agent panel, staggered playlist reveal, audio previews |
| **Containerisation** | Docker Compose — one command starts both services |

---

## How It Works

**MCP tool layer.** The Last.fm and Deezer API functions live in `mcp_server/` and are exposed as [Model Context Protocol](https://modelcontextprotocol.io) tools via FastMCP. The agents import them directly as Python modules — no separate MCP server process is needed at runtime. The same package can also be served as a standalone MCP server for use with Claude Desktop or any MCP-capable host.

**Real-time streaming.** The FastAPI backend drives the LangGraph graph with `astream(stream_mode="updates")`, which yields one state delta per node completion. Each delta is serialised and sent as an SSE event. The React frontend receives these events and animates each agent card from *waiting* → *active* → *done* as work progresses, so the user watches the pipeline run live rather than staring at a spinner.

**Graceful degradation.** The Cerebras wrapper retries on HTTP 429 and transient errors with exponential backoff (2 s → 4 s → 8 s, up to 4 attempts) plus a courtesy gap between calls. If the LLM still fails, the Vibe Interpreter falls back to a sensible default brief and the Curator falls back to a template for liner notes — the graph never crashes and always returns a playlist.

---

## Deploying to Production (Render)

Deploy the backend as a **Web Service** (Python) and the frontend as a **Static Site** (or a second Web Service running the Vite dev server). Two environment variables wire them together:

| Variable | Set on | Value |
|---|---|---|
| `VITE_API_BASE` | Frontend build environment | Your backend's public URL, e.g. `https://curator-api.onrender.com` |
| `FRONTEND_URL` | Backend service | Your frontend's public URL, e.g. `https://curator.onrender.com` |

**Why both?**
- `VITE_API_BASE` is baked into the frontend JS bundle at build time by Vite (`import.meta.env.VITE_API_BASE`). Without it the frontend calls `localhost:8000`, which doesn't exist in production.
- `FRONTEND_URL` is read by the FastAPI backend at startup to add your deployed frontend origin to the CORS allowlist. Without it the browser blocks the SSE stream as a cross-origin request. Accepts a comma-separated list for multiple origins (e.g. a preview deploy and a production domain).

Also add `LASTFM_API_KEY` and `CEREBRAS_API_KEY` to the backend service's environment variables — never commit `.env` to the repo.

---

## Running with Docker

The fastest path. Docker and Docker Compose are the only prerequisites.

```bash
# 1. Get your API keys (both free):
#    Last.fm  → https://www.last.fm/api/account/create
#    Cerebras → https://cloud.cerebras.ai
#    Deezer   → no key needed

# 2. Copy the env template and fill in your keys
cp .env.example .env

# 3. Build and start both services
docker compose up --build
```

Open **http://localhost:5173** in your browser.

> **Note on the browser ↔ backend URL:** the frontend JavaScript runs in your browser, not inside Docker. It calls `http://localhost:8000` directly — the same host machine where Docker has published the backend container's port — so the hardcoded URL works without any Docker networking changes.

To stop: `Ctrl-C`, then `docker compose down`.

---

## Running Manually

```bash
# ── Backend ──────────────────────────────────────────────────────────────────
cp .env.example .env          # fill in LASTFM_API_KEY and CEREBRAS_API_KEY
pip install -r requirements.txt
python run_backend.py          # FastAPI on http://localhost:8000

# ── Frontend (separate terminal) ─────────────────────────────────────────────
cd frontend
npm install
npm run dev                    # Vite dev server on http://localhost:5173
```

Verify the backend is healthy at `http://localhost:8000/health` before opening the frontend.

### Required environment variables

| Variable | Where to get it |
|---|---|
| `LASTFM_API_KEY` | [last.fm/api/account/create](https://www.last.fm/api/account/create) — free, instant |
| `CEREBRAS_API_KEY` | [cloud.cerebras.ai](https://cloud.cerebras.ai) — free tier available |

---

## A Note on Playback

Track previews are 30-second clips served by Deezer's public API at no cost — full tracks are not available without Deezer authentication. The playlist includes direct Deezer links if you want to listen to a track in full.

---

## Possible Future Work

- **Richer sequencing** — use audio features (energy, valence, danceability) from the Spotify API as sequencing signals instead of BPM proxies and duration heuristics.
- **Persistent playlists** — user accounts and a database so generated playlists can be saved, named, and revisited.
- **Spotify / Apple Music export** — one-click export of the final playlist to a streaming service the user already uses.
- **Conversational refinement** — let the user reply to a generated playlist ("more mellow in the second half", "swap out the Aphex Twin tracks") and have the agents iterate on it.
- **Agent observability** — surface per-agent timing, token counts, and rejection reasons in the UI for a developer mode.
