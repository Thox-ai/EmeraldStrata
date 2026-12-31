// The page: search, check, convert.
// Copyright (c) 2026 THOX.ai LLC. RustingStrata License 1.0.
import { archVerdict, CONVERTS, familyName, judge, PLANNED, readHeader, RUNS, runsIn, VERSION } from './engine.js';
import { canSignIn, finishSignIn, inFrame, ownTab, session, signIn, signOut, wanted, wantsSignIn } from './oauth.js';

const HUB = 'https://huggingface.co', REPO = 'https://github.com/Thox-ai/EmeraldStrata';
const JOB = { url: '{job}', sha: '{jobsha}' }; // The conversion script, pinned to a commit and checked before use.
const $ = (id) => document.getElementById(id);
const ICONS = { search: 0xe155, check: 0xe070, yes: 0xe226, no: 0xe083, next: 0xe073, back: 0xe04c, copy: 0xe0a2, download: 0xe0b6, out: 0xe0bd, login: 0xe111, logout: 0xe112, convert: 0xe149, ask: 0xe411, wait: 0xe10e, lock: 0xe10f, warn: 0xe193, 'book-open': 0xe063, todo: 0xe07a };

// Text only: nothing from Hugging Face is ever parsed as HTML.
const el = (tag, props = {}, ...kids) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.filter((k) => k !== null && k !== undefined));
  return e;
};
const icon = (name, more = '') => { const i = el('i', { className: `ic ${more}`.trim(), textContent: String.fromCharCode(ICONS[name]) }); i.setAttribute('aria-hidden', 'true'); return i; };
const link = (href, ...kids) => el('a', { href, target: '_blank', rel: 'noopener' }, ...kids);
const button = (kind, name, text) => el('button', { type: 'button', className: `btn ${kind}` }, name ? icon(name) : null, el('span', { textContent: text }));
const linkButton = (kind, name, text, href) => { const a = link(href, icon(name), text); a.className = `btn ${kind}`; return a; };
const status = (t) => { $('status').textContent = t; };
const gb = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`);
const count = (n) => new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(n ?? 0);
const path = (s) => s.split('/').map(encodeURIComponent).join('/');
// Weights that the maker released in 4-bit. The converter keeps them as they are.
const native = (m) => ({ mxfp4: 'MXFP4', modelopt: 'NVFP4' })[String(m.config?.quantization_config?.quant_method).toLowerCase()] ?? '';
// Other compressed copies cannot be converted; their originals can.
const packed = (m) => (Boolean(m.config?.quantization_config || m.config?.quantization) && !native(m)) || /mlx|gptq|awq|exl\d|bnb|[-_](fp8|int[48]|[2-8]bit)\b/i.test(m.id);
// The newest families first, then small ones, by their makers or a known converter. Built in, so the page opens ready.
const START = {
  gguf: [['unsloth/Qwen4-35B-A3B-GGUF', 'From 22 GB'], ['unsloth/Qwen3.8-27B-GGUF', 'From 6 GB'], ['openbmb/MiniCPM5-15B-A2.5B-GGUF', '9 GB'], ['unsloth/gemma-4-E2B-it-GGUF', 'From 2.3 GB'], ['unsloth/Qwen3.5-4B-GGUF', '2.7 GB'], ['unsloth/Qwen3.5-0.8B-GGUF', '530 MB, quick to try']],
  source: [['Qwen/Qwen4-35B-A3B', '114 GB'], ['thinkingmachines/Inkling-2-Mini', '20 GB'], ['nvidia/Nemotron-Labs-Cascade-3-30B-A3B', '63 GB'], ['Qwen/Qwen3.8-27B', '56 GB'], ['google/gemma-4-E2B-it', '10 GB'], ['LiquidAI/LFM3-1.7B', '3.5 GB, quick to try']],
};
const SCORES = ['feature-extraction', 'text-ranking', 'sentence-similarity', 'text-classification'];
// Requests go to the engine's own page on Hugging Face, so the account people have there is enough.
const request = (id, arch) => `${HUB}/Thox-ai/EmeraldStrata/discussions/new?${new URLSearchParams({ title: `Model request: ${id}`, description: `Please add this model to EmeraldStrata.\n\nModel: ${HUB}/${id}\nFamily: ${arch ?? 'not listed'}\n\nWhat I would use it for: ` })}`;
let turn = 0; // The newest request wins; older answers are dropped.

async function api(url) {
  const r = await fetch(HUB + url);
  if (r.status === 429) throw new Error('Hugging Face is limiting requests from your network. Wait a minute and try again.');
  if (r.status === 401 || r.status === 404) throw new Error('There is no public model with that name.');
  if (!r.ok) throw new Error(`Hugging Face answered ${r.status}. Try again.`);
  return r.json();
}

// ---------------------------------------------------------------------------
// Search.
// ---------------------------------------------------------------------------

const kind = () => document.querySelector('input[name=kind]:checked').value;
const classOf = (m) => (m.config?.architectures ?? [])[0];

function closeDetail() {
  $('work').classList.remove('open');
  $('detail').replaceChildren();
  for (const b of document.querySelectorAll('.model[aria-current]')) b.removeAttribute('aria-current');
}

function row(id, ok, note) {
  const [owner, name] = id.split('/');
  const b = el('button', { type: 'button', className: 'model' }, icon(ok ? 'yes' : 'no', ok ? 'ok' : 'no'),
    el('span', {}, el('b', { textContent: name ?? owner }), el('small', { textContent: note(owner) })), icon('next'));
  b.onclick = () => { b.setAttribute('aria-current', 'true'); guard(() => open(id, b)); };
  return el('li', {}, b);
}

// What is popular on Hugging Face now, from makers people know, so the list never goes stale.
const MAKERS = new Set(['Qwen', 'meta-models', 'nvidia', 'google', 'openai', 'mistralai', 'microsoft', 'zai-org', 'deepseek-ai', 'moonshotai', 'MiniMaxAI', 'tencent', 'inclusionAI', 'openbmb', 'LiquidAI', 'thinkingmachines', 'ibm-granite', 'allenai', 'HuggingFaceTB', 'Nanbeige', 'ByteDance-Seed', 'baidu', 'stepfun-ai', 'XiaomiMiMo', 'LGAI-EXAONE', 'CohereLabs', 'Thox-ai']);
const TOO_BIG = 950e9 / 2.6;
const homeOf = (m) => runsIn(classOf(m), native(m));
const where = (m) => (homeOf(m) === 'emerald' ? 'Runs in EmeraldStrata' : 'Runs in llama.cpp');
const convertible = (m) => runsIn(classOf(m)) && !m.gated && !packed(m) && !SCORES.includes(m.pipeline_tag);
async function newest() {
  const want = ['config', 'gated', 'pipeline_tag', 'createdAt', 'safetensors', 'cardData', 'trendingScore'].map((x) => `expand[]=${x}`).join('&');
  const lists = await Promise.all(['text-generation', 'image-text-to-text'].map((t) => api(`/api/models?pipeline_tag=${t}&filter=safetensors&sort=trendingScore&direction=-1&limit=100&${want}`)));
  const seen = {}, recent = Date.now() - 200 * 864e5, bytes = (m) => Object.entries(m.safetensors?.parameters ?? {}).reduce((n, [k, v]) => n + v * ({ F64: 8, F32: 4, I32: 4, F16: 2, BF16: 2 }[k] ?? 1), 0);
  return lists.flat().filter((m) => MAKERS.has(m.id.split('/')[0]) && convertible(m) && !/ocr/i.test(m.id) && m.cardData?.license && Date.parse(m.createdAt) > recent && bytes(m) > 0 && bytes(m) < TOO_BIG)
    .sort((a, b) => (b.trendingScore ?? 0) - (a.trendingScore ?? 0))
    .filter((m) => { const o = m.id.split('/')[0]; seen[o] = (seen[o] ?? 0) + 1; return seen[o] <= 2; }) // No maker fills the list.
    .slice(0, 10).map((m) => ({ id: m.id, note: `${where(m)}. ${gb(bytes(m))}, ${new Date(m.createdAt).toLocaleDateString('en', { month: 'short', year: 'numeric' })}` }));
}

const starters = () => START[kind()].map(([id, size]) => row(id, true, (o) => `${size}. By ${o}`));

async function search(q) {
  const my = ++turn, ready = kind() === 'gguf';
  closeDetail();
  $('listname').textContent = q ? 'Results' : 'Good places to start';
  if (!q) {
    status(''); $('results').replaceChildren(...starters());
    // The built-in list shows at once, and gives way to the live one when it arrives.
    if (!ready) newest().then((l) => { if (my === turn && l.length > 5 && !$('work').classList.contains('open')) { $('listname').textContent = 'New and popular'; $('results').replaceChildren(...l.map((m) => row(m.id, true, (o) => `${m.note}. By ${o}`))); } }, () => {});
    return;
  }
  $('results').replaceChildren(...Array.from({ length: 6 }, () => el('li', { className: 'skel' }, el('i'), el('i'))));
  status('Searching');
  const p = new URLSearchParams({ search: q, limit: '30', sort: 'downloads', direction: '-1' });
  p.append('filter', ready ? 'gguf' : 'safetensors');
  for (const x of ['downloads', 'gated', 'pipeline_tag', 'gguf', ...(ready ? [] : ['config'])]) p.append('expand[]', x);
  let list;
  try { list = await api(`/api/models?${p}`); } catch (e) { if (my === turn) $('results').replaceChildren(); throw e; }
  if (my !== turn) return;
  const judged = list.map((m) => {
    const c = classOf(m), arch = ready ? m.gguf?.architecture : CONVERTS[c] ?? (c ? undefined : m.gguf?.architecture), a = archVerdict(arch);
    const scores = SCORES.includes(m.pipeline_tag) || /embed|rerank/i.test(m.id);
    const small = !ready && packed(m), home = ready ? '' : homeOf(m), ok = !scores && !small && (ready ? a.ok : Boolean(home && !m.gated));
    const why = ok ? (ready ? a.name : where(m)) : scores ? 'Scores text, does not write it' : small ? 'Already compressed' : a.ok || home ? 'Asks for permission first' : arch || c ? `${arch ? a.name : familyName(c)} ${ready ? 'does not run' : 'cannot be converted'} yet` : 'Family not listed';
    return { m, ok, why };
  });
  judged.sort((a, b) => b.ok - a.ok);
  const good = judged.filter((x) => x.ok).length;
  status(!list.length ? 'No models match. Try fewer words.' : !good ? (ready ? 'None of these run yet' : 'None of these can be converted yet') : `${good} of ${list.length} ${ready ? 'look ready to run' : 'can be converted'}`);
  const rows = judged.map(({ m, ok, why }) => row(m.id, ok, (o) => `${why}. By ${o}, ${count(m.downloads)} downloads`));
  // Never leave people at a dead end: offer models that do run.
  if (!good) rows.splice(4, 0, el('li', { className: 'sep', textContent: ready ? 'These run today' : 'These convert today' }), ...starters().slice(0, 4), el('li', { className: 'sep', textContent: rows.length > 4 ? 'More matches' : 'Or try another name' }));
  $('results').replaceChildren(...rows);
}

// ---------------------------------------------------------------------------
// One model.
// ---------------------------------------------------------------------------

const verdict = (tone, name, title, text) => el('div', { className: `verdict ${tone}` }, icon(name), el('div', {}, el('strong', { textContent: title }), text ? el('p', { textContent: text }) : null));
const waiting = (text) => verdict('wait', 'wait', text);
const facts = (rows) => el('dl', { className: 'facts' }, ...rows.map(([k, v]) => el('div', {}, el('dt', { textContent: k }), el('dd', { textContent: v }))));

async function open(id, from) {
  const my = ++turn, box = $('detail');
  for (const b of document.querySelectorAll('.model[aria-current]')) if (b !== from) b.removeAttribute('aria-current');
  $('work').classList.add('open');
  const back = button('ghost back', 'back', 'All results');
  back.onclick = () => { turn += 1; closeDetail(); (from ?? $('q')).focus(); };
  const [owner, name] = id.split('/');
  const head = el('h2', { className: 'who' }, el('small', { textContent: owner }), link(`${HUB}/${path(id)}`, name ?? owner));
  const body = el('div', { className: 'sheet' }, back, head);
  const show = (...kids) => body.replaceChildren(back, head, ...kids);
  show(waiting('Reading the model page'));
  box.replaceChildren(body);
  box.focus({ preventScroll: true });
  if (matchMedia('(max-width: 899px)').matches) $('work').scrollIntoView({ block: 'start' });
  let m;
  try { m = await api(`/api/models/${path(id)}?blobs=true`); } catch (e) { if (my === turn) show(verdict('not', 'warn', 'Could not read it', said(e))); return; }
  if (my !== turn) return;
  const family = m.gguf?.architecture ? archVerdict(m.gguf.architecture) : { ok: Boolean(runsIn(classOf(m))), name: familyName(classOf(m)) };
  if (m.gated && !family.ok) return show(...notYet(id, `EmeraldStrata does not run ${family.name} models yet.`, family.name));
  if (m.gated) return show(verdict('not', 'lock', 'Ask for access first', 'The owner wants people to accept terms before they download this model, so this page cannot read it.'),
    el('p', {}, 'Accept them on the model page and download the file. This tells you whether it runs:'), codeBlock('./emeraldstrata info FILE.gguf'), el('p', { className: 'acts' }, linkButton('secondary', 'out', 'Open the model page', `${HUB}/${path(id)}`)));
  const files = (m.siblings ?? []).filter((f) => f.rfilename.toLowerCase().endsWith('.gguf') && !/mmproj|imatrix|(^|\/)(mtp|dflash)-/i.test(f.rfilename));
  if (files.length) return ggufView(show, m, files);
  if ((m.siblings ?? []).some((f) => f.rfilename.endsWith('.safetensors'))) return convertView(show, m);
  return show(verdict('not', 'no', 'Nothing to check', 'This page has no GGUF file and no safetensors weights.'));
}

const notYet = (id, why, arch) => [verdict('not', 'no', 'Not yet', why), el('p', { className: 'hint', textContent: 'Each family needs its own code in the engine. Other GGUF apps, such as llama.cpp, may run it already. Ask for it here, and we can see which families people want most.' }),
  el('p', { className: 'acts' }, linkButton('secondary', 'ask', 'Request this model', request(id, arch)), linkButton('secondary', 'book-open', 'Add it yourself', `${REPO}/blob/main/docs/ADD_A_MODEL.md`))];

function codeBlock(text) {
  const copy = button('ghost', 'copy', 'Copy'), word = copy.lastChild;
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(text); word.textContent = 'Copied'; }
    catch { getSelection().selectAllChildren(copy.previousSibling); word.textContent = 'Selected'; }
    setTimeout(() => { word.textContent = 'Copy'; }, 2000);
  };
  return el('div', { className: 'code' }, el('pre', {}, el('code', { textContent: text })), copy);
}

function ggufView(show, m, files) {
  // A model in several files is one choice, with the sizes added up.
  const part = /-\d{5}-of-(\d{5}\.gguf)$/i, whole = (f) => f.rfilename.replace(part, '-$1'), sets = new Map();
  for (const f of files) sets.set(whole(f), [...(sets.get(whole(f)) ?? []), f]);
  const usable = [...sets.values()].map((l) => l.sort((a, b) => (a.rfilename < b.rfilename ? -1 : 1))).map((l) => ({ rfilename: l[0].rfilename, size: l.reduce((n, f) => n + (f.size ?? 0), 0), parts: l.map((f) => f.rfilename) })).sort((a, b) => a.size - b.size);
  const start = usable.find((f) => /q4_k_m/i.test(f.rfilename)) ?? usable[0];
  // The size goes first, so it stays visible when a phone cuts the name short.
  const pick = el('select', { id: 'file' }, ...usable.map((f) => el('option', { value: f.rfilename, textContent: `${gb(f.size)}, ${f.rfilename.split('/').at(-1).replace(part, '.gguf')}` })));
  pick.value = start.rfilename;
  const top = el('div', { ariaLive: 'polite' }), rest = el('div', { className: 'said' });
  pick.onchange = () => guard(() => check(m.id, usable.find((f) => f.rfilename === pick.value), top, rest));
  show(top, el('div', { className: 'field' }, el('label', { htmlFor: 'file', textContent: usable.length > 1 ? `File, ${usable.length} to choose from` : 'File' }), pick), rest);
  return check(m.id, start, top, rest);
}

const mac = () => /Mac|iPhone|iPad/.test(navigator.userAgent);
async function check(id, f, top, rest) {
  const my = ++turn;
  top.replaceChildren(waiting('Reading the file header'));
  rest.replaceChildren();
  const urls = f.parts.map((p) => `${HUB}/${path(id)}/resolve/main/${path(p)}`);
  let h;
  try { const all = await Promise.all(urls.map((u) => readHeader(u))); h = { ...all[0], tensors: all.flatMap((x) => x.tensors), total: all.reduce((n, x) => n + x.total, 0) }; } catch (e) { if (my === turn) top.replaceChildren(verdict('not', 'warn', 'Could not read it', said(e))); return; }
  if (my !== turn) return;
  const j = judge(h), want = Number(h.meta['split.count'] ?? 1);
  if (want > f.parts.length) { j.ok = false; j.reasons.push(`This model is in ${want} files, and this page has ${f.parts.length} of them.`); }
  if (!j.ok) { const [v, ...more] = notYet(id, j.reasons.join(' '), j.arch); top.replaceChildren(v); rest.replaceChildren(...more); return; }
  const kinds = Object.entries(j.types).sort((a, b) => b[1] - a[1]).map(([t]) => t).filter((t) => t !== 'F32' || Object.keys(j.types).length === 1);
  const names = f.parts.map((p) => p.split('/').at(-1)), name = names[0];
  top.replaceChildren(verdict('yes', 'yes', 'Yes, it runs', j.fast ? 'On your computer’s processor, with the fast path.' : `On your computer’s processor, but slowly: there is no fast path for ${j.slow.join(', ')} yet.`));
  const get = el('div', { className: 'said' });
  const os = el('fieldset', { className: 'seg os' }, el('legend', { className: 'sr', textContent: 'Your computer' }), ...[['macos-arm64', 'Mac'], ['linux-x86_64', 'Linux']].map(([v, t]) => {
    const r = el('input', { type: 'radio', name: 'os', value: v, checked: (v === 'macos-arm64') === mac() });
    r.onchange = () => fill(v);
    return el('label', {}, r, el('span', { textContent: t }));
  }));
  const fill = (v) => { const n = `emeraldstrata-${VERSION}-${v}`; get.replaceChildren(codeBlock(`curl -LO ${REPO}/releases/download/v${VERSION}/${n}.tar.gz\ntar xzf ${n}.tar.gz\ncd ${n}`), el('p', { className: 'hint', textContent: v === 'macos-arm64' ? 'For Apple silicon with macOS 15 or later.' : 'For x86-64 with AVX2 and glibc 2.34 or later.' })); };
  fill(mac() ? 'macos-arm64' : 'linux-x86_64');
  rest.replaceChildren(facts([['Family', j.name], ['Download', gb(h.total)], ['Free memory', `${gb(h.total)} for full speed`], ['Weight formats', kinds.length > 3 ? `${kinds.slice(0, 3).join(', ')} and ${kinds.length - 3} more` : kinds.join(', ')]]),
    el('h3', { textContent: 'Run it on your computer' }),
    el('ol', { className: 'steps' },
      el('li', {}, el('span', { textContent: 'Get EmeraldStrata' }), os, get),
      el('li', {}, el('span', { textContent: urls.length > 1 ? `Get the model, ${urls.length} files` : 'Get the model' }), codeBlock(urls.map((u, i) => `curl -L -o ${quote(names[i])} ${quote(u)}`).join('\n'))),
      el('li', {}, el('span', { textContent: 'Ask it something' }), codeBlock(`./emeraldstrata generate --model ${quote(name)} --chat${j.fast ? ' --fast-cpu' : ''} -n 400 --prompt "Name the planets in order from the Sun."`))));
}
const quote = (s) => (/^[\w./:@%+=-]+$/.test(s) && !s.startsWith('-') ? s : `'${s.replace(/'/g, "'\\''")}'`);

