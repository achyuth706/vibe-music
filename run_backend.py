"""
Launch the curator FastAPI backend.

Usage:
    python run_backend.py
    # or equivalently:
    uvicorn backend.app:app --reload --port 8000
"""

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "backend.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,   # auto-restart on code changes during development
    )
