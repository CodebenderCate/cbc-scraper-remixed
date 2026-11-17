// Rebuilds everything on the page (docs/) that is derived from cbc-stats.user.js.
//
//   npm install --no-save terser@5 && node browser/build-bookmark.js
//
// 1. The desktop drag button: the whole script, minified, inside the bookmark.
// 2. The phone bookmark: a short loader. Phones cut long bookmark addresses short
//    (seen at 20,000 and at 5,000 characters), which leaves broken code that silently
//    does nothing, so the phone bookmark only loads docs/cbc-stats.js from the page's
//    own site. nsa-codebreaker.org's Content-Security-Policy allows a script that
//    carries the page's nonce, so the loader copies the nonce from a script already
//    on the page.
// 3. docs/cbc-stats.js: the copy of the script that the loader fetches.
const fs = require('node:fs');
const path = require('node:path');
const { minify } = require('terser');

const MAX_LENGTH = 16000; // keep a clear margin under the 20,000 cut
const srcPath = path.join(__dirname, 'cbc-stats.user.js');
const pagePath = path.join(__dirname, '..', 'docs', 'index.html');
const hostedPath = path.join(__dirname, '..', 'docs', 'cbc-stats.js');
const HOSTED_URL = 'https://codebendercate.github.io/cbc-scraper-remixed/cbc-stats.js';
const LOADER_MAX_LENGTH = 700;

const LOADER = `(function(){var d=document,n=d.querySelector('script[nonce]'),s=d.createElement('script');`
  + `if(location.hostname.indexOf('nsa-codebreaker.org')<0){alert('Open nsa-codebreaker.org and log in, then use this bookmark.');return}`
  + `if(d.getElementById('cbc-stats-view')){alert('Codebreaker Stats is already on this page. Tap Stats in the menu.');return}`
  + `window.__CBC_AUTORUN__=true;s.src='${HOSTED_URL}';if(n)s.nonce=n.nonce;`
  + `s.onerror=function(){alert('Codebreaker Stats could not load.')};d.head.appendChild(s)})()`;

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

  const loader = `javascript:${encodeURI(LOADER).replace(/#/g, '%23')}`;
  if (loader.length > LOADER_MAX_LENGTH) throw new Error(`Phone bookmark is ${loader.length} characters; limit is ${LOADER_MAX_LENGTH}.`);
  const loaderPattern = /(<textarea id="code"[^>]*>)[^<]*(<\/textarea>)/;
  if (!loaderPattern.test(page)) throw new Error('Phone bookmark box not found in docs/index.html');

  fs.writeFileSync(pagePath, page
    .replace(pattern, (_, a, b) => a + attr + b)
    .replace(loaderPattern, (_, a, b) => a + loader.replace(/&/g, '&amp;') + b));
  // ASCII-only, so the text shows correctly whatever encoding the browser assumes for the file.
  fs.writeFileSync(hostedPath, src.replace(/[^\x00-\x7f]/g, (c) => `\\u${c.charCodeAt(0).toString(16).padStart(4, '0')}`));
  console.log(`Desktop bookmark: ${href.length} characters. Phone bookmark: ${loader.length} characters.`);
})().catch((e) => { console.error(e.message); process.exit(1); });