// ---------------------------------------------------------------------------
// Conversion, as a job on the person's own account.
// ---------------------------------------------------------------------------

const SIZES = [['Q4_K_M', 'Smallest, best for most', 0.31], ['Q5_K_M', 'A little more accurate', 0.36], ['Q6_K', 'Close to the original', 0.42], ['Q8_0', 'Closest to the original', 0.54]];

function convertView(show, m) {
  const c = classOf(m), home = homeOf(m);
  if (!home) return show(...notYet(m.id, `Neither EmeraldStrata nor llama.cpp takes ${familyName(c)} models yet.`, c));
  const bytes = (m.siblings ?? []).filter((f) => f.rfilename.endsWith('.safetensors')).reduce((s, f) => s + (f.size ?? 0), 0);
  const license = m.cardData?.license, big = bytes * 2.6 > 45e9, flavor = big ? 'cpu-xl' : 'cpu-upgrade';
  const stop = SCORES.includes(m.pipeline_tag) ? 'It scores or indexes text instead of writing it, and EmeraldStrata only writes text.'
    : packed(m) ? 'These weights are already compressed. Pick the original model instead.'
    : !license ? 'The model page names no license, so a copy cannot be published.' : bytes * 2.6 > 950e9 ? 'The model is too large for this converter.' : '';
  if (stop) return show(verdict('not', 'no', 'Can’t convert it here', stop));
  const others = `${HUB}/models?${new URLSearchParams({ other: `base_model:quantized:${m.id}` })}`;
  const intro = [verdict('yes', 'convert', home === 'emerald' ? 'Yes, after converting' : 'Yes, for llama.cpp', home === 'emerald' ? `EmeraldStrata runs ${familyName(c)}. This page has only the original weights.` : `You can convert it to GGUF for llama.cpp and apps built on it. EmeraldStrata does not run ${familyName(c)} yet.`),
    el('p', { className: 'hint' }, 'Someone may have done it already. ', link(others, 'See converted copies'), '.')];
  const s = session(), price = big ? '$1.00' : '$0.03';
  const terms = facts([['Original', gb(bytes)], ['After, in 4-bit', `About ${gb(bytes * (native(m) ? 1 : 0.31))}`], ['Hugging Face charges', `About ${price} an hour`], ['Tested in', home === 'emerald' ? 'EmeraldStrata' : 'llama.cpp'], ['License', license]]);
  // A person can be signed in without having allowed jobs and new repositories yet.
  if (!s || s.can === false) {
    const go = button('primary', 'login', s ? 'Allow and convert' : 'Sign in and convert'), note = el('p', { role: 'status', className: 'hint', textContent: 'On the next page, tick both permissions: create repositories, and run jobs. Your organizations are not needed. This page cannot open your other repositories.' });
    go.onclick = () => startSignIn(m.id, go, note);
    return show(...intro, terms, el('p', { className: 'acts one' }, go), note);
  }
  const size = el('select', { id: 'size' }, ...(native(m) ? [[native(m), 'As released, in 4-bit', 1]] : SIZES).map(([v, t, r]) => el('option', { value: v, textContent: `${t}, about ${gb(bytes * r)} (${v})` })));
  const base = m.id.split('/')[1].replace(/[^\w.-]/g, '-').slice(0, 70);
  const name = el('input', { id: 'name', className: 'text', type: 'text', value: `${base}-${home === 'emerald' ? 'EmeraldStrata-' : ''}GGUF`, maxLength: 96, spellcheck: false, autocapitalize: 'off' });
  const open_ = el('input', { type: 'checkbox' });
  const options = el('details', {}, el('summary', { textContent: 'Options' }), el('div', { className: 'opts' },
    el('div', { className: 'field' }, el('label', { htmlFor: 'size', textContent: 'Size' }), size),
    el('div', { className: 'field' }, el('label', { htmlFor: 'name', textContent: 'New model name' }), name, el('small', { textContent: `Published under ${s.user}` })),
    el('label', { className: 'check' }, open_, el('span', { textContent: 'Make it public. Otherwise only you can see it, and you can open it later.' }))));
  const go = button('primary', 'convert', 'Convert now'), out = el('div', { role: 'status', className: 'said' });
  const wrong = (t, at) => { out.replaceChildren(el('p', { className: 'bad', textContent: t })); if (at) { options.open = true; at.focus(); } };
  go.onclick = async () => {
    const repo = name.value.trim();
    if (!/^[A-Za-z0-9][\w.-]{0,95}$/.test(repo) || /\.\.|--/.test(repo)) return wrong('Use letters, digits, dots, dashes and underscores for the name.', name);
    go.disabled = true;
    try { await convert(s, m, { quant: size.value, target: `${s.user}/${repo}`, isPublic: open_.checked, flavor }, out); }
    catch (e) { e.node ? out.replaceChildren(e.node) : wrong(said(e)); go.disabled = false; }
    return undefined;
  };
  return show(...intro, terms, el('p', { className: 'acts one' }, go),
    el('p', { className: 'hint' }, `It runs on your account as ${s.user}, stops by itself after ${big ? 'six hours' : 'two hours'}, and needs some compute credit. By converting, you confirm that the ${license} license on `, link(`${HUB}/${path(m.id)}`, 'the model page'), ' lets you make this copy.'), out, options);
}

