'use strict';
const $ = id => document.getElementById(id);
const set = (id, value) => { $(id).textContent = value; };
const num = value => value.toLocaleString('en-US');
const hex = n => '0x' + Number(n).toString(16).toUpperCase();
const repo = 'https://github.com/ElderLich/ds2-decomp';
const blob = repo + '/blob/main/';
const editions = ['original', 'scholar'];
const pageSize = 12;
const labels = Object.fromEntries([...$('state').options].map(o => [o.value, o.textContent]));
const excluded = ['review', 'invalid', 'lib', 'thunk', 'split', 'outside'];
const totals = {};

function el(tag, text = '', cls = '') {
  const x = document.createElement(tag);
  x.textContent = text;
  x.className = cls;
  return x;
}
function link(text, href) {
  const a = el('a', text);
  a.href = href;
  return a;
}
function buttonState(data, value) {
  for (const button of document.querySelectorAll('[data-' + data + ']')) {
    button.setAttribute('aria-pressed', String(button.dataset[data] === value));
  }
}
function formatDate(iso) {
  return new Date(iso + 'T00:00:00Z').toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'
  });
}
function sumExact(db) {
  const exact = db.tracked.filter(t => t.result === 'exact');
  return {matches: exact.length, size: exact.reduce((n, t) => n + t.size, 0), tracked: db.tracked.length};
}
function tableRow(id, title, render) {
  const tr = el('tr'), th = el('th');
  th.scope = 'row';
  th.append(title);
  tr.append(th);
  for (const edition of editions) {
    const td = el('td');
    td.append(render(LEDGER.targets[edition], edition));
    tr.append(td);
  }
  $(id).append(tr);
}
function detailsURL(edition, rva) {
  return '?target=' + edition + '&rva=' + hex(rva) + '#functions';
}
function comparison() {
  const pairs = new Map();
  for (const edition of editions) {
    const target = LEDGER.targets[edition];
    totals[edition] = sumExact(target);
    for (const t of target.tracked) {
      const pair = t.source + '/' + t.symbol;
      if (!pairs.has(pair)) pairs.set(pair, {});
      pairs.get(pair)[edition] = t;
    }
  }
  tableRow('comparison', 'IDA entries', db => num(db.ida));
  tableRow('comparison', 'Additional inventory entries', db => num(db.excluded.length + db.count - db.ida));
  tableRow('comparison', 'Candidate spans', db => num(db.count));
  tableRow('comparison', 'Candidate bytes', db => num(db.size));
  tableRow('comparison', 'Boundaries under review', db => num(db.classes.review || 0));
  tableRow('comparison', 'Invalid boundaries', db => num(db.classes.invalid || 0));
  tableRow('comparison', 'Classified entries', db => num(db.notes.length));
  tableRow('comparison', 'Tracked functions', db => num(db.tracked.length));
  tableRow('comparison', 'Byte matches', (_, k) => num(totals[k].matches));
  tableRow('comparison', 'Verified bytes', (_, k) => num(totals[k].size));

  for (const pair of pairs.values()) {
    const {symbol, source} = pair.original || pair.scholar;
    const name = el('span', symbol);
    name.append(el('small', source));
    tableRow('pairs', name, (_, k) => {
      const t = pair[k];
      if (!t) return '—';
      const a = link(labels[t.result], detailsURL(k, t.rva));
      a.className = t.status;
      a.append(el('small', num(t.size) + ' B'));
      return a;
    });
  }
  for (const [id, label] of Object.entries(LEDGER.systems)) {
    $('system').add(new Option(label, id));
    tableRow('systems', label, (target, k) => {
      const count = target.notes.filter(note => note.system === id).length;
      return count ? link(num(count) + ' →', '?target=' + k + '&system=' + id + '#functions') : '0';
    });
  }
  const checkpoints = [...LEDGER.history];
  const last = checkpoints.at(-1);
  const recorded = last.asOf === LEDGER.asOf && editions.every(k =>
    ['matches', 'size', 'tracked'].every(field => last[k][field] === totals[k][field]));
  if (!recorded) checkpoints.push({...totals, asOf: LEDGER.asOf, commit: 'main'});
  for (const [i, checkpoint] of checkpoints.entries()) {
    const current = checkpoint.commit === 'main';
    const a = link(formatDate(checkpoint.asOf),
      repo + '/blob/' + checkpoint.commit + '/build/verified.json');
    a.append(el('small', current ? 'Current' : checkpoint.commit.slice(0, 7) +
      (i === checkpoints.length - 1 ? ' · Current totals' : '')));
    tableRow('checkpoints', a, (_, k) => {
      const point = checkpoint[k];
      const data = el('span', num(point.size) + ' B');
      const gain = i ? point.size - checkpoints[i - 1][k].size : 0;
      if (gain) data.append(el('span', '  +' + num(gain) + ' B', 'exact'));
      data.append(el('small', num(point.matches) + ' of ' + num(point.tracked) + ' tracked'));
      return data;
    });
  }
}

