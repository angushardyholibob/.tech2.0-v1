// Static file server for the site/ directory.
//
// Deliberately dependency-free — the site is a handful of HTML, CSS, JS and
// image files, so node:http does the job and there is nothing to install or
// keep patched. site/ is the web root, which is what makes the pages' own
// relative "assets/..." references resolve without any rewriting.

const http = require('node:http')
const fs = require('node:fs')
const path = require('node:path')

const ROOT = path.join(__dirname, 'site')
const PORT = process.env.PORT || 3000

const TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
  '.ico': 'image/x-icon',
  '.json': 'application/json; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
}

// Resolve a URL path to a file inside ROOT, or null if it escapes ROOT or
// matches nothing. Tries, in order: the path itself, path + ".html" (so
// /version-b works as well as /version-b.html), and path/index.html.
function resolve(urlPath) {
  let decoded
  try {
    decoded = decodeURIComponent(urlPath.split('?')[0].split('#')[0])
  } catch {
    return null // malformed percent-encoding
  }

  const target = path.join(ROOT, path.normalize(decoded))
  // normalize() collapses "..", but a leading "../" survives it, so confirm
  // the result is still under ROOT before touching the filesystem.
  if (target !== ROOT && !target.startsWith(ROOT + path.sep)) return null

  for (const candidate of [target, target + '.html', path.join(target, 'index.html')]) {
    let stat
    try {
      stat = fs.statSync(candidate)
    } catch {
      continue
    }
    if (stat.isFile()) return candidate
  }
  return null
}

const server = http.createServer((req, res) => {
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    res.writeHead(405, { 'content-type': 'text/plain; charset=utf-8', allow: 'GET, HEAD' })
    return res.end('Method not allowed')
  }

  const file = resolve(req.url)
  if (!file) {
    res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' })
    return res.end('Not found')
  }

  const ext = path.extname(file).toLowerCase()
  // Assets are not fingerprinted, so cache them for an hour rather than a
  // year — long enough to help, short enough that a redeploy shows through.
  const cache = ext === '.html' ? 'no-cache' : 'public, max-age=3600'
  res.writeHead(200, { 'content-type': TYPES[ext] || 'application/octet-stream', 'cache-control': cache })

  if (req.method === 'HEAD') return res.end()

  const stream = fs.createReadStream(file)
  stream.on('error', () => res.destroy())
  stream.pipe(res)
})

server.listen(PORT, () => {
  console.log(`serving ${ROOT} on port ${PORT}`)
})