// Browsers keep a framed page's storage apart, so signing in happens in a tab of its own.
async function startSignIn(id, go, note) {
  const tell = (t, bad) => { if (note) { note.textContent = t; note.className = bad ? 'bad' : 'hint'; } else status(t); };
  if (!canSignIn()) { tell('Signing in works only on Hugging Face.', true); return; }
  go.disabled = true;
  try { if (inFrame()) { ownTab(id); tell('Carry on in the new tab.'); go.disabled = false; } else await signIn({ open: id }); }
  catch (e) { tell(e.message, true); go.disabled = false; }
}

// The script is the one in our repository, and nothing else: its checksum has to match.
async function jobScript() {
  const r = await fetch(JOB.url);
  if (!r.ok) throw new Error('The converter could not be loaded. Nothing was started.');
  const bytes = await r.arrayBuffer(), sum = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  if ([...sum].map((b) => b.toString(16).padStart(2, '0')).join('') !== JOB.sha) throw new Error('The converter did not match its checksum. Nothing was started.');
  return new TextDecoder().decode(bytes);
}

async function convert(s, m, o, out) {
  out.replaceChildren(waiting('Starting the job'));
  const script = await jobScript();
  const auth = { Authorization: `Bearer ${s.token}`, 'Content-Type': 'application/json' };
  const r = await fetch(`${HUB}/api/jobs/${encodeURIComponent(s.user)}`, {
    method: 'POST', headers: auth, body: JSON.stringify({
      dockerImage: 'python:3.12', command: ['python', '-c', script], arguments: [], flavor: o.flavor, timeoutSeconds: o.flavor === 'cpu-xl' ? 21600 : 7200,
      environment: { SOURCE: m.id, REVISION: m.sha, QUANT: SIZES.some(([v]) => v === o.quant) ? o.quant : 'Q4_K_M', TARGET: o.target, PRIVATE: o.isPublic ? '0' : '1' }, secrets: { HF_TOKEN: s.token },
      labels: { name: 'emeraldstrata-convert' },
    }),
  });
  if (r.status === 402) throw Object.assign(new Error('no credit'), { node: el('div', { className: 'said' }, verdict('not', 'warn', 'Add credit first', 'Your Hugging Face account has no compute credit. Nothing was started.'), el('p', { className: 'acts' }, linkButton('secondary', 'out', 'Open billing', `${HUB}/settings/billing`))) });
  if (r.status === 401) { signOut(); showAccount(); throw new Error('Your sign-in has expired. Sign in again.'); }
  if (r.status === 403) { signOut(); showAccount(); throw new Error('Hugging Face did not allow it. Sign in again and tick both permissions.'); }
  if (!r.ok) throw new Error(`Hugging Face did not start the job (${r.status}). Nothing was changed.`);
  await follow(s, (await r.json()).id, o, out, auth);
}

