# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# BugLens frontend PRODUCTION image (multi-stage: Vite build -> nginx).
# Build context is ./frontend (see docker-compose*.yml), paths relative to it.
#
# The nginx layer also reverse-proxies /api/v1 to the backend service, so the
# browser talks to one origin and CORS never comes into play.
#
# No secrets are baked in: VITE_API_BASE_URL is a build ARG (vite embeds it
# into the static bundle; it cannot be changed at runtime).
# ---------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies first so the layer is cached across source changes.
COPY package.json package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi

# Copy the rest of the app and build.
COPY . .
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN npm run build

# ---- runtime --------------------------------------------------------------
FROM nginx:1.27-alpine

# The site config is bind-mounted at runtime from docker/nginx-frontend.conf
# (see docker-compose.prod.yml) because it lives outside this build context.
RUN rm /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -q -O /dev/null http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
