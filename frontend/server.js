/**
 * Мини-сервер фронтенда: раздаёт собранный Vue (dist/) и проксирует
 * API/админку/медиа на Django. Без зависимостей, вместо nginx.
 *
 * Проксируются префиксы: /api, /admin, /media, /static (статика админки
 * и DRF). Остальное - файлы из dist, SPA-fallback на index.html.
 *
 * Заголовок Host пересылается как есть (с портом) - это важно для
 * CSRF-проверки Django при заходе по IP локальной сети.
 */
import http from 'node:http'
import fs from 'node:fs'
import path from 'node:path'

const PORT = process.env.PORT || 80
const BACKEND = process.env.BACKEND_URL || 'http://backend:8000'
const ROOT = path.resolve('/app/dist')

const PROXY_RE = /^\/(api|admin|media|static)(\/|$)/

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.ico': 'image/x-icon',
  '.woff2': 'font/woff2',
  '.map': 'application/json',
}

function proxy(req, res) {
  const upstream = http.request(
    `${BACKEND}${req.url}`,
    { method: req.method, headers: req.headers },
    (pr) => {
      res.writeHead(pr.statusCode || 502, pr.headers)
      pr.pipe(res)
    },
  )
  upstream.on('error', () => {
    res.writeHead(502, { 'Content-Type': 'text/plain; charset=utf-8' })
    res.end('Backend недоступен')
  })
  req.pipe(upstream)
}

function serveStatic(req, res) {
  let urlPath = decodeURIComponent(new URL(req.url, 'http://x').pathname)
  let file = path.normalize(path.join(ROOT, urlPath))
  // защита от выхода за пределы dist/
  if (!file.startsWith(ROOT)) file = path.join(ROOT, 'index.html')
  if (!fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    // SPA-fallback: неизвестные маршруты отдаём через index.html
    file = path.join(ROOT, 'index.html')
  }
  res.writeHead(200, {
    'Content-Type': MIME[path.extname(file)] || 'application/octet-stream',
  })
  fs.createReadStream(file).pipe(res)
}

http.createServer((req, res) => {
  if (PROXY_RE.test(new URL(req.url, 'http://x').pathname)) proxy(req, res)
  else serveStatic(req, res)
}).listen(PORT, () => console.log(`frontend listening on :${PORT} -> ${BACKEND}`))
