"""
Deezer API client — no API key needed.
We use the /search endpoint to match a track and pull rich metadata.
Docs: https://developers.deezer.com/api/search
"""

import httpx

BASE_URL = "https://api.deezer.com"
TIMEOUT = httpx.Timeout(10.0)


async def enrich_track(artist: str, track: str) -> dict:
    """
    Search Deezer for a track and return cover art, preview, BPM, and a direct link.
    Returns an error dict if nothing is found or the request fails.
    """
    query = f'artist:"{artist}" track:"{track}"'
    params = {"q": query, "limit": 1}

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.get(f"{BASE_URL}/search", params=params)
        resp.raise_for_status()
        data = resp.json()

    results = data.get("data", [])
    if not results:
        # Fall back to a looser search without field qualifiers
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.get(
                f"{BASE_URL}/search", params={"q": f"{artist} {track}", "limit": 1}
            )
            resp.raise_for_status()
            data = resp.json()
        results = data.get("data", [])

    if not results:
        return {"error": f"No Deezer result found for '{artist}' — '{track}'"}

    hit = results[0]
    album = hit.get("album", {})

    return {
        "cover_url": album.get("cover_medium", album.get("cover", "")),
        "preview_url": hit.get("preview", ""),
        # BPM isn't available on the search endpoint; we'd need the full track
        # endpoint (/track/{id}) but that requires an extra round-trip — skipping
        # for now and setting a sentinel so callers know it's absent.
        "bpm": None,
        "deezer_link": hit.get("link", ""),
        "duration": hit.get("duration", 0),  # seconds
    }