let key, db, tracked, active, classified;
let show = 'tracked', bySize = false, page = 0, bin = -1;
const binOf = rva => Math.floor(rva * db.bins.length / db.limit);

function describeBin(i) {
  set('dialTitle', i < 0 ? 'Exact matches' : 'Sector ' + String(i + 1).padStart(2, '0'));
  set('dialValue', i < 0 ? num(totals[key].matches) : num(Math.round(db.bins[i] / 1024)));
  set('dialUnit', i < 0 ? 'of ' + num(db.count) + ' candidates' : 'KiB indexed');
}

function ring() {
  const svg = $('map'), scale = Math.max(...db.bins);
  const hits = new Set(tracked.filter(t => t.result === 'exact').map(t => binOf(t.rva)));
  svg.replaceChildren();
  function add(tag, atts) {
    const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const k in atts) n.setAttribute(k, atts[k]);
    svg.append(n);
    return n;
  }
  function point(r, i) {
    const a = 2 * Math.PI * i / db.bins.length;
    return [225 + r * Math.sin(a), 225 - r * Math.cos(a)];
  }
  function line(r, t, i, stroke, width) {
    const [x1, y1] = point(r, i), [x2, y2] = point(t, i);
    add('line', {x1, y1, x2, y2, stroke, 'stroke-width': width});
  }
  function circle(r, stroke, width, dash = '') {
    add('circle', {r, cx: 225, cy: 225, stroke, fill: 'none', 'stroke-width': width, 'stroke-dasharray': dash});
  }
  function gem(r, i, size, fill) {
    const [x, y] = point(r, i);
    add('path', {d: 'M0 -9 5 0 0 9 -5 0Z', fill, stroke: '#211f1a',
      transform: 'translate(' + x + ' ' + y + ') rotate(' + (360 * i / db.bins.length) + ') scale(' + size + ')'});
  }
  circle(210, '#8e794e', .8);
  circle(206, '#ad9261', .65);
  circle(192, '#dec08b', .8);
  circle(185, '#978663', .8, '2 5');
  circle(109, '#997a53', 1);
  circle(103, '#947a53', 1);
  circle(97, '#978664', .65, '1 5');
  db.bins.forEach((value, i) => {
    for (let j = 0; j < 4; j++) {
      const major = j === 0 && i % 2 === 0;
      line(major ? 194 : 199, 205, i + j / 4, major ? '#ebbd81' : '#9d8a66', major ? 1 : .6);
    }
    const ink = i === bin ? '#fff5dc' : i % 4 === 0 ? '#f0ce94' : '#b59666';
    line(115, 181, i, '#3a4843', 4);
    line(115, 115 + 66 * value / scale, i, ink, i % 4 === 0 ? 4.6 : 3.3);
    if (i % 12 === 0) gem(207, i, i % 24 ? .7 : 1.4, '#ffd89d');
    if (hits.has(i)) gem(186, i, .95, '#93ffde');
    const points = [point(110, i-.5), point(208, i-.5), point(208, i+.5), point(110, i+.5)];
    const poly = add('polygon', {points: points.map(p => p.join(',')).join(' '), class: 'hit'});
    poly.onmouseenter = () => describeBin(i);
    poly.onmouseleave = () => describeBin(bin);
    poly.onclick = () => {
      reset('all', i);
      $('functions').scrollIntoView();
    };
  });
  describeBin(bin);
}

