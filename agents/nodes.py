"""
Node functions for the curator graph.
Each function receives the full PlaylistState and returns a dict of
fields to update — LangGraph merges the return value into the state.

Phase 3 status:
  vibe_interpreter  — REAL (Cerebras LLM)        [unchanged]
  scout             — REAL (Last.fm API)
  flow_architect    — REAL (Deezer enrichment + energy-arc sequencing)
  curator           — REAL (Cerebras LLM)         [unchanged]
"""

import json
import asyncio
import concurrent.futures
from agents.state import PlaylistState
from agents.llm import chat
from mcp_server import lastfm, deezer


# ---------------------------------------------------------------------------
# Async bridge
# ---------------------------------------------------------------------------
# LangGraph calls node functions synchronously (when using app.invoke).
# The music API functions are all async, so we need this bridge.
# The thread fallback handles the rare case where an outer event loop is
# already running (e.g. when called from ainvoke or a Jupyter notebook).

def _run(coro):
    try:
        asyncio.get_running_loop()
        # Outer loop is running — spin a thread so we don't nest event loops
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(asyncio.run, coro).result()
    except RuntimeError:
        # No running loop — plain asyncio.run() is fine
        return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Track helpers shared between scout and flow_architect
# ---------------------------------------------------------------------------

def _track_key(t: dict) -> tuple[str, str]:
    """Canonical (name, artist) key for deduplication — lowercase, stripped."""
    return (
        t.get("name", "").lower().strip(),
        t.get("artist", "").lower().strip(),
    )


def _dedup(tracks: list[dict]) -> list[dict]:
    """Remove duplicates within a list, preserving first occurrence."""
    seen, out = set(), []
    for t in tracks:
        k = _track_key(t)
        if k[0] and k[1] and k not in seen:
            seen.add(k)
            out.append(t)
    return out


def _remove_existing(new: list[dict], existing: list[dict]) -> list[dict]:
    """Return only tracks from `new` not already in `existing`."""
    have = {_track_key(t) for t in existing}
    return [t for t in new if _track_key(t) not in have and t.get("name") and t.get("artist")]


def _prevent_consecutive_artist(tracks: list[dict]) -> list[dict]:
    """Swap same-artist consecutive tracks so no artist appears back-to-back."""
    result = list(tracks)
    for i in range(len(result) - 1):
        if result[i].get("artist", "").lower() == result[i + 1].get("artist", "").lower():
            for j in range(i + 2, len(result)):
                if result[j].get("artist", "").lower() != result[i].get("artist", "").lower():
                    result[i + 1], result[j] = result[j], result[i + 1]
                    break
    return result


# ---------------------------------------------------------------------------
# Curation constraints
# ---------------------------------------------------------------------------
MAX_TRACKS_PER_ARTIST = 2  # raise to 3 if you want slightly less strict diversity


# ---------------------------------------------------------------------------
# Fallback brief (used by vibe_interpreter on LLM failure)
# ---------------------------------------------------------------------------
_FALLBACK_BRIEF = {
    "tags": ["chill", "instrumental"],
    "tempo_range": [70, 110],
    "target_length": 12,
    "era": "any",
    "obscurity": "mixed",
    "arc": "easy open, gentle build, calm close",
}


# ---------------------------------------------------------------------------
# Node 1: Vibe Interpreter  (REAL LLM — unchanged)
# ---------------------------------------------------------------------------

VIBE_SYSTEM = """\
You are an expert music curator. Your job is to read a listener's natural-language
mood or vibe request and translate it into a structured musical brief.

Return EXACTLY this JSON shape and nothing else:
{
  "tags": ["3 to 6 lowercase mood or genre tags suitable for Last.fm, e.g. \\"ambient\\", \\"lo-fi\\", \\"instrumental\\""],
  "tempo_range": [min_bpm, max_bpm],
  "target_length": 12,
  "era": "\\"any\\" or a decade like \\"2010s\\"",
  "obscurity": "one of: mainstream, mixed, deep_cuts",
  "arc": "a short phrase describing the energy journey, e.g. \\"gentle open, steady focus, soft wind-down\\""
}

Be specific with tags — they will be used to query Last.fm directly, so choose
tags that real listeners actually use (e.g. "post-rock" not "guitar music").
"""


