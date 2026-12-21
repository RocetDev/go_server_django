# --- Этап 1: сборка Vue -------------------------------------------------------
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci || npm install
COPY . .
# в контейнере собираем в dist/ (локально по умолчанию - backend/static)
RUN VITE_OUT_DIR=dist VITE_BASE=/ npm run build

# --- Этап 2: раздача статики nginx'ом -----------------------------------------
# Контейнер полностью независим от backend: только файлы из dist/.
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