function scope() {
  const s = $('scopeData');
  s.replaceChildren(el('p', db.label + ' · SHA-256'), el('code', db.sha256),
    el('p', 'Image base ' + hex(db.base) + '. Candidates are contiguous spans in .text from IDA 9.2 and individually reviewed virtual entries. Spans containing unresolved interior virtual entries remain under review. The pool may include runtime code, fragments and folded functions.'),
    el('p', 'Exclusions — ' + Object.entries(db.classes).filter(([k]) => k !== 'candidate')
      .map(([k, v]) => num(v) + ' ' + labels[k].toLowerCase()).join(', ') + '.'),
    el('p', 'Gold bars group candidate bytes by starting address. Green diamonds mark sectors with a byte match.'),
    el('p', 'Local MSVC compiler ' + db.compiler_version + ' · ' + db.flags.join(' ')),
    el('p', 'PE linker fields alone cannot identify the original compiler.'),
    link('View compiler fingerprints ↗', blob + 'build/verified.json'));
  if (db.count + db.excluded.length > db.ida) {
    s.append(link('Additional entries and boundary reviews ↗', blob + 'build/boundaries.json'));
  }
}

function archiveDial(group) {
  const inv = LEDGER.networkTest.inventory;
  const [title, paths, count] = {
    all: ['Distinct paths', inv.unique_paths, inv.archive_entries],
    menu: ['Menu paths', inv.menu_paths, inv.menu_entries],
    esd: ['ESD paths', inv.esd_paths, inv.esd_entries]
  }[group];
  buttonState('archive', group);
  set('archiveLabel', title);
  set('archivePaths', num(paths));
  set('archiveEntries', 'of ' + num(count) + ' entries');
  const svg = $('archiveMap');
  svg.replaceChildren();
  function draw(tag, attrs) {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
    svg.append(node);
  }
  const circle = (r, stroke, width, extra = {}) => draw('circle',
    {cx: 225, cy: 225, r, stroke, fill: 'none', 'stroke-width': width, ...extra});
  circle(205, '#a98b59', 1);
  circle(182, '#a98b59', 1);
  circle(162, '#443e31', 18);
  circle(162, '#91cbb3', 18, {pathLength: count, 'stroke-dasharray': paths + ' ' + count,
    transform: 'rotate(-90 225 225)'});
  circle(143, '#c6a674', 1);
  circle(135, '#b39b74', 1, {'stroke-dasharray': '1 5'});
  for (let i = 0; i < 120; i++) {
    const transform = 'rotate(' + i * 3 + ' 225 225)';
    draw('line', {x1: 225, x2: 225, y1: 25, y2: i % 5 ? 32 : 39, stroke: '#cba36c', transform});
    if (i % 15 === 0) draw('path', {d: 'M225 9 231 21 225 33 219 21Z', fill: '#f4cd8a', transform});
  }
}

function layoutPosition(index) {
  const pairs = LEDGER.networkTest.bonfire.layout_pairs;
  const ids = pairs[index];
  buttonState('position', String(index));
  set('pairIds', 'Position ' + (index + 1) + ' · ' + ids.join(' / '));
  set('pairEvidence', index === 1
    ? 'Neither ID appears directly in either Windows file. English and Japanese Network Test records 10101 and 19001 suggest spell attunement. The link to this position remains a hypothesis.'
    : 'Both IDs occur exactly once in each Windows file, inside the top bonfire menu method. The nearby label ID is ' +
      (10100 + index) + '. ' + (index > 1 ? 'Both Network Test languages store only whitespace at this label.' : 'Both Network Test languages contain visible text at this label.'));
}

