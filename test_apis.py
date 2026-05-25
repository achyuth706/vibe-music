"""
Quick sanity-check script — calls each of the four API functions directly
(bypassing MCP) and prints results. Run with: python test_apis.py

You need a valid LASTFM_API_KEY in your .env file before running.
"""

import asyncio
import json
from dotenv import load_dotenv

load_dotenv()

from mcp_server import lastfm, deezer


def pretty(label: str, data) -> None:
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    print(json.dumps(data, indent=2, ensure_ascii=False))


async def main():
    # 1. search_tracks — free-text search
    results = await lastfm.search_tracks("bohemian rhapsody", limit=3)
    pretty("search_tracks('bohemian rhapsody', limit=3)", results)

    # 2. tracks_by_tag — mood/genre seed
    results = await lastfm.tracks_by_tag("chill", limit=5)
    pretty("tracks_by_tag('chill', limit=5)", results)

    # 3. similar_tracks — discovery
    results = await lastfm.similar_tracks("Radiohead", "Creep", limit=5)
    pretty("similar_tracks('Radiohead', 'Creep', limit=5)", results)

    # 4. enrich_track — Deezer enrichment (no key needed)
    result = await deezer.enrich_track("Daft Punk", "Get Lucky")
    pretty("enrich_track('Daft Punk', 'Get Lucky')", result)


if __name__ == "__main__":
    asyncio.run(main())
