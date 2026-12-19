// Optional browser test. The default URL is the local website. No game files involved.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

const root = path.join(__dirname, '..');
const read = name => JSON.parse(fs.readFileSync(path.join(root, 'build', name), 'utf8'));
const reports = read('verified.json').reports;
const baseline = read('history.json')[0];
const site = process.argv[2] || pathToFileURL(path.join(root, 'docs/index.html')).href;
const output = process.env.DS2_SHOTS;
const num = n => n.toLocaleString('en-US');

async function check(browser) {
  const page = await browser.newPage({viewport: {width: 1440, height: 1000}, reducedMotion: 'reduce'});
  page.setDefaultTimeout(8000);
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('requestfailed', req => errors.push(req.url()));
  page.on('response', r => { if (r.status() >= 400) errors.push(r.url()); });
  async function shot(name) {
    if (output) await page.screenshot({path: path.join(output, name + '.png')});
  }
  async function fits(width, height) {
    await page.setViewportSize({width, height});
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
      'Horizontal overflow at width ' + width);
  }
  await page.goto(site);
  await page.waitForSelector('#rows button');
  await shot('desktop');
  for (const width of [1440, 1150, 1060, 1024, 801, 800, 740, 412, 390, 375, 320]) {
    await fits(width, 1000);
    if (width === 390) await shot('mobile');
  }
  await fits(1440, 1000);
  for (const [key, report] of Object.entries(reports)) {
    await page.click('[data-key="' + key + '"]');
    const exact = report.rows.filter(t => t.status === 'exact');
    const bytes = exact.reduce((n, t) => n + t.size, 0);
    assert.equal(await page.textContent('#matches'), num(exact.length));
    assert.equal(await page.textContent('#bytes'), num(bytes));
    assert.equal(await page.textContent('#tracked'), num(report.rows.length));
    const meta = await page.evaluate(k => {
      const t = window.LEDGER.targets[k];
      return [t.count, t.size, t.notes.length, t.excluded.length];
    }, key);
    assert.equal(await page.textContent('#rate'), (100 * exact.length / meta[0]).toFixed(5) + '% of candidates');
    assert.equal(await page.textContent('#byteRate'), (100 * bytes / meta[1]).toFixed(5) + '% of candidate bytes');
    await page.click('[data-show="classified"]');
    assert((await page.textContent('#found')).startsWith(num(meta[2]) + ' '));
    await page.click('[data-show="all"]');
    assert((await page.textContent('#found')).startsWith(num(meta[0] + meta[3]) + ' '));
    const inventory = fs.readFileSync(path.join(root, 'build', key + '.tsv'), 'utf8');
    const reviews = inventory.split('\n').filter(line => line.endsWith('\treview')).length;
    await page.selectOption('#state', 'review');
    assert((await page.textContent('#found')).startsWith(num(reviews) + ' '));
    await page.click('#clear');
    if (key === 'original') {
      // This number occurs as a VA and as an unrelated RVA.
      await page.fill('#q', '0x4016b0');
      assert.equal(await page.locator('#rows button').count(), 2);
      await page.fill('#q', 'rva:0x4016b0');
      assert.equal(await page.locator('#rows button').count(), 1);
      assert.equal(await page.textContent('#rows code'), '0x8016B0');
      await page.click('#clear');
    }
    await page.click('#sort');
    await page.click('#next');
    await page.click('#prev');
    await page.locator('.hit').nth(8).dispatchEvent('click');
    assert.match(await page.textContent('#region'), /Sector 9/);
    await page.selectOption('#sector', '3');
    assert.match(await page.textContent('#region'), /Sector 4/);
    await page.click('[data-show="tracked"]');
    await page.selectOption('#state', 'exact');
    assert((await page.textContent('#found')).startsWith(num(exact.length) + ' '));
    await page.click('#clear');
    await page.selectOption('#system', 'menus');
    assert(await page.locator('#rows button').count() > 0);
  }
  await page.click('[data-show="all"]');
  await page.selectOption('#state', 'invalid');
  assert.match(await page.innerText('#rows'), /0x140140447/);
  await page.click('#clear');
  await page.fill('#q', '0x140140450');
  assert.equal(await page.locator('#rows button').count(), 1);
  await page.click('#rows button');
  assert.match(await page.innerText('#rows'), /Every byte/);
  const url = await page.locator('#rows a').last().evaluate(a => a.href);
  await page.goto(url);
  await page.waitForSelector('.extra:visible');
  assert.match(await page.innerText('#rows'), /clearFlag@KindleController/);
  await page.click('[data-key="original"]');
  await page.fill('#q', 'rowAt@TopGroup');
  await page.click('#rows button');
  assert.match(await page.innerText('#rows'), /Every byte/);
  await page.locator('#functions').evaluate(section => section.scrollIntoView());
  await shot('register');
  await fits(1440, 1260);
  await page.mouse.move(0, 0);
  await page.locator('#compare').evaluate(section => section.scrollIntoView());
  await shot('comparison');
  assert.match(await page.innerText('#checkpoints'), new RegExp(baseline.commit.slice(0, 7)));
  const history = read('history.json');
  for (const [i, point] of history.entries()) {
    const row = page.locator('#checkpoints tr').nth(i);
    assert((await row.locator('a').getAttribute('href')).includes(point.commit));
    for (const [column, key] of ['original', 'scholar'].entries()) {
      const expected = Object.values(point[key].exact).reduce((a, b) => a+b, 0);
      assert((await row.locator('td').nth(column).textContent()).startsWith(num(expected) + ' B'));
    }
  }
  await page.locator('#history').evaluate(section => section.scrollIntoView());
  await shot('history');
  await page.locator('#compare summary').first().click();
  await page.locator('#compare summary').last().click();
  for (const width of [1024, 801, 390, 320]) await fits(width, 890);
  await page.locator('#systems a').first().click();
  await page.waitForSelector('#rows button');
  assert.equal(await page.getAttribute('[data-show="classified"]', 'aria-pressed'), 'true');
  await page.locator('#compare summary').first().click();
  await page.locator('#pairs a').first().click();
  await page.waitForSelector('.extra:visible');
  const nt = read('network-test.json');
  const inv = nt.inventory;
  await page.click('[data-key="network-test"]');
  await page.locator('#overview').evaluate(node => node.scrollIntoView());
  await fits(1440, 1000);
  assert.match(await page.innerText('#version'), new RegExp(nt.title_id));
  assert.equal(await page.textContent('#totalEntries'), num(inv.archive_entries));
  assert.equal(await page.textContent('#archivePaths'), num(inv.unique_paths));
  assert.equal(await page.textContent('#repeatedPaths'), num(inv.repeated_paths));
  assert.equal(await page.textContent('#itemCount'), num(nt.smithbox.item_rows));
  assert.equal(await page.isVisible('#functions'), false);
  assert.equal(await page.isVisible('#matches'), false);
  assert.doesNotMatch(await page.innerText('body'), /%|Exact matches|Functions matched/i);
  await shot('network-test');
  for (const width of [1440, 1150, 1060, 1024, 801, 800, 740, 412, 390, 375, 320]) {
    await fits(width, 1000);
    if (width === 390) await shot('network-mobile');
  }
  for (const group of ['menu', 'esd']) {
    await page.click('[data-archive="' + group + '"]');
    assert.equal(await page.textContent('#archivePaths'), num(inv[group + '_paths']));
    assert.equal(await page.textContent('#archiveEntries'), 'of ' + num(inv[group + '_entries']) + ' entries');
  }
  await page.click('#identity summary');
  for (const file of Object.values(nt.files)) assert((await page.innerText('#fileList')).includes(file.sha256));
  await fits(320, 900);
  await fits(1440, 1000);
  await page.locator('#bonfire').evaluate(node => node.scrollIntoView());
  await shot('network-evidence');
  for (const [i, pair] of nt.bonfire.layout_pairs.entries()) {
    await page.click('[data-position="' + i + '"]');
    assert((await page.textContent('#pairIds')).includes(pair.join(' / ')));
    assert.equal((await page.textContent('#pairEvidence')).includes('hypothesis'), i === 1);
  }
  await page.click('[data-key="scholar"]');
  assert(await page.isVisible('#functions'));
  assert.equal(await page.isVisible('#archive'), false);
  const ntURL = new URL(site);
  ntURL.searchParams.set('target', 'network-test');
  ntURL.searchParams.set('rva', '0x142780');
  await page.goto(ntURL.href);
  await page.waitForSelector('#archive');
  assert.equal(await page.getAttribute('[data-position="1"]', 'aria-pressed'), 'true');
  await page.locator('#bonfire a[href*="target=original"]').click();
  await page.waitForSelector('.extra:visible');
  assert.match(await page.innerText('#rows'), /0x142780/);
  assert.deepEqual(errors, []);
  console.log('Passed both PC editions and Network Test, progress, history, filters, links and responsive layouts.');
}

(async () => {
  const browser = await chromium.launch({executablePath: process.env.DS2_BROWSER, headless: true});
  try { await check(browser); } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