function networkStudy() {
  const nt = LEDGER.networkTest, inv = nt.inventory, item = nt.smithbox;
  set('version', 'PlayStation 3 · ' + nt.title_id + ' · ' + nt.app_version);
  set('totalEntries', num(inv.archive_entries));
  set('pathCount', num(inv.unique_paths) + ' distinct paths');
  set('repeatedPaths', num(inv.repeated_paths));
  set('regulation', num(inv.regulation_entries));
  set('unitTests', num(inv.unit_test_rows) + ' UnitTestParam rows');
  set('itemCount', num(item.item_rows));
  set('itemSize', num(item.item_size) + ' B per Smithbox row');
  set('smithItems', 'Item IDs ' + item.item_ids.join(' and ') + ' belong to a group of ' +
    item.same_tail_rows + ' records that agree after the first four bytes. Neither ID occurs directly in the four shop and loot tables checked.');
  set('controlItem', 'One other ID in that group, ' + item.control_id + ', occurs in loot row ' +
    item.control_lots_at_0x10.join(', ') + '. Whether players could obtain the Smithboxes remains open.');
  set('ps3Version', nt.title_id + ' · version ' + nt.version + ' · ' + nt.format + ' · ' +
    nt.architecture + ' · ' + nt.byte_order + ' endian');
  $('fileList').replaceChildren();
  for (const [name, file] of Object.entries(nt.files)) {
    $('fileList').append(el('p', name + ' · ' + num(file.bytes) + ' B'), el('code', file.sha256));
  }
  $('positions').replaceChildren();
  nt.bonfire.layout_pairs.forEach((pair, i) => {
    const b = el('button');
    b.dataset.position = i;
    b.append(el('strong', '0' + (i + 1)), el('small', i === 1 ? 'PC gap' : 'PC pair'));
    b.onclick = () => layoutPosition(i);
    $('positions').append(b);
  });
  layoutPosition(1);
  archiveDial('all');
}

function edition(target) {
  const consoleBuild = target === 'network-test';
  for (const node of document.querySelectorAll('[data-pc]')) node.hidden = consoleBuild;
  for (const node of document.querySelectorAll('[data-ps3]')) node.hidden = !consoleBuild;
  buttonState('key', target);
  if (consoleBuild) return networkStudy();
  key = target;
  db = LEDGER.targets[key];
  const {matches, size} = totals[key];
  const pct = (n, total) => (100 * n / total).toFixed(5) + '%';
  set('version', db.program + '  ·  ' + db.arch.toUpperCase());
  set('matches', num(matches));
  set('candidateCount', '/ ' + num(db.count));
  set('bytes', num(size));
  set('candidateBytes', '/ ' + num(db.size));
  set('rate', pct(matches, db.count) + ' of candidates');
  set('byteRate', pct(size, db.size) + ' of candidate bytes');
  set('tracked', num(db.tracked.length));
  set('open', '· ' + num(db.tracked.length - matches) + ' open');
  set('outcome', num(db.notes.length) + ' entries classified');
  set('date', formatDate(LEDGER.asOf));
  set('linker', 'PE linker ' + db.linker + ' · ' + (key === 'original' ? 'Primary' : 'Comparison'));
  scope();

  const names = new Map(db.tracked.map(t => [Number(t.rva), t]));
  const notes = new Map(db.notes.map(t => [t.rva, t]));
  const make = ([rva, size, status = 'unclaimed']) => {
    const t = names.get(rva);
    return {size, status, ...t, rva, note: notes.get(rva)};
  };
  active = db.candidates.map(make).concat(db.excluded.map(make));
  tracked = active.filter(t => t.source);
  classified = active.filter(t => t.note);
  $('sector').replaceChildren(new Option('All sectors', ''));
  db.bins.forEach((_, i) => $('sector').add(new Option('Sector ' + (i + 1), i)));
  bySize = false;
  reset('tracked');
}

