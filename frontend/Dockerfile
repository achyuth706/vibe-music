FROM node:20-slim

WORKDIR /app

# Install deps (separate layer so npm ci is cached when only src changes)
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173

# Run the Vite dev server rather than a production build + static server.
# Rationale: simpler Dockerfile for a demo/portfolio app — no nginx config
# needed, and hot-reload is a nice bonus. The --host flag binds to 0.0.0.0
# so the container's port is reachable from the host.
#
# API_BASE in src/constants.js is 'http://localhost:8000'. This is correct
# even in Docker because the JS runs in the *browser* (not in this container).
# The browser talks directly to localhost:8000 on the host machine, where
# docker-compose has published the backend container's port. No URL change needed.
CMD ["npm", "run", "dev", "--", "--host"]
