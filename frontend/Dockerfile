# Stage 1: build the static files
FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# The API address is the default in src/api/client.ts (http://localhost:8000/api/v1).
RUN npm run build

# Stage 2: only nginx and the built files, without Node and node_modules
FROM nginx:1.29-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