function reset(view = show, sector = -1) {
  show = view;
  page = 0;
  bin = sector;
  for (const id of ['q', 'state', 'system']) $(id).value = '';
  $('sector').value = bin < 0 ? '' : String(bin);
  ring();
  update();
}

function explanation(t) {
  switch (t.result || t.status) {
    case 'exact': return 'Every byte of the compiled function matches the reference span.';
    case 'different': return 'Equal lengths. ' + num(t.differences) + ' byte positions differ. First difference at offset +' + hex(t.first) + '.';
    case 'length': return 'The compiler produced ' + num(t.compiled) + ' bytes. First difference at offset +' + hex(t.first) + '.';
    case 'relocations': return 'A relocation needs a verified target before comparison.';
    case 'review': return 'Boundary under review. Excluded from progress.';
    case 'invalid': return 'Rejected as an independent function boundary. Retained for audit only.';
    case 'split': return 'Only the main chunk is listed. This fragmented function is excluded.';
    case 'lib': return 'Identified as library code and excluded from progress.';
    case 'thunk': return 'Forwarding stub. Excluded from progress.';
    case 'outside': return 'Outside the primary code section. Excluded from progress.';
    default: return 'Provisional candidate. Verify the start and end before writing code.';
  }
}

function makeRow(t) {
  const b = el('button', '', 'row');
  const va = hex(Number(db.base) + t.rva);
  const title = el('span', t.label || t.note?.owner || labels[t.status]);
  const info = el('div', '', 'extra');
  const sign = el('span', '+', 'sign');
  title.append(el('small', t.symbol || 'RVA ' + hex(t.rva)));
  const system = t.note ? LEDGER.systems[t.note.system] : '—';
  b.append(el('code', va), title, el('span', system, 'group'), el('span', num(t.size), 'size'),
    el('span', labels[t.result || t.status], 'status ' + t.status), sign);
  info.hidden = true;
  info.id = 'entry-' + hex(t.rva);
  b.setAttribute('aria-expanded', 'false');
  b.setAttribute('aria-controls', info.id);
  info.append(el('p', 'RVA ' + hex(t.rva) + '  ·  VA ' + va + '  ·  ' + num(t.size) + ' reference bytes'));
  if (t.vt) info.append(el('p', t.owner + ' · vtable RVA ' + hex(t.vt) + ' · slot ' + t.slot));
  info.append(el('p', explanation(t)));
  if (t.note) {
    const report = ['src/save.cpp', 'src/application.cpp'].includes(t.source)
      ? 'research/save-and-startup.md' : 'research/static-analysis.md';
    info.append(el('p', system + ' · ' + t.note.owner + ' · ' + t.note.confidence + ' confidence'),
      el('p', t.note.evidence), link('Research notes ↗', blob + report));
  }
  if (t.source) {
    info.append(link(t.source + ' ↗', blob + t.source));
  } else if (t.status === 'unclaimed') {
    const subject = 'Study ' + db.label + ' ' + va;
    info.append(link('Propose a study ↗', repo + '/issues/new?template=function.md&title=' + encodeURIComponent(subject)));
  }
  info.append(link('Permanent link', detailsURL(key, t.rva)));
  b.onclick = () => {
    info.hidden = !info.hidden;
    b.setAttribute('aria-expanded', String(!info.hidden));
    sign.textContent = info.hidden ? '+' : '−';
  };
  $('rows').append(b, info);
}

