FROM python:3.12-slim

WORKDIR /app

# Install Python deps first so this layer is cached when only code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code.
# Build context is the project root (set in docker-compose.yml) because the
# backend imports from agents/ and mcp_server/ which live at the root level.
# The .env file is intentionally excluded via .dockerignore — secrets are
# injected at runtime through docker-compose env_file.
COPY agents/    agents/
COPY mcp_server/ mcp_server/
COPY backend/   backend/

EXPOSE 8000

# load_dotenv() in backend/app.py is a no-op in Docker because .env is not
# present; the vars are already in the environment, injected by compose.
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
