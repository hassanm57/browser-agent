# ==============================================================================
# Browser Agent Intelligence Pipeline - Frontend Dockerfile
# Stage 1: Build the React + Vite static bundle
# ==============================================================================
FROM node:22-alpine AS builder

WORKDIR /app

# Copy package descriptors first for Docker layer caching
COPY package*.json ./

# Install npm dependencies
RUN npm install

# Copy frontend source files
COPY . ./

# Build production assets (Vite output generated in /app/dist)
RUN npm run build

# ==============================================================================
# Stage 2: Serve the production assets with lightweight Nginx
# ==============================================================================
FROM nginx:alpine

# Remove default Nginx website files
RUN rm -rf /usr/share/nginx/html/*

# Copy custom Nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy compiled assets from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

# Expose Vite/Dashboard port
EXPOSE 5173

# Start Nginx in foreground
CMD ["nginx", "-g", "daemon off;"]
