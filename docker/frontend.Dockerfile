# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# BugLens frontend image (Vite + React + TypeScript).
#
# Build context is ./frontend (see docker-compose.yml), so paths here are
# relative to that directory. Production image builds first, then serves
# via `npm run preview`.
#
# No secrets are baked in: VITE_API_BASE_URL is injected at runtime.
# ---------------------------------------------------------------------------
FROM node:20-alpine

WORKDIR /app

# Install dependencies first so the layer is cached across source changes.
COPY package.json package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Copy the rest of the app (node_modules is mounted over this at runtime).
COPY . .

# Build for production
RUN npm run build

EXPOSE 5173

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=5 \
    CMD wget -q -O /dev/null http://127.0.0.1:5173/ || exit 1

# Serve production build via preview
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0"]