function update() {
  buttonState('show', show);
  const query = $('q').value.trim().toLowerCase();
  const state = $('state').value, system = $('system').value;
  const address = /^(?:(rva|va):\s*)?(0x[0-9a-f]+)$/.exec(query);
  const source = {tracked, classified, all: active}[show];
  const list = source.filter(t => {
    if (state && t.status !== state && t.result !== state) return false;
    if (system && system !== t.note?.system) return false;
    if (bin >= 0 && (excluded.includes(t.status) || binOf(t.rva) !== bin)) return false;
    if (!query) return true;
    const va = Number(db.base) + t.rva;
    if (address) {
      const value = Number(address[2]);
      return (address[1] !== 'va' && t.rva === value) || (address[1] !== 'rva' && va === value);
    }
    return [hex(t.rva), hex(va), t.symbol, t.label, t.source, t.owner, t.note?.owner,
      LEDGER.systems[t.note?.system]].join(' ').toLowerCase().includes(query);
  });
  list.sort((a, b) => bySize ? b.size - a.size || a.rva - b.rva : a.rva - b.rva);
  const last = Math.max(0, Math.ceil(list.length / pageSize) - 1);
  page = Math.min(page, last);
  set('found', num(list.length) + (list.length === 1 ? ' entry' : ' entries') + '  ·  ' + db.arch);
  const help = {tracked: '', classified: 'Selected research leads, including excluded spans',
    all: 'All starts, including excluded spans'};
  set('region', bin < 0 ? help[show] : 'Sector ' + (bin + 1) + ' · ' + num(db.bins[bin]) + ' candidate bytes');
  $('clear').hidden = !(query || state || system || bin >= 0);
  $('rows').replaceChildren();
  list.slice(page * pageSize, (page + 1) * pageSize).forEach(makeRow);
  if (!list.length) $('rows').append(el('p', 'No entries match. Try Inventory or clear the filters.'));
  $('prev').disabled = !page;
  $('next').disabled = page === last;
  set('page', num(page + 1) + ' / ' + num(last + 1));
  set('sort', bySize ? 'Sort by address ↑' : 'Sort by size ↓');
}

for (const b of document.querySelectorAll('[data-archive]')) b.onclick = () => archiveDial(b.dataset.archive);
for (const b of document.querySelectorAll('[data-key]')) b.onclick = () => {
  edition(b.dataset.key);
  // Local file URLs have stricter history rules. Keep offline switching independent.
  if (location.protocol !== 'file:') history.replaceState(null, '', '?target=' + b.dataset.key);
};
for (const b of document.querySelectorAll('[data-show]')) b.onclick = () => reset(b.dataset.show);
$('q').oninput = () => { page = 0; update(); };
$('state').onchange = () => {
  const state = $('state').value;
  if (state === 'unclaimed' || excluded.includes(state)) show = 'all';
  if (excluded.includes(state)) {
    $('sector').value = '';
    bin = -1;
    ring();
  }
  page = 0;
  update();
};
$('system').onchange = () => {
  if ($('system').value && show === 'tracked') show = 'classified';
  page = 0;
  update();
};
$('sector').onchange = () => {
  const value = $('sector').value;
  bin = value === '' ? -1 : Number(value);
  if (bin >= 0) {
    show = 'all';
    if (excluded.includes($('state').value)) $('state').value = '';
  }
  page = 0;
  ring();
  update();
};
$('sort').onclick = () => { bySize = !bySize; page = 0; update(); };
$('clear').onclick = () => reset();
for (const [id, delta] of [['prev', -1], ['next', 1]]) {
  $(id).onclick = () => {
    page += delta;
    update();
    $('functions').scrollIntoView();
  };
}
comparison();
const params = new URLSearchParams(location.search);
const initial = params.get('target');
const isNetwork = initial === 'network-test' || initial === LEDGER.networkTest.target;
edition(isNetwork ? 'network-test' : editions.includes(initial) ? initial : 'original');
if (!isNetwork && Object.hasOwn(LEDGER.systems, params.get('system'))) {
  show = 'classified';
  $('system').value = params.get('system');
  update();
}
if (!isNetwork && /^0x[0-9a-f]+$/i.test(params.get('rva'))) {
  const rva = Number(params.get('rva'));
  reset('all');
  $('q').value = 'rva:' + hex(rva);
  update();
  const detail = $('entry-' + hex(rva));
  if (detail) detail.previousElementSibling.click();
}
