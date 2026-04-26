# ─────────────────────────────────────────────────────────────────────────────
# OPEX Manager — Frontend Production Dockerfile
# Builds the Vite/React app then serves it via nginx.
# ─────────────────────────────────────────────────────────────────────────────

# ── Stage 1: build ───────────────────────────────────────────────────────────
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies first (layer-cached separately from source)
COPY package.json package-lock.json* ./
RUN npm ci --prefer-offline

# Copy source and build
COPY . .
# VITE_API_BASE_URL and VITE_WS_URL must be provided at build time via --build-arg
ARG VITE_API_BASE_URL=https://your-domain.com
ARG VITE_WS_URL=wss://your-domain.com
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL \
    VITE_WS_URL=$VITE_WS_URL
RUN npm run build


# ── Stage 2: serve ───────────────────────────────────────────────────────────
FROM nginx:1.27-alpine AS runtime

LABEL maintainer="Gagan Sharma" \
      version="3.0.0" \
      description="OPEX Manager frontend"

# Remove default nginx config
RUN rm /etc/nginx/conf.d/default.conf

# Custom nginx config (see nginx.conf below)
COPY nginx.conf /etc/nginx/conf.d/opex.conf

# Copy built static assets
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
