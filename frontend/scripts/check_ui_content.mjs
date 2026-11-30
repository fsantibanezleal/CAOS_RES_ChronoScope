// Cross-check rendered content against the authoritative contract catalog and readability requirements.
// Screenshots, receipts and browser temporary files must stay outside the source repository.
import { createRequire } from 'node:module';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { resolve, join, dirname, relative, isAbsolute, basename, sep } from 'node:path';
import { readFileSync, writeFileSync, mkdirSync, existsSync, realpathSync, readdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';

const args = process.argv.slice(2), opt = {};
for (let i = 0; i < args.length; i += 2) {
  if (!['--frontend', '--repo', '--url', '--out'].includes(args[i]) || !args[i + 1]) throw new Error('Usage: check_ui_content.mjs --url URL --out EXTERNAL_PATH [--frontend PATH] [--repo PATH]');
  if (opt[args[i]]) throw new Error(`Duplicate ${args[i]}`);
  opt[args[i]] = args[i + 1];
}
for (const k of ['--url', '--out']) if (!opt[k]) throw new Error(`Missing ${k}`);
const frontend = resolve(opt['--frontend'] ?? join(dirname(fileURLToPath(import.meta.url)), '..'));
const repo = resolve(opt['--repo'] ?? join(frontend, '..')), out = resolve(opt['--out']);
function canonicalFuturePath(path) {
  if (existsSync(path)) return realpathSync(path);
  return join(canonicalFuturePath(dirname(path)), basename(path));
}
function within(parent, child) { const rel = relative(parent, child); return rel === '' || (rel !== '..' && !rel.startsWith(`..${sep}`) && !isAbsolute(rel)); }
for (const root of [repo, frontend]) if (within(realpathSync(root), canonicalFuturePath(out))) throw new Error('--out and its scratch directory must be external to the repository/frontend, including symlink targets.');
const base = new URL(opt['--url'].replace(/\/?$/, '/'));
if (!['http:', 'https:'].includes(base.protocol)) throw new Error('URL must be HTTP(S)');
if (existsSync(out) && readdirSync(out).length) throw new Error('--out must be a new or empty external directory; previous evidence is preserved.');
mkdirSync(out, { recursive: true });
const scratch = join(out, 'tmp'); mkdirSync(scratch, { recursive: true }); process.env.TEMP = scratch; process.env.TMP = scratch;
const require = createRequire(join(frontend, 'package.json'));
const { chromium } = require('playwright');
// The shell exposes ESM-only exports; resolve its explicit installed key module.
const shellKeys = join(frontend, 'node_modules/@fasl-work/caos-app-shell/dist/keys.js');
const keys = await import(pathToFileURL(shellKeys).href);
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const catalogPath = join(repo, 'docs/contracts/catalog.md'), catalogBytes = readFileSync(catalogPath);
const primary = catalogBytes.toString('utf8').split(/^##\s+History\b/im)[0];
const expected = primary.split(/\r?\n/).filter(l => /^\|/.test(l)).map(l => l.split('|').slice(1, -1).map(c => c.trim().replace(/`/g, ''))).filter(c => /^\d+\.\d+\.\d+$/.test(c[1] ?? '')).map(c => ({ id: c[0], version: c[1], schema: c[3].split(/[\\/]/).at(-1) }));
if (!expected.length || new Set(expected.map(v => v.id)).size !== expected.length || expected.some(v => !v.id || !v.schema)) throw new Error('Authoritative primary catalog must contain nonempty unique IDs, versions and schema basenames.');
const result = { schema: 'chronoscope-ui-content/1', url: base.href, started: new Date().toISOString(), probe_sha256: digest(readFileSync(new URL(import.meta.url))), catalog: { path: catalogPath, sha256: digest(catalogBytes), records: expected }, local_head: execFileSync('git', ['rev-parse', 'HEAD'], { cwd: repo, encoding: 'utf8' }).trim(), contexts: [], failures: [] };
const browser = await chromium.launch({ headless: true });
try {
  const req = await browser.newContext();
  try { const r = await req.request.get(new URL('build.json', base).href); if (!r.ok()) throw new Error(`HTTP ${r.status()}`); result.served_build = await r.json(); } catch (e) { result.failures.push({ check: 'served-build', error: String(e) }); }
  await req.close();
  const cases = [];
  for (const width of [390, 1280]) for (const lang of ['en', 'es']) for (const theme of ['light', 'dark']) cases.push({ width, height: width === 390 ? 844 : 800, lang, theme, wide: false });
  for (const lang of ['en', 'es']) for (const theme of ['light', 'dark']) cases.push({ width: 390, height: 844, lang, theme, wide: true });
  for (const c of cases) {
    const name = `${c.width}x${c.height}_${c.lang}_${c.theme}${c.wide ? '_wide' : ''}`;
    const state = { ...c, name, checks: [], screenshots: [] }; result.contexts.push(state);
    const ctx = await browser.newContext({ viewport: { width: c.width, height: c.height }, deviceScaleFactor: 1 });
    await ctx.addInitScript(({ tk, lk, theme, lang, wide }) => {
      localStorage.setItem(tk, theme); localStorage.setItem(lk, lang);
      if (wide) {
        const add = () => { const s = document.createElement('style'); s.textContent = ':root, :root[data-theme] { --font-sans: Verdana, "DejaVu Sans", sans-serif !important; }'; document.documentElement.appendChild(s); };
        if (document.documentElement) add(); else { const o = new MutationObserver(() => { if (document.documentElement) { o.disconnect(); add(); } }); o.observe(document, { childList: true }); }
      }
    }, { tk: keys.THEME_STORAGE_KEY, lk: keys.LANG_STORAGE_KEY, ...c });
    const page = await ctx.newPage(); page.setDefaultTimeout(15000);
    async function check(id, fn) { try { const evidence = await fn(); state.checks.push({ id, pass: true, evidence }); } catch (e) { const f = { context: name, check: id, error: String(e) }; state.checks.push({ id, pass: false, error: String(e) }); result.failures.push(f); } }
    async function shot(label, locator) {
      const path = join(out, `${name}_${label}.png`);
      const bytes = locator ? await locator.screenshot({ path }) : await page.screenshot({ path });
      state.screenshots.push({ path, bytes: bytes.length, sha256: digest(bytes), url: page.url() });
    }
    await check('fingerprint-scope', async () => {
      await page.goto(new URL('app', base).href); await page.locator('.cs-fingerprint').waitFor(); await page.evaluate(() => document.fonts.ready);
      const identity = await page.evaluate(() => ({ lang: document.documentElement.lang, theme: document.documentElement.dataset.theme }));
      if (!identity.lang.startsWith(c.lang) || identity.theme !== c.theme) throw new Error(`Wrong locale/theme ${JSON.stringify(identity)}`);
      const fp = page.locator('.cs-fingerprint'); const text = await fp.innerText(); await shot('fingerprint', fp);
      if (/\b(?:best|mejor)\s*MASE\b/i.test(text)) throw new Error(`Unqualified best-MASE label remains: ${text}`);
      return { text, identity };
    });
    await check('architecture', async () => {
      await page.goto(new URL('implementation', base).href); await page.getByRole('tab', { name: c.lang === 'es' ? 'Cómputo' : 'Computation', exact: true }).waitFor(); await page.evaluate(() => document.fonts.ready);
      const labels = c.lang === 'es' ? ['Motores Python', 'Contratos', 'Vistas web'] : ['Python engines', 'Artifact contracts', 'Browser views'];
      const measured = [];
      for (const label of labels) {
        const l = page.getByText(label, { exact: true }).filter({ visible: true }); await l.waitFor();
        measured.push(await l.evaluate(el => {
          const r = el.getBoundingClientRect(), style = getComputedStyle(el), m = typeof el.getScreenCTM === 'function' ? el.getScreenCTM() : null;
          const scale = m ? Math.min(Math.hypot(m.a, m.b), Math.hypot(m.c, m.d)) : 1;
          const range = document.createRange(); range.selectNodeContents(el); const ink = range.getBoundingClientRect();
          return { text: el.textContent.trim(), svg: el.namespaceURI === 'http://www.w3.org/2000/svg', x: r.x, y: r.y, width: r.width, height: r.height, effective_font_px: parseFloat(style.fontSize) * scale, scrollWidth: el.scrollWidth, clientWidth: el.clientWidth, ink: { x: ink.x, right: ink.right }, viewport: innerWidth };
        }));
      }
      const figure = page.locator('figure').filter({ hasText: labels[0] }).first();
      await shot('architecture', await figure.count() ? figure : undefined);
      // SVG scrollWidth/clientWidth can mix transformed screen units and user units;
      // use rendered glyph bounds for SVG, and DOM overflow measures only for HTML.
      const problems = measured.filter(v => v.effective_font_px < 14 - .01 || v.x < -1 || v.x + v.width > v.viewport + 1 || (!v.svg && v.clientWidth > 0 && v.scrollWidth > v.clientWidth + 1) || v.ink.x < v.x - 1 || v.ink.right > v.x + v.width + 1).map(v => `${v.text}: font=${v.effective_font_px.toFixed(2)}px, bounds=${JSON.stringify(v)}`);
      if (c.width === 390 && !measured.every((v, i) => !i || v.y >= measured[i - 1].y + measured[i - 1].height - 1)) problems.push('Phone nodes are not vertically stacked');
      if (c.width === 1280 && !measured.every((v, i) => !i || v.x >= measured[i - 1].x + measured[i - 1].width - 1)) problems.push('Desktop nodes do not flow left-to-right');
      state.architecture_measurements = measured;
      if (problems.length) throw new Error(problems.join('\n'));
      return measured;
    });
    await check('catalog-cross-check', async () => {
      // Independent navigation and normative catalog comparison, not source-text mirroring.
      await page.getByRole('tab', { name: c.lang === 'es' ? 'Límites' : 'Boundaries', exact: true }).click();
      await page.getByRole('tab', { name: c.lang === 'es' ? 'Contratos' : 'Contracts', exact: true }).click();
      const table = page.locator('table').filter({ has: page.getByRole('columnheader', { name: c.lang === 'es' ? 'Límite' : 'Boundary', exact: true }) }).first(); await table.waitFor();
      const rows = await table.locator('tbody tr').evaluateAll(els => els.map(el => [...el.children].filter(cell => cell.matches('th,td')).map(cell => cell.textContent.trim())));
      const headers = await table.locator('thead th').allTextContents(); await shot('contracts', table);
      const ids = rows.map(r => r[0]); const wanted = expected.map(r => r.id); const missing = wanted.filter(x => !ids.includes(x)), extra = ids.filter(x => !wanted.includes(x));
      state.catalog_actual = { headers, rows, missing, extra };
      if (missing.length || extra.length || ids.length !== expected.length || new Set(ids).size !== ids.length) throw new Error(`Catalog mismatch: ${JSON.stringify({ expected: wanted, actual: ids, missing, extra })}`);
      const vi = headers.findIndex(x => /^(?:version|versión)$/i.test(x.trim()));
      if (vi >= 0) { const wrong = expected.filter(v => rows.find(r => r[0] === v.id)?.[vi] !== v.version); if (wrong.length) throw new Error(`Version mismatch: ${JSON.stringify(wrong)}`); }
      const si = headers.findIndex(x => /^(?:schema|esquema)$/i.test(x.trim()));
      if (si >= 0) { const wrong = expected.filter(v => rows.find(r => r[0] === v.id)?.[si] !== v.schema); if (wrong.length) throw new Error(`Schema mismatch: ${JSON.stringify(wrong)}`); }
      const scroll = table.locator('..');
      const overflow = await scroll.evaluate(el => ({ width: el.clientWidth, scrollWidth: el.scrollWidth, tabIndex: el.tabIndex }));
      let keyboard = 'not needed; table fits';
      if (overflow.scrollWidth > overflow.width + 1) {
        if (overflow.tabIndex < 0) throw new Error('Overflowing contracts table region is not keyboard focusable');
        await scroll.evaluate(el => { el.scrollLeft = 0; }); await scroll.focus(); await page.keyboard.press('ArrowRight');
        await page.waitForFunction(el => el.scrollLeft > 0, await scroll.elementHandle(), { timeout: 3000 });
        keyboard = { scrollLeft: await scroll.evaluate(el => el.scrollLeft), ...overflow };
      }
      return { count: ids.length, versions_checked: vi >= 0, schemas_checked: si >= 0, keyboard, normative_catalog_sha256: result.catalog.sha256 };
    });
    await ctx.close();
  }
} catch (error) {
  // A browser/context failure must never leave an apparently passing receipt.
  result.failures.push({ check: 'probe-runtime', error: String(error) });
} finally {
  try { await browser.close(); } catch (error) { result.failures.push({ check: 'browser-close', error: String(error) }); }
  result.finished = new Date().toISOString(); result.pass = result.failures.length === 0;
  writeFileSync(join(out, 'receipt.json'), JSON.stringify(result, null, 2) + '\n');
}
console.log(JSON.stringify({ pass: result.pass, contexts: result.contexts.length, checks: result.contexts.reduce((n, c) => n + c.checks.length, 0), failures: result.failures.length, receipt: join(out, 'receipt.json'), served_build: result.served_build }));
process.exitCode = result.pass ? 0 : 1;
