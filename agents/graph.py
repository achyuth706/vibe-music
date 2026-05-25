"""
Builds and compiles the curator StateGraph.

Graph shape:
                  ┌──────────────────────────────────┐
                  │  (loop back if playlist too short) │
                  ▼                                    │
  vibe_interpreter → scout → flow_architect ──────────┘
                                    │
                             (enough tracks?)
                                    │
                                    ▼
                                 curator → END

The conditional edge after flow_architect is the key mechanism:
if the sequenced list is still shorter than the target AND we haven't
scouted too many times, we loop back to Scout to find more tracks.
"""

from langgraph.graph import StateGraph, END
from agents.state import PlaylistState
from agents.nodes import vibe_interpreter, scout, flow_architect, curator


# ---------------------------------------------------------------------------
# Conditional edge: should we re-scout or move on?
# ---------------------------------------------------------------------------

def should_rescout(state: PlaylistState) -> str:
    """
    Returns the name of the next node to visit.
    - "scout"   → playlist is still too short, go find more tracks
    - "curator" → we have enough (or we've scouted twice already), finish up
    """
    target        = state["brief"].get("target_length", 12)
    have          = len(state.get("sequenced", []))
    iterations    = state.get("scout_iterations", 0)
    max_rescouts  = 2   # hard cap so we never loop forever

    if have < target and iterations < max_rescouts:
        return "scout"
    return "curator"


# ---------------------------------------------------------------------------
# Build the graph
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    graph = StateGraph(PlaylistState)

    # Register every node with its function
    graph.add_node("vibe_interpreter", vibe_interpreter)
    graph.add_node("scout",            scout)
    graph.add_node("flow_architect",   flow_architect)
    graph.add_node("curator",          curator)

    # Linear edges for the happy path
    graph.set_entry_point("vibe_interpreter")
    graph.add_edge("vibe_interpreter", "scout")
    graph.add_edge("scout",            "flow_architect")

    # Conditional edge: flow_architect decides whether to loop or finish
    graph.add_conditional_edges(
        "flow_architect",
        should_rescout,
        {
            "scout":   "scout",    # loop back
            "curator": "curator",  # move forward
        },
    )

    graph.add_edge("curator", END)

    return graph.compile()


# Compile once at import time so run_graph.py can just do `from agents.graph import app`
app = build_graph()
