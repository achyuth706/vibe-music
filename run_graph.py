"""
End-to-end smoke test for the curator graph.
Run with: python run_graph.py

Phase 3: all four agents are using real data.
  Vibe Interpreter  — Cerebras LLM
  Scout             — Last.fm (tag charts + similar-track discovery)
  Flow Architect    — Deezer enrichment + energy-arc sequencing
  Curator           — Cerebras LLM liner notes
"""

import json
from dotenv import load_dotenv
load_dotenv()  # must happen before graph import so all env vars are available

from agents.graph import app


def check(val, yes="YES", no=" - ") -> str:
    return yes if val else no


def main():
    initial_state = {
        "user_prompt": "late night coding playlist",
        "brief": {},
        "candidates": [],
        "sequenced": [],
        "rejected": [],
        "final_playlist": [],
        "liner_notes": "",
        "scout_iterations": 0,
        "messages": [],
    }

    print("Running curator graph  (all agents live)")
    print(f"Prompt: \"{initial_state['user_prompt']}\"\n")

    final_state = app.invoke(initial_state)

    # ── Execution log ──────────────────────────────────────────────────────
    print("=" * 70)
    print("EXECUTION LOG")
    print("=" * 70)
    for msg in final_state["messages"]:
        print(f"  * {msg}")

    # ── LLM-generated brief ────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("MUSICAL BRIEF  (Vibe Interpreter)")
    print("=" * 70)
    b = final_state["brief"]
    print(f"  Tags      : {', '.join(b.get('tags', []))}")
    print(f"  BPM range : {b.get('tempo_range')}")
    print(f"  Era       : {b.get('era')}")
    print(f"  Obscurity : {b.get('obscurity')}")
    print(f"  Arc       : {b.get('arc')}")

    # ── Stats ──────────────────────────────────────────────────────────────
    print("\n" + "=" * 70)
    print("PIPELINE STATS")
    print("=" * 70)
    print(f"  Scout iterations   : {final_state['scout_iterations']}")
    print(f"  Total candidates   : {len(final_state['candidates'])}")
    print(f"  Rejected           : {len(final_state['rejected'])}")
    print(f"  Final playlist     : {len(final_state['final_playlist'])} tracks")

    # ── Final playlist — the main event ───────────────────────────────────
    print("\n" + "=" * 70)
    print("FINAL PLAYLIST")
    print(f"  {'#':>2}  {'Track':<35} {'Artist':<25} {'Cover':<5} {'Preview':<7} {'Dur':>4}")
    print("  " + "-" * 68)
    for i, t in enumerate(final_state["final_playlist"], 1):
        name    = t.get("name", "?")[:34]
        artist  = t.get("artist", "?")[:24]
        cover   = check(t.get("cover_url"), "img", " - ")
        preview = check(t.get("preview_url"), "30s", " - ")
        dur_s   = t.get("duration", 0) or 0
        dur_str = f"{dur_s//60}:{dur_s%60:02d}" if dur_s else "  --"
        print(f"  {i:>2}. {name:<35} {artist:<25} {cover:<5} {preview:<7} {dur_str:>4}")

    # ── LLM-generated liner notes ──────────────────────────────────────────
    print("\n" + "=" * 70)
    print("LINER NOTES  (Curator)")
    print("=" * 70)
    # Wrap at 68 chars so it's readable in a terminal
    words, line = final_state["liner_notes"].split(), ""
    for word in words:
        if len(line) + len(word) + 1 > 68:
            print(f"  {line}")
            line = word
        else:
            line = f"{line} {word}".lstrip()
    if line:
        print(f"  {line}")

    print()


if __name__ == "__main__":
    main()
