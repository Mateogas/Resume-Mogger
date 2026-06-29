# Frontend image: build the Vite/React app, serve the static output with nginx.
# Mirrors what Vercel does (vite build), plus an nginx /api proxy for single-origin local runs.

# --- build stage ---
FROM node:20-alpine AS build
WORKDIR /app

# Install deps first so this layer caches unless the lockfile changes.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# --- serve stage ---
FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
