# SLATE Landing Page Docker — Phaser-powered static frontend
# Modified: 2026-02-12T06:00:00Z | Author: COPILOT | Change: Standalone Dockerfile for slate-landing Phaser build
#
# Build:  docker build -t slate-landing:local -f Dockerfile .
# Run:    docker run -p 3000:80 slate-landing:local
#
# This produces a static bundle (Vite build) served via nginx.
# For the full SLATE stack with Phaser, use the root Dockerfile instead.

# ═══════════════════════════════════════════════════════════════════════════════
# Stage 1: Node.js build — compile TypeScript + Vite bundle
# ═══════════════════════════════════════════════════════════════════════════════
FROM node:22-alpine AS builder

WORKDIR /build

# Copy package files for cache-friendly install
COPY package.json ./
RUN npm install --frozen-lockfile 2>/dev/null || npm install

# Copy source and build
COPY . .
RUN npm run build

# ═══════════════════════════════════════════════════════════════════════════════
# Stage 2: nginx — serve static assets
# ═══════════════════════════════════════════════════════════════════════════════
FROM nginx:alpine

# Copy Vite build output to nginx
COPY --from=builder /build/dist /usr/share/nginx/html

# Custom nginx config for SPA routing
RUN echo 'server { \
    listen 80; \
    server_name _; \
    root /usr/share/nginx/html; \
    index index.html; \
    location / { \
        try_files $uri $uri/ /index.html; \
    } \
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff2?)$ { \
        expires 1y; \
        add_header Cache-Control "public, immutable"; \
    } \
}' > /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
