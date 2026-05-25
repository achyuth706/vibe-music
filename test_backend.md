# Testing the SSE backend

## Start the server

```bash
python run_backend.py
# or
uvicorn backend.app:app --reload --port 8000
```

You should see uvicorn output like:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
```

## Quick health check

```bash
curl http://localhost:8000/health
# → {"status":"ok"}
```

## Stream a playlist (the real test)

The `-N` flag disables curl's output buffering so you see events as they arrive:

```bash
curl -N "http://localhost:8000/generate?prompt=late%20night%20coding"
```

## What to expect

You'll see `data:` lines arriving **one at a time with visible delays** between
them — each line appears only after that agent finishes its work:

```
data: {"agent": "vibe_interpreter", "status": "Vibe Interpreter: tags=['lo-fi', ...], arc='calm focus...'", "state": {"brief": {...}, "messages": [...]}}

data: {"agent": "scout", "status": "Scout (run #1): +150 new tracks ...", "state": {"candidates_count": 150, "scout_iterations": 1, "messages": [...]}}

data: {"agent": "flow_architect", "status": "Flow Architect: sequenced 12/12 ...", "state": {"sequenced": [...], "rejected": [...], "messages": [...]}}

data: {"agent": "curator", "status": "Curator: wrote liner notes for 12-track playlist.", "state": {"final_playlist": [...], "liner_notes": "...", "messages": [...]}}

data: {"agent": "done", "status": "complete", "state": {"final_playlist": [...12 tracks with cover_url, preview_url, duration...], "liner_notes": "...", "brief": {...}, "rejected": [...], "messages": [...]}}
```

### Timing to expect

| Agent | Typical wait |
|---|---|
| `vibe_interpreter` | 2–5 s (Cerebras LLM call) |
| `scout` | 5–15 s (4 Last.fm tag queries + 3 similar-track queries, parallel) |
| `flow_architect` | 5–15 s (up to 20 Deezer enrichment calls, parallel) |
| `curator` | 2–5 s (Cerebras LLM call) |
| `done` | immediate after curator |

Total: roughly 15–40 seconds end-to-end.

### Re-scout loop

If Flow Architect rejects enough tracks that the sequenced list is shorter
than `target_length` (12), you'll see a second `scout` event before
`flow_architect` fires again. The `scout_iterations` field in Scout's state
will be `2` on the second pass.

### Pretty-print the done event

To extract just the final playlist from the stream:

```bash
curl -sN "http://localhost:8000/generate?prompt=chill+sunday+morning" \
  | grep '"agent": "done"' \
  | python -c "import sys,json; d=json.loads(sys.stdin.read().split('data: ',1)[1]); [print(f\"{i+1}. {t['name']} — {t['artist']}\") for i,t in enumerate(d['state']['final_playlist'])]"
```

### Error event

If something goes wrong mid-stream (API key missing, network failure after
retries exhausted, etc.) you'll get:

```
data: {"agent": "error", "status": "<error message>"}
```

The stream closes after this — no hanging connection.