def vibe_interpreter(state: PlaylistState) -> dict:
    raw = chat(
        system_prompt=VIBE_SYSTEM,
        user_prompt=state["user_prompt"],
        json_mode=True,
    )

    brief = None
    if not raw.startswith("ERROR:"):
        try:
            parsed = json.loads(raw)
            parsed["target_length"] = 12
            brief = parsed
        except json.JSONDecodeError:
            pass

    if brief is None:
        brief = dict(_FALLBACK_BRIEF)
        fallback_note = f" (LLM unavailable, using defaults — raw: {raw[:120]})"
    else:
        fallback_note = ""

    summary = (
        f"tags={brief.get('tags')}, tempo={brief.get('tempo_range')}, "
        f"era={brief.get('era')}, obscurity={brief.get('obscurity')}, "
        f"arc='{brief.get('arc')}'"
    )
    return {
        "brief": brief,
        "messages": [f"Vibe Interpreter: {summary}{fallback_note}"],
    }


# ---------------------------------------------------------------------------
# Node 2: Scout  (REAL — Last.fm API)
# ---------------------------------------------------------------------------

async def _do_scout(brief: dict, existing: list[dict], iteration: int):
    """
    Async core of Scout. Returns (new_tracks, log_string).

    Strategy:
    - Pass 1: use the first 3-4 tags + similar_tracks seeded from the top results.
    - Pass 2: shift to later tags (if available) and seed similar_tracks from the
      middle of the pool so we get genuinely different recommendations.
    """
    tags = brief.get("tags", [])
    obscurity = brief.get("obscurity", "mixed")

    # Choose which tags to actively query this iteration
    if iteration == 1:
        active_tags = tags[:4]
    else:
        # On re-scout, try tags we haven't emphasised yet, falling back to all tags
        active_tags = tags[2:] if len(tags) > 2 else tags[:4]

    # --- Phase 1: tag chart tracks (all in parallel) -------------------------
    async def fetch_tag(tag):
        try:
            results = await lastfm.tracks_by_tag(tag, limit=30)
            for t in results:
                t["source_type"] = "tag_chart"
                t["source_tag"] = tag
            return results
        except Exception:
            return []

    tag_batches = await asyncio.gather(*[fetch_tag(tag) for tag in active_tags])
    tag_tracks = _dedup([t for batch in tag_batches for t in batch])
    tag_log = [f"{active_tags[i]}:{len(b)}" for i, b in enumerate(tag_batches)]

    # --- Phase 2: similar_tracks seeds (parallel) ----------------------------
    if iteration == 1:
        seeds = tag_tracks[:3]
    else:
        mid = max(0, len(tag_tracks) // 3)
        seeds = tag_tracks[mid : mid + 3]

    async def fetch_similar(seed):
        try:
            results = await lastfm.similar_tracks(seed["artist"], seed["name"], limit=15)
            for t in results:
                t["source_type"] = "similar"
                t["source_tag"] = seed.get("source_tag", "")
            return results
        except Exception:
            return []

    valid_seeds = [s for s in seeds if s.get("name") and s.get("artist")]
    sim_batches = await asyncio.gather(*[fetch_similar(s) for s in valid_seeds])
    sim_tracks = _dedup([t for batch in sim_batches for t in batch])
    sim_log = [f"{s['artist'][:15]}/{s['name'][:15]}" for s in valid_seeds]

    # --- Merge and apply obscurity ordering ----------------------------------
    if obscurity == "deep_cuts":
        # Surface the similar/discovery results first
        combined = sim_tracks + tag_tracks
    elif obscurity == "mainstream":
        # Tag charts (popularity-ordered) first
        combined = tag_tracks + sim_tracks
    else:
        # Mixed: interleave so both flavours are represented early
        combined = tag_tracks + sim_tracks

    combined = _dedup(combined)
    new_tracks = _remove_existing(combined, existing)

    log = f"tags=[{', '.join(tag_log)}] | similar_seeds=[{', '.join(sim_log) or 'none'}]"
    return new_tracks, log


def scout(state: PlaylistState) -> dict:
    iteration = state.get("scout_iterations", 0) + 1
    existing  = state.get("candidates", [])
    brief     = state.get("brief", {})

    try:
        new_tracks, log = _run(_do_scout(brief, existing, iteration))
    except Exception as exc:
        new_tracks, log = [], f"ERROR: {exc}"

    all_candidates = existing + new_tracks
    return {
        "candidates": all_candidates,
        "scout_iterations": iteration,
        "messages": [
            f"Scout (run #{iteration}): +{len(new_tracks)} new tracks "
            f"(pool: {len(all_candidates)}) | {log}"
        ],
    }


# ---------------------------------------------------------------------------
# Node 3: Flow Architect  (REAL — Deezer enrichment + energy-arc sequencing)
# ---------------------------------------------------------------------------

def _energy_score(track: dict, tempo_min: int, tempo_max: int) -> float:
    """
    Return a 0-1 energy score.
    Prefer BPM when available; fall back to duration as a proxy.
    """
    bpm = track.get("bpm")
    duration = track.get("duration") or 0

    if bpm:
        bpm_range = max(tempo_max - tempo_min, 20)
        return min(1.0, max(0.0, (bpm - tempo_min) / bpm_range))

    if duration:
        # Shorter tracks tend to be punchier; longer ones tend to be ambient
        if duration < 150:    # under 2:30
            return 0.7
        elif duration < 270:  # 2:30 to 4:30
            return 0.5
        else:                 # over 4:30 — likely atmospheric/ambient
            return 0.3

    return 0.5  # no data at all — treat as mid-energy


async def _do_flow_architect(brief: dict, candidates: list[dict]):
    """
    Async core of Flow Architect.
    Enriches candidates with Deezer, filters outliers, then builds an
    energy-arc sequence matching the brief.
    Returns (sequenced, rejected, log_string).
    """
    target     = brief.get("target_length", 12)
    tempo_min, tempo_max = brief.get("tempo_range", [60, 140])

    # Only enrich the top 20 — enough to fill the target with room to reject
    enrich_pool = candidates[:20]

    async def enrich_one(track):
        try:
            meta = await deezer.enrich_track(track["artist"], track["name"])
            if "error" not in meta:
                return {**track, **meta}
        except Exception:
            pass
        return track

    enriched = list(await asyncio.gather(*[enrich_one(t) for t in enrich_pool]))

    # --- Filter: reject bad/outlier tracks -----------------------------------
    rejected = []
    keepers  = []

    for t in enriched:
        if not t.get("name") or not t.get("artist"):
            rejected.append({**t, "reject_reason": "missing name or artist"})
            continue

        bpm = t.get("bpm")
        if bpm and (bpm < tempo_min - 20 or bpm > tempo_max + 20):
            rejected.append({
                **t,
                "reject_reason": f"BPM {bpm} outside range [{tempo_min},{tempo_max}]",
            })
            continue

        keepers.append(t)

    # --- Score and arrange into energy arc -----------------------------------
    for t in keepers:
        t["_energy"] = _energy_score(t, tempo_min, tempo_max)

    keepers.sort(key=lambda t: t["_energy"])

    n = min(target, len(keepers))

    # Arc shape: ~15% quiet open, ~70% core (ascending energy), ~15% wind-down
    n_open  = max(1, round(n * 0.15))
    n_close = max(1, round(n * 0.15))
    n_core  = n - n_open - n_close

    low  = [t for t in keepers if t["_energy"] <  0.4]
    mid  = [t for t in keepers if 0.4 <= t["_energy"] < 0.7]
    high = [t for t in keepers if t["_energy"] >= 0.7]

    # Open: prefer genuinely low-energy tracks, fall back to lowest available
    open_tracks = (low[:n_open] if len(low) >= n_open else keepers[:n_open])
    open_keys   = {_track_key(t) for t in open_tracks}

    remaining   = [t for t in keepers if _track_key(t) not in open_keys]
    remaining.sort(key=lambda t: t["_energy"])

    # Close: prefer mid-low from the tail so the playlist doesn't just stop cold
    close_tracks = remaining[-n_close:] if len(remaining) >= n_close else remaining[:]
    close_keys   = {_track_key(t) for t in close_tracks}

    # Core: ascending energy in the middle
    core_tracks = [t for t in remaining if _track_key(t) not in close_keys]
    core_tracks.sort(key=lambda t: t["_energy"])
    core_tracks = core_tracks[:n_core]

    sequenced = open_tracks + core_tracks + close_tracks
    sequenced = _prevent_consecutive_artist(sequenced)

    # Any keepers not placed become overflow rejects
    seq_keys  = {_track_key(t) for t in sequenced}
    overflow  = [t for t in keepers if _track_key(t) not in seq_keys]
    for t in overflow:
        rejected.append({**t, "reject_reason": "overflow: pool exceeded target"})

    # Clean up the internal scoring field before storing in state
    for t in sequenced + rejected:
        t.pop("_energy", None)

    # Build a human-readable rejection summary
    reasons: dict[str, int] = {}
    for t in rejected:
        r = t.get("reject_reason", "unknown")
        reasons[r] = reasons.get(r, 0) + 1

    has_preview = sum(1 for t in sequenced if t.get("preview_url"))
    log = (
        f"sequenced {len(sequenced)}/{target} | "
        f"rejected {len(rejected)} {reasons} | "
        f"{has_preview}/{len(sequenced)} have Deezer preview"
    )
    return sequenced, rejected, log


def flow_architect(state: PlaylistState) -> dict:
    candidates = state.get("candidates", [])
    brief      = state.get("brief", {})

    try:
        sequenced, rejected, log = _run(_do_flow_architect(brief, candidates))
    except Exception as exc:
        # Hard fallback: take first target tracks unordered so graph doesn't stall
        target    = brief.get("target_length", 12)
        sequenced = candidates[:target]
        rejected  = []
        log       = f"ERROR (fell back to unordered slice): {exc}"

    return {
        "sequenced": sequenced,
        "rejected":  rejected,
        "messages":  [f"Flow Architect: {log}"],
    }


# ---------------------------------------------------------------------------
# Node 4: Curator  (REAL LLM — unchanged)
# ---------------------------------------------------------------------------

CURATOR_SYSTEM = """\
You are a music journalist writing liner notes for a curated playlist.
Given a musical brief and an ordered track list, write a vivid 2-3 sentence
blurb describing the playlist's emotional journey — like the back of a vinyl sleeve.
Be warm and specific. Reference the arc and mood. Never be generic.
Do not list the tracks by name; instead describe the feeling and flow.
"""


def curator(state: PlaylistState) -> dict:
    sequenced   = state.get("sequenced", [])
    candidates  = state.get("candidates", [])
    fa_rejected = state.get("rejected", [])   # flow_architect's rejects
    brief       = state.get("brief", {})
    target      = brief.get("target_length", 12)

    # DEBUG: show incoming sequenced artist distribution
    incoming_counts: dict[str, int] = {}
    for t in sequenced:
        k = t.get("artist", "").lower().strip()
        incoming_counts[k] = incoming_counts.get(k, 0) + 1
    print(f"[curator] incoming sequenced={len(sequenced)} tracks, artist dist: {dict(sorted(incoming_counts.items(), key=lambda x: -x[1]))}")

    # --- 1. Walk sequenced in arc order, enforce the per-artist cap ----------
    artist_counts: dict[str, int] = {}
    final_playlist: list[dict]    = []
    cap_rejected:   list[dict]    = []

    for track in sequenced:
        artist_key = track.get("artist", "").lower().strip()
        if artist_counts.get(artist_key, 0) < MAX_TRACKS_PER_ARTIST:
            final_playlist.append(track)
            artist_counts[artist_key] = artist_counts.get(artist_key, 0) + 1
        else:
            cap_rejected.append({
                **track,
                "reject_reason": f"artist cap: {track.get('artist')} already at max",
            })

    # --- 2. Backfill if the cap left us short --------------------------------
    if len(final_playlist) < target:
        placed_keys = {_track_key(t) for t in final_playlist}

        # Overflow rejects are enriched (have cover/preview) — prefer them first.
        # Hard-quality rejects (bad BPM, missing fields) stay out of the backfill.
        overflow_pool = [
            t for t in fa_rejected
            if t.get("reject_reason", "").startswith("overflow")
            and _track_key(t) not in placed_keys
        ]
        hard_reject_keys = {
            _track_key(t) for t in fa_rejected
            if not t.get("reject_reason", "").startswith("overflow")
        }
        # Raw candidates that were never enriched are the secondary source.
        enriched_keys = {_track_key(t) for t in sequenced} | {_track_key(t) for t in fa_rejected}
        raw_pool = [
            t for t in candidates
            if _track_key(t) not in placed_keys
            and _track_key(t) not in enriched_keys
            and _track_key(t) not in hard_reject_keys
            and t.get("name") and t.get("artist")
        ]

        for track in overflow_pool + raw_pool:
            if len(final_playlist) >= target:
                break
            artist_key = track.get("artist", "").lower().strip()
            if artist_counts.get(artist_key, 0) < MAX_TRACKS_PER_ARTIST:
                final_playlist.append(track)
                artist_counts[artist_key] = artist_counts.get(artist_key, 0) + 1
                placed_keys.add(_track_key(track))

    # DEBUG: show final artist counts before reorder, flag any violations
    final_counts: dict[str, int] = {}
    for t in final_playlist:
        k = t.get("artist", "").lower().strip()
        final_counts[k] = final_counts.get(k, 0) + 1
    violations = {a: c for a, c in final_counts.items() if c > MAX_TRACKS_PER_ARTIST}
    print(f"[curator] final_playlist={len(final_playlist)} tracks, artist counts: {dict(sorted(final_counts.items(), key=lambda x: -x[1]))}")
    if violations:
        print(f"[curator] CAP VIOLATION DETECTED: {violations}")
    else:
        print(f"[curator] cap OK - no artist exceeds {MAX_TRACKS_PER_ARTIST}")

    # --- 3. Re-apply no-consecutive-same-artist rule on the final order ------
    final_playlist = _prevent_consecutive_artist(final_playlist)

    # --- 4. LLM liner notes --------------------------------------------------
    track_list = "\n".join(
        f"{i+1}. {t['name']} - {t['artist']}"
        for i, t in enumerate(final_playlist)
    )
    brief = state.get("brief", {})
    user_prompt_for_llm = (
        f"Musical brief:\n{json.dumps(brief, indent=2)}\n\n"
        f"Ordered track list:\n{track_list}\n\n"
        f"Original listener request: \"{state.get('user_prompt', '')}\""
    )
    raw = chat(system_prompt=CURATOR_SYSTEM, user_prompt=user_prompt_for_llm, json_mode=False)

    if raw.startswith("ERROR:"):
        arc = brief.get("arc", "unknown arc")
        liner_notes = (
            f"A {len(final_playlist)}-track journey shaped around a '{arc}' energy curve. "
            f"Drawn from {', '.join(brief.get('tags', []))} territory, "
            f"it moves from quiet invitation to gentle resolution."
        )
        fallback_note = " (liner notes fell back to template)"
    else:
        liner_notes   = raw.strip()
        fallback_note = ""

    # --- 5. Build the status message -----------------------------------------
    unique_artists = len({t.get("artist", "").lower().strip() for t in final_playlist})
    shortfall      = target - len(final_playlist)
    shortfall_note = (
        f" (short by {shortfall} — candidate pool too narrow to fill target without breaking cap)"
        if shortfall > 0 else ""
    )

    return {
        "final_playlist": final_playlist,
        "liner_notes":    liner_notes,
        # Overwrite rejected with the complete picture: FA rejects + cap rejects
        "rejected":       fa_rejected + cap_rejected,
        "messages":       [
            f"Curator: finalised {len(final_playlist)} tracks across {unique_artists} artists "
            f"(max {MAX_TRACKS_PER_ARTIST} per artist){shortfall_note}.{fallback_note}"
        ],
    }
