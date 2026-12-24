const test = require('node:test');
const assert = require('node:assert');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png' };
let server, base, browser;

test.before(async () => {
  server = http.createServer((req, res) => {
    const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
    if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] || 'application/octet-stream' });
    fs.createReadStream(p).pipe(res);
  });
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  base = `http://127.0.0.1:${server.address().port}`;
  browser = await chromium.launch();
});
test.after(async () => { await browser.close(); server.close(); });

async function open(opts = {}, data = '/tests/fixtures/campgrounds_small.json') {
  const page = await browser.newPage({ viewport: opts.viewport || { width: 1000, height: 800 } });
  await page.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
  await page.goto(`${base}/site/index.html?data=${data}`);
  await page.waitForSelector('#status[data-ready="1"]');
  return page;
}
const names = page => page.$$eval('.row .name', els => els.map(e => e.textContent.trim()));

test('lists rows with recreation.gov links', async () => {
  const page = await open();
  assert.deepStrictEqual((await names(page)).sort(), ['Alpha RV', 'Beta Resort', 'Gamma Cabins', 'Zeta Mixed']);
  const href = await page.getAttribute('.row[data-id="1"] a.book', 'href');
  assert.strictEqual(href, 'https://www.recreation.gov/camping/campgrounds/1');
  assert.match(await page.textContent('.row[data-id="1"]'), /30 A/);
  assert.match(await page.textContent('.row[data-id="1"]'), /TT-30/);
  assert.match(await page.textContent('.row[data-id="1"]'), /2\.0 mi/);
});

test('min amps filter', async () => {
  const page = await open();
  await page.selectOption('#minAmps', '50');
  assert.deepStrictEqual((await names(page)).sort(), ['Beta Resort', 'Zeta Mixed']);
  assert.match(await page.textContent('.row[data-id="6"]'), /50 A/);
});

test('unknown amps are labelled unknown', async () => {
  const page = await open();
  assert.match(await page.textContent('.row[data-id="3"]'), /amps unknown/i);
});

test('missing coordinates are in the list but not on the map', async () => {
  const page = await open();
  assert.strictEqual(await page.getAttribute('#map', 'data-markers'), '3');
  assert.ok((await names(page)).includes('Gamma Cabins'));
});

test('electric-only off shows all campgrounds, including unknown types', async () => {
  const page = await open();
  await page.click('label.switch');
  assert.strictEqual((await names(page)).length, 6);
  assert.match(await page.textContent('.row[data-id="5"]'), /site types unknown/i);
});

test('empty filter shows message', async () => {
  const empty = await open({}, '/tests/fixtures/campgrounds_none.json');
  assert.strictEqual(await empty.isVisible('#empty'), true);
  assert.match(await empty.textContent('#empty'), /No campgrounds match these filters\./);
  const full = await open();
  assert.strictEqual(await full.isVisible('#empty'), false);
});

test('credit footer present', async () => {
  const page = await open();
  const t = await page.textContent('footer');
  assert.match(t, /data source: Recreation\.gov/i);
  assert.match(t, /data source: ridb\.recreation\.gov/i);
  assert.strictEqual(await page.getAttribute('footer a[href="https://www.recreation.gov"]', 'href'), 'https://www.recreation.gov');
});

test('no horizontal scroll at 390px', async () => {
  const page = await open({ viewport: { width: 390, height: 800 } });
  const over = await page.evaluate(() => document.documentElement.scrollWidth > 390);
  assert.strictEqual(over, false);
});

test('accepts a bare array of campgrounds', async () => {
  const page = await open({}, '/tests/fixtures/campgrounds_array.json');
  assert.deepStrictEqual((await names(page)).sort(), ['Alpha RV', 'Beta Resort', 'Gamma Cabins', 'Zeta Mixed']);
});

test('rows with coordinates link to maps, rows without do not', async () => {
  const page = await open();
  const href = await page.getAttribute('.row[data-id="1"] a.maps', 'href');
  assert.strictEqual(href, 'https://www.google.com/maps/search/?api=1&query=38.9%2C-120');
  assert.strictEqual(await page.$('.row[data-id="3"] a.maps'), null);
});

