# --- Этап 1: сборка Vue -------------------------------------------------------
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci || npm install
COPY . .
# в контейнере собираем в dist/ (локально по умолчанию - backend/static)
RUN VITE_OUT_DIR=dist VITE_BASE=/ npm run build

# --- Этап 2: раздача статики и прокси на backend ------------------------------
FROM node:20-alpine
WORKDIR /app
COPY --from=build /app/dist ./dist
COPY server.js .
EXPOSE 80
CMD ["node", "server.js"]
