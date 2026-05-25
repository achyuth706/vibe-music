"""
Last.fm API client — wraps the three endpoints we need.
Docs: https://www.last.fm/api
"""

import os
import httpx
from typing import Any

BASE_URL = "https://ws.audioscrobbler.com/2.0/"
TIMEOUT = httpx.Timeout(10.0)


def _get_api_key() -> str:
    key = os.getenv("LASTFM_API_KEY", "")
    if not key:
        raise ValueError("LASTFM_API_KEY is not set in environment")
    return key


def _base_params() -> dict:
    return {"api_key": _get_api_key(), "format": "json"}


async def search_tracks(query: str, limit: int = 20) -> list[dict]:
    """Search Last.fm for tracks matching a free-text query."""
    params = {
        **_base_params(),
        "method": "track.search",
        "track": query,
        "limit": limit,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(BASE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    # Last.fm nests results weirdly: results -> trackmatches -> track
    tracks_raw = (
        data.get("results", {})
        .get("trackmatches", {})
        .get("track", [])
    )

    # When there's only one result Last.fm returns a dict, not a list
    if isinstance(tracks_raw, dict):
        tracks_raw = [tracks_raw]

    return [
        {
            "name": t.get("name", ""),
            "artist": t.get("artist", ""),
            "listeners": t.get("listeners", "0"),
            "mbid": t.get("mbid", ""),
        }
        for t in tracks_raw
    ]


async def tracks_by_tag(tag: str, limit: int = 30) -> list[dict]:
    """Get the top tracks for a mood/genre tag like 'chill' or 'jazz'."""
    params = {
        **_base_params(),
        "method": "tag.gettoptracks",
        "tag": tag,
        "limit": limit,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(BASE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    tracks_raw = data.get("tracks", {}).get("track", [])
    if isinstance(tracks_raw, dict):
        tracks_raw = [tracks_raw]

    results = []
    for t in tracks_raw:
        artist_name = t.get("artist", {})
        # artist can be a dict {"name": "..."} or a plain string
        if isinstance(artist_name, dict):
            artist_name = artist_name.get("name", "")
        results.append(
            {
                "name": t.get("name", ""),
                "artist": artist_name,
                "listeners": t.get("listeners", "0"),
                "mbid": t.get("mbid", ""),
            }
        )
    return results


async def similar_tracks(artist: str, track: str, limit: int = 20) -> list[dict]:
    """Get tracks similar to a given artist+track — great for discovering deep cuts."""
    params = {
        **_base_params(),
        "method": "track.getsimilar",
        "artist": artist,
        "track": track,
        "limit": limit,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(BASE_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    tracks_raw = data.get("similartracks", {}).get("track", [])
    if isinstance(tracks_raw, dict):
        tracks_raw = [tracks_raw]

    results = []
    for t in tracks_raw:
        artist_info = t.get("artist", {})
        if isinstance(artist_info, dict):
            artist_name = artist_info.get("name", "")
        else:
            artist_name = str(artist_info)
        results.append(
            {
                "name": t.get("name", ""),
                "artist": artist_name,
                "listeners": t.get("listeners", "0"),
                "mbid": t.get("mbid", ""),
            }
        )
    return results