test('default data path works when served from the page folder or one level up', async () => {
  const page = await browser.newPage();
  await page.route('**/*', r => r.request().url().startsWith(base) ? r.continue() : r.abort());
  await page.goto(`${base}/site/index.html`);
  await page.waitForSelector('#status[data-ready="1"]');
  assert.ok((await names(page)).length > 10);
});

test('default sort puts the most amps first and unknown amps last', async () => {
  const page = await open();
  assert.deepStrictEqual(await names(page), ['Beta Resort', 'Zeta Mixed', 'Alpha RV', 'Gamma Cabins']);
});

test('sort by nearest charger and by name', async () => {
  const page = await open();
  await page.selectOption('#sort', 'charger');
  assert.strictEqual((await names(page))[0], 'Alpha RV');
  await page.selectOption('#sort', 'name');
  assert.deepStrictEqual(await names(page), ['Alpha RV', 'Beta Resort', 'Gamma Cabins', 'Zeta Mixed']);
});

test('name search narrows the list and the count', async () => {
  const page = await open();
  assert.match(await page.textContent('#count'), /^4 campgrounds/);
  await page.fill('#q', 'RES');
  assert.deepStrictEqual(await names(page), ['Beta Resort']);
  assert.match(await page.textContent('#count'), /^1 campground\b/);
});

test('rows show chips, with DC fast called out', async () => {
  const page = await open();
  const t = await page.textContent('.row[data-id="1"]');
  assert.match(t, /10 electric sites/);
  assert.match(t, /DC fast/);
  assert.strictEqual(await page.$('.row[data-id="2"] .chip.charger'), null);
});

test('clicking a map pin highlights its card', async () => {
  const page = await open();
  await page.locator('.pin').first().click({ force: true });
  assert.strictEqual(await page.locator('.row.active').count(), 1);
});

test('favicon and logo are present', async () => {
  const page = await open();
  assert.strictEqual(await page.getAttribute('link[rel="icon"]', 'href'), 'favicon.svg');
  assert.ok(await page.$('header svg.logo'));
  assert.strictEqual((await page.request.get(`${base}/site/favicon.svg`)).status(), 200);
});

test('map draws a built-in California basemap without any map tiles', async () => {
  const page = await open();
  await page.waitForSelector('.leaflet-basemap-pane path', { state: 'attached' });
  assert.ok((await page.locator('.leaflet-basemap-pane path').count()) > 100);
  assert.ok((await page.locator('.geo-label.state').count()) >= 3);
  assert.match(await page.textContent('footer'), /Natural Earth/);
});

test('city labels hide when zoomed far out', async () => {
  const page = await open();
  await page.waitForSelector('.geo-label.city');
  await page.evaluate(() => window.__plugMap.setZoom(5));
  await page.waitForFunction(() => document.getElementById('map').classList.contains('zoom-far'));
  assert.strictEqual(await page.locator('.geo-label.city').first().isVisible(), false);
  await page.evaluate(() => window.__plugMap.setZoom(8));
  await page.waitForFunction(() => !document.getElementById('map').classList.contains('zoom-far'));
  assert.strictEqual(await page.locator('.geo-label.city').first().isVisible(), true);
});

test('nearby pins group into a numbered cluster that opens when clicked', async () => {
  const page = await open({}, '/tests/fixtures/campgrounds_cluster.json');
  await page.waitForSelector('.cluster', { state: 'attached' });
  assert.strictEqual(await page.getAttribute('#map', 'data-markers'), '6');
  assert.strictEqual((await page.textContent('.cluster')).trim(), '5');
  assert.strictEqual(await page.locator('.pin').count(), 1);
  await page.waitForTimeout(800);
  const box = await page.locator('.cluster').boundingBox();
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await page.waitForFunction(() => document.querySelectorAll('.pin').length >= 3, null, { timeout: 5000 });
});

test('clicking a card opens its pin even inside a cluster', async () => {
  const page = await open({}, '/tests/fixtures/campgrounds_cluster.json');
  await page.waitForSelector('.cluster', { state: 'attached' });
  await page.waitForTimeout(800);
  await page.click('.row[data-id="102"] .name');
  await page.waitForSelector('.leaflet-popup');
  assert.match(await page.textContent('.leaflet-popup'), /Cluster Camp 2/);
});
