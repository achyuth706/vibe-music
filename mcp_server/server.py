"""
MCP server for the curator playlist generator.
Exposes Last.fm and Deezer as four tools that agents can call.
"""

from dotenv import load_dotenv
load_dotenv()  # load .env before anything imports os.getenv

from mcp.server.fastmcp import FastMCP
from mcp_server import lastfm, deezer

mcp = FastMCP("VibeMusic")


@mcp.tool()
async def search_tracks(query: str, limit: int = 20) -> list[dict]:
    """Search Last.fm for tracks matching a free-text query."""
    try:
        return await lastfm.search_tracks(query, limit)
    except Exception as e:
        return [{"error": str(e)}]


@mcp.tool()
async def tracks_by_tag(tag: str, limit: int = 30) -> list[dict]:
    """
    Get top tracks for a mood/genre tag (e.g. 'chill', 'jazz', 'instrumental').
    Useful for seeding a playlist by vibe rather than an explicit query.
    """
    try:
        return await lastfm.tracks_by_tag(tag, limit)
    except Exception as e:
        return [{"error": str(e)}]


@mcp.tool()
async def similar_tracks(artist: str, track: str, limit: int = 20) -> list[dict]:
    """
    Find tracks similar to a given artist+track combo.
    Great for discovering lesser-known related tracks to fill out a playlist.
    """
    try:
        return await lastfm.similar_tracks(artist, track, limit)
    except Exception as e:
        return [{"error": str(e)}]


@mcp.tool()
async def enrich_track(artist: str, track: str) -> dict:
    """
    Look up a track on Deezer to get cover art, a 30-second preview URL,
    a direct Deezer link, and duration in seconds. No API key required.
    """
    try:
        return await deezer.enrich_track(artist, track)
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    # Run as an MCP server over stdio — this is the entry point Claude Desktop
    # (or any MCP host) will call when it spawns this server.
    mcp.run(transport="stdio")
