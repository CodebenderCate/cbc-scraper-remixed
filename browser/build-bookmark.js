// Rebuilds the bookmark in docs/index.html from cbc-stats.user.js.
//
//   npm install --no-save terser@5 && node browser/build-bookmark.js
//
// The bookmark is minified because phone browsers cut long bookmark addresses short
// (one cut the unminified 34,947-character version at exactly 20,000), which leaves
// broken code that silently does nothing. The site's Content-Security-Policy only
// allows its own scripts, so the bookmark cannot load this file from elsewhere;
// the whole script has to fit inside it.
const fs = require('node:fs');
const path = require('node:path');
const { minify } = require('terser');

const MAX_LENGTH = 16000; // keep a clear margin under the 20,000 cut
const srcPath = path.join(__dirname, 'cbc-stats.user.js');
const pagePath = path.join(__dirname, '..', 'docs', 'index.html');

(async () => {
  const src = fs.readFileSync(srcPath, 'utf8');
  const { code } = await minify(`(function(){window.__CBC_AUTORUN__=true;\n${src}\n})()`, {
    compress: { passes: 2 },
    mangle: true,
    format: { comments: false, ascii_only: true, quote_style: 1 },
  });
  const href = `javascript:${encodeURI(code).replace(/#/g, '%23')}`;
  if (href.length > MAX_LENGTH) throw new Error(`Bookmark is ${href.length} characters; limit is ${MAX_LENGTH}.`);
  const attr = href.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
  const page = fs.readFileSync(pagePath, 'utf8');
  const pattern = /(<a class="b" id="bm" href=")[^"]*(")/;
  if (!pattern.test(page)) throw new Error('Bookmark link not found in docs/index.html');
  fs.writeFileSync(pagePath, page.replace(pattern, (_, a, b) => a + attr + b));
  console.log(`Bookmark rebuilt: ${href.length} characters.`);
})().catch((e) => { console.error(e.message); process.exit(1); });
