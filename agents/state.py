"""
Shared state that flows through every node in the graph.
LangGraph passes this dict from node to node; each node returns
a partial update and LangGraph merges it in.
"""

from typing import Annotated
from typing_extensions import TypedDict
import operator


class PlaylistState(TypedDict):
    # The raw text the user typed, e.g. "late night coding playlist"
    user_prompt: str

    # Structured musical brief produced by VibeInterpreter
    # e.g. {"tags": ["chill"], "tempo_range": [70, 100], "target_length": 12, "arc": "..."}
    brief: dict

    # Tracks the Scout agent found (raw candidates, not yet ordered)
    candidates: list[dict]

    # Flow Architect's final ordered tracklist
    sequenced: list[dict]

    # Tracks Flow Architect decided to cut (too similar, wrong energy, etc.)
    rejected: list[dict]

    # The finished playlist handed back to the user
    final_playlist: list[dict]

    # Prose liner notes written by the Curator agent
    liner_notes: str

    # How many times Scout has run — guards against infinite re-scout loops
    scout_iterations: int

    # Running log of what each agent did; used for streaming progress to the UI.
    # We use operator.add so each node can APPEND without overwriting prior entries.
    messages: Annotated[list[str], operator.add]