const STEPS = ['Check the model', 'Download it', 'Convert it', 'Run it', 'Publish it'];

async function follow(s, id, o, out, auth) {
  const page = `${HUB}/jobs/${encodeURIComponent(s.user)}/${encodeURIComponent(id)}`;
  const items = STEPS.map((t) => el('li', {}, icon('todo'), el('span', { textContent: t })));
  const mark = (i, c) => { items[i].className = c; items[i].firstChild.replaceWith(icon(c === 'done' ? 'yes' : c === 'now' ? 'wait' : 'todo')); };
  const top = el('div', {}, verdict('wait', 'wait', 'Waiting for a machine', 'You can close this page. The job goes on.'));
  out.replaceChildren(top, el('ol', { className: 'job' }, ...items), el('p', { className: 'acts' }, linkButton('secondary', 'out', 'Open the job', page)));
  const url = `${HUB}/api/jobs/${encodeURIComponent(s.user)}/${encodeURIComponent(id)}`;
  let result = '', at = -1, ran = 'EmeraldStrata';
  const line = (t) => {
    const n = /^STEP (\d)\/5/.exec(t);
    if (n && Number(n[1]) - 1 > at) { at = Number(n[1]) - 1; if (at === 0) top.replaceChildren(verdict('wait', 'wait', 'Converting', 'You can close this page. The job goes on.')); items.forEach((_, i) => mark(i, i < at ? 'done' : i === at ? 'now' : '')); }
    if (t.startsWith('NOTE EmeraldStrata does not run')) ran = 'llama.cpp';
    if (t.startsWith('RESULT ')) result = t.slice(7);
  };
  for (;;) {
    let stage = '';
    try {
      const st = await fetch(url, { headers: auth });
      if (st.status === 401) { top.replaceChildren(verdict('not', 'warn', 'Your sign-in ended', 'The job goes on. Follow it on its own page.')); return; }
      if (st.ok) stage = (await st.json()).status?.stage ?? '';
      if (stage && stage !== 'SCHEDULING') await readLog(`${url}/logs`, auth, line, stage === 'RUNNING' ? 8000 : 15000);
    } catch { /* A lost connection: the next round tries again. */ }
    if (result || ['COMPLETED', 'ERROR', 'CANCELED', 'DELETED'].includes(stage)) break;
    await new Promise((ok) => setTimeout(ok, 5000));
  }
  if (result.startsWith('published')) {
    items.forEach((_, i) => mark(i, 'done'));
    top.replaceChildren(verdict('yes', 'yes', 'Published', `It ran in ${ran}, and ${o.isPublic ? 'anyone' : 'only you'} can see it.`));
    out.lastChild.prepend(linkButton('primary', 'out', 'Open your model', `${HUB}/${path(o.target)}`));
  } else {
    if (at >= 0) mark(at, '');
    top.replaceChildren(verdict('not', 'warn', 'The job stopped', result ? `${result.replace(/^failed: /, '').replace(/^./, (c) => c.toUpperCase())}.` : 'Its log has the reason.'));
  }
}

