"""
FastAPI backend for the curator playlist generator.

Single endpoint: GET /generate?prompt=...
Returns a Server-Sent Events stream.  One event fires after each LangGraph
node completes, so the frontend sees live progress:
  vibe_interpreter → scout → flow_architect → (optional re-scout) → curator → done
"""

import json
import os
from dotenv import load_dotenv
load_dotenv()  # must load env vars before the graph import triggers Cerebras init

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

# Import the compiled graph under an alias to avoid colliding with FastAPI's `app`
from agents.graph import app as graph
from agents.nodes import MAX_TRACKS_PER_ARTIST


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="VibeMusic")

_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]

# Allow one or more production frontend URLs via FRONTEND_URL.
# Accepts a comma-separated list so multiple origins (e.g. preview deploys)
# can be added without changing code.
_frontend_url = os.getenv("FRONTEND_URL", "")
for _origin in _frontend_url.split(","):
    _origin = _origin.strip()
    if _origin:
        _ORIGINS.append(_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _enforce_artist_cap(playlist: list[dict]) -> list[dict]:
    """
    Belt-and-suspenders cap applied in the SSE layer before the done event.
    The curator node applies the same cap internally; this is a safety net in
    case the backend process imported an older version of nodes.py before the
    cap was added (uvicorn --reload sometimes misses indirect imports).
    """
    counts: dict[str, int] = {}
    result = []
    for t in playlist:
        k = t.get("artist", "").lower().strip()
        if counts.get(k, 0) < MAX_TRACKS_PER_ARTIST:
            result.append(t)
            counts[k] = counts.get(k, 0) + 1
    return result


def _slim_update(update: dict) -> dict:
    """
    Replace any heavy lists in a node's update delta before sending it over SSE.
    Specifically, the Scout node returns up to 150 raw candidate tracks —
    the frontend doesn't need those mid-stream, just the count.
    """
    slim = {}
    for key, val in update.items():
        if key == "candidates" and isinstance(val, list):
            slim["candidates_count"] = len(val)
        else:
            slim[key] = val
    return slim


def _merge(running: dict, update: dict) -> None:
    """
    Merge a node's return dict into the running accumulated state IN PLACE.

    Most fields are simple overwrites, but `messages` uses operator.add
    semantics in the TypedDict — each node only returns the NEW messages it
    added, and they should be appended, not replaced.
    """
    for key, val in update.items():
        if key == "messages" and isinstance(val, list):
            running["messages"] = running.get("messages", []) + val
        else:
            running[key] = val


# ---------------------------------------------------------------------------
# SSE event generator
# ---------------------------------------------------------------------------

async def _playlist_events(prompt: str):
    """
    Async generator that drives the LangGraph pipeline and yields one SSE
    event per node completion.

    LangGraph's astream() with stream_mode="updates" yields chunks shaped as:
        { node_name: { field: value, ... } }
    Each chunk arrives only AFTER that node finishes — so events genuinely
    stagger in real time (no buffering).

    Sync nodes (all four of ours) are automatically wrapped by LangGraph in
    run_in_executor, which keeps the event loop free between nodes.
    """
    initial_state = {
        "user_prompt": prompt,
        "brief": {},
        "candidates": [],
        "sequenced": [],
        "rejected": [],
        "final_playlist": [],
        "liner_notes": "",
        "scout_iterations": 0,
        "messages": [],
    }

    # We accumulate state ourselves so the final `done` event can include
    # the fully merged result without running the graph a second time.
    running_state = dict(initial_state)

    try:
        async for chunk in graph.astream(initial_state, stream_mode="updates"):
            # Each chunk normally has exactly one node key (unless nodes run
            # in parallel, which ours don't — but iterate defensively anyway).
            for node_name, update in chunk.items():
                _merge(running_state, update)

                # The last string in the node's messages list is its human summary.
                node_messages = update.get("messages", [])
                status = node_messages[-1] if node_messages else f"{node_name} completed"

                payload = {
                    "agent":  node_name,
                    "status": status,
                    "state":  _slim_update(update),
                }
                yield {"data": json.dumps(payload)}

        # Apply the artist cap here in the SSE layer so the frontend is
        # guaranteed to receive a capped playlist even if the backend process
        # was started before the cap was added to the curator node.
        final_playlist = _enforce_artist_cap(running_state.get("final_playlist", []))

        # Debug: confirm what's going out in the done event.
        fp_counts: dict[str, int] = {}
        for t in final_playlist:
            k = t.get("artist", "").lower().strip()
            fp_counts[k] = fp_counts.get(k, 0) + 1
        violations = {a: c for a, c in fp_counts.items() if c > MAX_TRACKS_PER_ARTIST}
        print(f"[backend] final playlist artist counts: {dict(sorted(fp_counts.items(), key=lambda x: -x[1]))}")
        if violations:
            print(f"[backend] CAP VIOLATION (caught by SSE layer): {violations}")
        else:
            print(f"[backend] cap OK - {len(final_playlist)} tracks, no artist exceeds {MAX_TRACKS_PER_ARTIST}")

        # All nodes finished — send the complete final state.
        done_payload = {
            "agent":  "done",
            "status": "complete",
            "state": {
                "final_playlist": final_playlist,
                "liner_notes":    running_state.get("liner_notes", ""),
                "brief":          running_state.get("brief", {}),
                "rejected":       running_state.get("rejected", []),
                "messages":       running_state.get("messages", []),
            },
        }
        yield {"data": json.dumps(done_payload)}

    except Exception as exc:
        # Something went wrong mid-stream; send an error event so the client
        # knows to stop waiting rather than hanging forever.
        yield {"data": json.dumps({"agent": "error", "status": str(exc)})}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/generate")
async def generate(prompt: str = ""):
    """
    Stream playlist generation progress as Server-Sent Events.

    Query param:
        prompt  — natural language description of the desired vibe,
                  e.g. "late night coding playlist"

    SSE event shape (all events):
        data: {"agent": "<node|done|error>", "status": "...", "state": {...}}

    Events arrive in order:
        vibe_interpreter  — brief JSON with tags, tempo, arc
        scout             — candidate count (not the full list)
        flow_architect    — sequenced/rejected track counts + Deezer metadata
        [scout again]     — only if Flow Architect didn't find enough tracks
        curator           — final_playlist + liner_notes
        done              — full final state (playlist, liner notes, brief, messages)
    """
    return EventSourceResponse(_playlist_events(prompt))