// The log so far, as server-sent events; the stream is cut after `ms`.
async function readLog(url, headers, line, ms) {
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), ms);
  try {
    const r = await fetch(url, { headers, signal: stop.signal });
    if (!r.ok || !r.body) return;
    const rd = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = '';
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      const parts = (rest + value).split('\n');
      rest = parts.pop();
      for (const p of parts) if (p.startsWith('data:')) { try { for (const t of String(JSON.parse(p.slice(5)).data ?? '').split('\n')) line(t); } catch { /* Not a log line. */ } }
    }
  } catch (e) { if (e.name !== 'AbortError') throw e; } finally { clearTimeout(timer); }
}

// ---------------------------------------------------------------------------
// Start.
// ---------------------------------------------------------------------------

const said = (e) => (e instanceof TypeError ? 'Hugging Face could not be reached. Check your connection and try again.' : e.message);
async function guard(work) { try { await work(); } catch (e) { status(said(e)); } }

function showAccount() {
  const s = session(), b = $('account');
  b.replaceChildren(icon(s ? 'logout' : 'login'), el('span', { textContent: s ? `Sign out ${s.user}` : 'Sign in' }));
  b.title = s ? `Signed in as ${s.user}` : 'Sign in with Hugging Face';
  b.onclick = () => { if (!s) { startSignIn('', b); return; } signOut(); showAccount(); closeDetail(); status('Signed out'); };
}

$('search').onsubmit = (e) => {
  e.preventDefault();
  const q = $('q').value.trim().replace(/^https?:\/\/(www\.)?(huggingface\.co|hf\.co)\//, '').replace(/\/(tree|blob|resolve)\/.*$/, '').replace(/[?#].*$/, '').replace(/\/$/, '');
  $('q').blur();
  // A full name or a link opens that model at once.
  guard(async () => { await search(q); if (/^[\w.-]+\/[\w.-]+$/.test(q)) await open(q); });
};
for (const r of document.querySelectorAll('input[name=kind]')) r.onchange = () => $('search').requestSubmit();
for (const i of document.querySelectorAll('[data-i]')) i.replaceWith(icon(i.dataset.i));
$('runs').append(...[...new Set(Object.values(RUNS))].map((t) => el('li', {}, icon('check'), t)));
$('planned').append(...[...new Set(Object.values(PLANNED))].map((t) => el('li', { textContent: t })));

guard(async () => {
  let back = null, wrong = null;
  try { back = await finishSignIn(); } catch (e) { wrong = e; }
  showAccount();
  // This tab was opened to sign in, so go straight there.
  if (!back && !wrong && wantsSignIn() && (!session() || (wanted() && session().can === false))) { status('Opening the Hugging Face sign-in'); await signIn({ open: wanted() ?? '' }); return; }
  const id = back?.carry?.open || wanted();
  if (back && !id) document.querySelector('input[value=source]').checked = true;
  if (id) document.querySelector('input[value=source]').checked = true;
  const first = search('').catch((e) => status(said(e)));
  if (id) { await first; await open(id); }
  if (id && session()?.can === false) status('Converting needs both permissions. Choose “Allow and convert” and tick both.');
  if (back && !id) { await first; status(`Signed in as ${session()?.user}. Pick a model to convert.`); }
  if (wrong) { await first; status(wrong.message); }
});
