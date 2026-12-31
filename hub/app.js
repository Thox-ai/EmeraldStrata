// The page: search, check, convert.
// Copyright (c) 2026 THOX.ai LLC. RustingStrata License 1.0.
import { archVerdict, CONVERTS, judge, readHeader, RUNS } from './engine.js';
import { canSignIn, finishSignIn, session, signIn, signOut } from './oauth.js';

const HUB = 'https://huggingface.co';
const $ = (id) => document.getElementById(id);
// Text only: nothing from Hugging Face is ever parsed as HTML.
const el = (tag, props = {}, ...kids) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.filter((k) => k !== null && k !== undefined));
  return e;
};
const link = (href, text) => el('a', { href, target: '_blank', rel: 'noopener', textContent: text });
const status = (t) => { $('status').textContent = t; };
const gb = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)} GB` : `${Math.max(1, Math.round(n / 1e6))} MB`);
const path = (s) => s.split('/').map(encodeURIComponent).join('/');
let turn = 0; // The newest request wins; older answers are dropped.

async function api(url) {
  const r = await fetch(HUB + url);
  if (r.status === 429) throw new Error('Hugging Face is limiting requests from your network. Wait a minute and try again.');
  if (r.status === 401 || r.status === 404) throw new Error('No such public model.');
  if (!r.ok) throw new Error(`Hugging Face answered ${r.status}. Try again.`);
  return r.json();
}

// ---------------------------------------------------------------------------
// Search.
// ---------------------------------------------------------------------------

const kind = () => document.querySelector('input[name=kind]:checked').value;
const classOf = (m) => (m.config?.architectures ?? [])[0];

async function search(q) {
  const my = ++turn;
  $('detail').hidden = true;
  $('results').replaceChildren();
  status('Searching...');
  const p = new URLSearchParams({ search: q, limit: '30', sort: 'downloads', direction: '-1' });
  const wanted = kind();
  p.append('filter', wanted === 'gguf' ? 'gguf' : 'safetensors');
  for (const x of ['downloads', 'gated', wanted === 'gguf' ? 'gguf' : 'config', ...(wanted === 'gguf' ? [] : ['safetensors'])]) p.append('expand[]', x);
  const list = await api(`/api/models?${p}`);
  if (my !== turn) return;
  status(list.length ? `${list.length === 30 ? 'The 30 most downloaded matches' : `${list.length} match${list.length === 1 ? '' : 'es'}`}. Choose one to check it.` : 'No models match. Try fewer words.');
  const judged = list.map((m) => {
    if (wanted === 'gguf') { const a = archVerdict(m.gguf?.architecture); return { m, ok: a.ok, name: m.gguf?.architecture ? a.name : 'family not listed' }; }
    const c = classOf(m); return { m, ok: Boolean(CONVERTS[c]), name: CONVERTS[c] ? RUNS[CONVERTS[c]] : c ?? 'family not listed' };
  });
  judged.sort((a, b) => b.ok - a.ok);
  $('results').replaceChildren(...judged.map(({ m, ok, name }) => {
    const b = el('button', { type: 'button' }, el('b', { textContent: m.id }),
      el('small', { textContent: `${name} · ${m.downloads.toLocaleString('en')} downloads` }),
      el('span', { className: ok ? 'yes' : 'no', textContent: ok ? (wanted === 'gguf' ? 'Family runs' : 'Can convert') : 'Does not run yet' }));
    b.onclick = () => guard(() => open(m.id));
    return el('li', {}, b);
  }));
}

// ---------------------------------------------------------------------------
// One model.
// ---------------------------------------------------------------------------

async function open(id) {
  const my = ++turn;
  const box = $('detail');
  box.hidden = false;
  box.replaceChildren(el('h2', { textContent: id }), el('p', { textContent: 'Reading the model page...' }));
  box.focus({ preventScroll: true });
  box.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  const m = await api(`/api/models/${path(id)}?blobs=true`);
  if (my !== turn) return;
  const head = [el('h2', {}, link(`${HUB}/${path(id)}`, m.id))];
  const family = m.gguf?.architecture ? archVerdict(m.gguf.architecture) : { ok: Boolean(CONVERTS[classOf(m)]), name: classOf(m) ?? 'This family' };
  if (m.gated && !family.ok) { box.replaceChildren(...head, el('p', { className: 'verdict no', textContent: 'No, not yet' }), el('p', { textContent: `EmeraldStrata does not run ${family.name} models yet.` })); return; }
  if (m.gated) { box.replaceChildren(...head, el('p', { textContent: 'This model asks people to accept its terms first, so this page cannot read it. Accept them on its page, download the file, and run: ./emeraldstrata info FILE.gguf' })); return; }
  const files = (m.siblings ?? []).filter((f) => f.rfilename.toLowerCase().endsWith('.gguf') && !/mmproj|imatrix/i.test(f.rfilename));
  if (files.length) return ggufView(box, head, m, files);
  if ((m.siblings ?? []).some((f) => f.rfilename.endsWith('.safetensors'))) return convertView(box, head, m);
  box.replaceChildren(...head, el('p', { textContent: 'This model has no GGUF file and no safetensors weights, so there is nothing to check or convert.' }));
}

function codeBlock(text) {
  const copy = el('button', { type: 'button', className: 'quiet', textContent: 'Copy' });
  copy.onclick = async () => {
    try { await navigator.clipboard.writeText(text); copy.textContent = 'Copied'; } catch { copy.textContent = 'Select and copy'; }
    setTimeout(() => { copy.textContent = 'Copy'; }, 2000);
  };
  return el('div', { className: 'code' }, el('pre', {}, el('code', { textContent: text })), copy);
}

function ggufView(box, head, m, files) {
  const part = /-(\d{5})-of-(\d{5})\.gguf$/i;
  const usable = files.filter((f) => !part.test(f.rfilename) || part.exec(f.rfilename)[1] === '00001').sort((a, b) => (a.size ?? 0) - (b.size ?? 0));
  const pick = el('select', { id: 'file' }, ...usable.map((f) => el('option', { value: f.rfilename, textContent: `${f.rfilename} (${part.test(f.rfilename) ? 'in parts' : gb(f.size ?? 0)})` })));
  const start = usable.find((f) => /q4_k_m/i.test(f.rfilename)) ?? usable[0];
  pick.value = start.rfilename;
  const out = el('div', { ariaLive: 'polite' });
  pick.onchange = () => guard(() => check(m.id, usable.find((f) => f.rfilename === pick.value), out));
  box.replaceChildren(...head, el('div', { className: 'field' }, el('label', { htmlFor: 'file', textContent: 'File' }), pick), out);
  return check(m.id, start, out);
}

async function check(id, f, out) {
  const my = ++turn;
  out.replaceChildren(el('p', { textContent: 'Reading the file header...' }));
  const url = `${HUB}/${path(id)}/resolve/main/${path(f.rfilename)}`;
  let h;
  try { h = await readHeader(url, (n) => { if (my === turn) out.firstChild.textContent = `Reading the file header... ${gb(n)}`; }); }
  catch (e) { if (my === turn) out.replaceChildren(el('p', { className: 'no', textContent: e instanceof TypeError ? 'The file could not be read. Check your connection and try again.' : e.message })); return; }
  if (my !== turn) return;
  const j = judge(h);
  const kinds = j.types ? Object.entries(j.types).sort((a, b) => b[1] - a[1]).map(([t]) => t).join(', ') : '';
  if (!j.ok) {
    out.replaceChildren(el('p', { className: 'verdict no', textContent: 'No, not yet' }), el('ul', { className: 'reasons' }, ...j.reasons.map((r) => el('li', { textContent: r }))),
      el('p', {}, 'Want it? ', link(`https://github.com/Thox-ai/EmeraldStrata/issues/new?${new URLSearchParams({ template: 'model-request.yml', title: `Model request: ${id}`, model: `${HUB}/${id}`, architecture: j.arch ?? '' })}`, 'Request this model'), '.'));
    return;
  }
  const name = f.rfilename.split('/').at(-1);
  out.replaceChildren(
    el('p', { className: 'verdict yes', textContent: 'Yes, it runs on the CPU' }),
    el('p', { textContent: `${j.name}, weights in ${kinds}. For good speed, have ${gb(h.total)} of memory free.` }),
    ...(j.fast ? [] : [el('p', { textContent: `Leave out --fast-cpu: it has no fast path for ${j.slow.join(', ')} yet, so replies will be slow.` })]),
    el('h3', { textContent: 'Run it' }),
    codeBlock(`curl -L -o ${quote(name)} ${quote(url)}\n./emeraldstrata generate --model ${quote(name)} --chat${j.fast ? ' --fast-cpu' : ''} -n 400 --prompt "Why is the sky blue?"`),
    el('p', {}, 'Need the program? ', link('https://github.com/Thox-ai/EmeraldStrata/blob/main/docs/QUICKSTART.md', 'Install EmeraldStrata'), '.'));
}
const quote = (s) => (/^[\w./:@%+=-]+$/.test(s) && !s.startsWith('-') ? s : `'${s.replace(/'/g, "'\\''")}'`);

// ---------------------------------------------------------------------------
// Conversion, as a job on the person's own account.
// ---------------------------------------------------------------------------

const SIZES = [['Q4_K_M', 'Q4_K_M: smallest, best for most', 0.31], ['Q5_K_M', 'Q5_K_M: a little more accurate', 0.36], ['Q6_K', 'Q6_K: close to the original', 0.42], ['Q8_0', 'Q8_0: closest to the original', 0.54]];

async function convertView(box, head, m) {
  const c = classOf(m), arch = CONVERTS[c];
  if (!arch) {
    box.replaceChildren(...head, el('p', { className: 'verdict no', textContent: 'No, not yet' }),
      el('p', { textContent: `EmeraldStrata does not run ${c ?? 'this kind of model'}, so converting it would not help.` }),
      el('p', {}, link(`https://github.com/Thox-ai/EmeraldStrata/issues/new?${new URLSearchParams({ template: 'model-request.yml', title: `Model request: ${m.id}`, model: `${HUB}/${m.id}`, architecture: c ?? '' })}`, 'Request this model')));
    return;
  }
  const bytes = (m.siblings ?? []).filter((f) => f.rfilename.endsWith('.safetensors')).reduce((s, f) => s + (f.size ?? 0), 0);
  const license = m.cardData?.license;
  const big = bytes * 2.6 > 45e9;
  const flavor = big ? 'cpu-xl' : 'cpu-upgrade';
  const note = [];
  if (['feature-extraction', 'text-ranking', 'sentence-similarity', 'text-classification'].includes(m.pipeline_tag)) note.push('It scores or indexes text instead of writing it, and EmeraldStrata only writes text.');
  if (!license) note.push('The model page names no license, so a copy cannot be published.');
  if (bytes * 2.6 > 950e9) note.push('The model is too large for this converter.');
  if (note.length) { box.replaceChildren(...head, el('p', { className: 'verdict no', textContent: 'This one cannot be converted here' }), ...note.map((t) => el('p', { textContent: t }))); return; }

  const intro = [el('p', { className: 'verdict yes', textContent: `Yes, ${RUNS[arch]} runs` }), el('p', {}, 'This page has only the original weights. ', link(`${HUB}/models?${new URLSearchParams({ other: `base_model:quantized:${m.id}` })}`, 'Someone may already have a GGUF of it'), '. If not, convert it below.')];
  const s = session();
  if (!s) {
    const go = el('button', { type: 'button', textContent: 'Sign in with Hugging Face', disabled: !canSignIn() });
    const said = el('p', { role: 'status', textContent: canSignIn() ? '' : 'Signing in works only on the Hugging Face page of this Space.' });
    go.onclick = async () => { go.disabled = true; try { if (await signIn({ open: m.id }) === 'tab') { said.textContent = 'Continue in the new tab.'; go.disabled = false; } } catch (e) { said.textContent = e.message; go.disabled = false; } };
    box.replaceChildren(...head, ...intro, el('p', { textContent: 'You will be asked for two permissions: to run jobs, and to create repositories and manage the ones made here. Your other repositories stay closed to this page.' }), go, said);
    return;
  }

  const size = el('select', { id: 'size' }, ...SIZES.map(([v, t, r]) => el('option', { value: v, textContent: `${t} (about ${gb(bytes * r)})` })));
  const base = m.id.split('/')[1].replace(/[^\w.-]/g, '-').slice(0, 70);
  const name = el('input', { id: 'name', type: 'text', value: `${base}-EmeraldStrata-GGUF`, maxLength: 96, spellcheck: false });
  const open_ = el('input', { type: 'checkbox', id: 'public' });
  const agree = el('input', { type: 'checkbox', id: 'agree' });
  const go = el('button', { type: 'button', textContent: 'Convert and publish' });
  const said = el('div', { role: 'status' });
  go.onclick = async () => {
    const repo = name.value.trim();
    if (!/^[A-Za-z0-9][\w.-]{0,95}$/.test(repo) || /\.\.|--/.test(repo)) { said.textContent = 'Use letters, digits, dots, dashes and underscores for the name.'; name.focus(); return; }
    if (!agree.checked) { said.textContent = 'Please confirm the license first.'; agree.focus(); return; }
    go.disabled = true;
    try { await convert(s, m, { quant: size.value, target: `${s.user}/${repo}`, isPublic: open_.checked, flavor }, said); }
    catch (e) { said.replaceChildren(e.node ?? e.message); go.disabled = false; }
  };
  box.replaceChildren(...head, ...intro,
    el('div', { className: 'field' }, el('label', { htmlFor: 'size', textContent: 'Size' }), size),
    el('div', { className: 'field' }, el('label', { htmlFor: 'name', textContent: `New model name, under ${s.user}/` }), name),
    el('label', { className: 'check' }, open_, el('span', { textContent: 'Make it public. Otherwise it stays private, and you can open it later on Hugging Face.' })),
    el('label', { className: 'check' }, agree, el('span', {}, `The license is "${license}". I have read `, link(`${HUB}/${path(m.id)}`, 'its terms'), ' and may share a converted copy.')),
    el('p', { textContent: `The job runs on your account and Hugging Face charges it, at ${big ? '$1.00' : '$0.03'} an hour when this was written. Your account needs some credit first. It stops by itself after ${big ? 'six hours' : 'two hours'}.` }), go, said);
}

async function convert(s, m, o, said) {
  said.textContent = 'Starting the job...';
  const script = await (await fetch('job/convert.py')).text();
  const auth = { Authorization: `Bearer ${s.token}`, 'Content-Type': 'application/json' };
  const r = await fetch(`${HUB}/api/jobs/${encodeURIComponent(s.user)}`, {
    method: 'POST', headers: auth, body: JSON.stringify({
      dockerImage: 'python:3.12', command: ['python', '-c', script], arguments: [], flavor: o.flavor, timeoutSeconds: o.flavor === 'cpu-xl' ? 21600 : 7200,
      environment: { SOURCE: m.id, REVISION: m.sha, QUANT: o.quant, TARGET: o.target, PRIVATE: o.isPublic ? '0' : '1' }, secrets: { HF_TOKEN: s.token },
      labels: { name: 'emeraldstrata-convert' },
    }),
  });
  if (r.status === 402) throw Object.assign(new Error('no credit'), { node: el('p', {}, 'Your Hugging Face account has no compute credit. ', link(`${HUB}/settings/billing`, 'Add some'), ', then try again. Nothing was started.') });
  if (r.status === 401) { signOut(); throw new Error('Your sign-in has expired. Sign in again.'); }
  if (!r.ok) throw new Error(`Hugging Face did not start the job (${r.status}). Nothing was changed.`);
  const job = await r.json();
  await follow(s, job.id, o, said, auth);
}

const STEPS = ['Checking the model', 'Downloading', 'Converting', 'Running it in EmeraldStrata', 'Publishing'];

async function follow(s, id, o, said, auth) {
  const page = `${HUB}/jobs/${encodeURIComponent(s.user)}/${encodeURIComponent(id)}`;
  const items = STEPS.map((t) => el('li', { textContent: t }));
  const note = el('p', { textContent: 'Waiting for a machine. You can close this page; the job goes on.' });
  said.replaceChildren(note, el('ol', { className: 'steps' }, ...items), el('p', {}, link(page, 'Job page and full log')));
  const url = `${HUB}/api/jobs/${encodeURIComponent(s.user)}/${encodeURIComponent(id)}`;
  let result = '';
  const line = (t) => {
    const at = /^STEP (\d)\/5/.exec(t);
    if (at) { note.textContent = 'Running. You can close this page; the job goes on.'; items.forEach((li, i) => { li.className = i < at[1] - 1 ? 'done' : i === at[1] - 1 ? 'now' : ''; }); }
    if (t.startsWith('RESULT ')) result = t.slice(7);
  };
  for (;;) {
    let stage = '';
    try {
      const st = await fetch(url, { headers: auth });
      if (st.status === 401) { note.textContent = 'Your sign-in ended, but the job goes on. Follow it on its page.'; return; }
      if (st.ok) stage = (await st.json()).status?.stage ?? '';
      if (stage && stage !== 'SCHEDULING') await readLog(`${url}/logs`, auth, line, stage === 'RUNNING' ? 8000 : 15000);
    } catch { /* A lost connection: the next round tries again. */ }
    if (result || ['COMPLETED', 'ERROR', 'CANCELED', 'DELETED'].includes(stage)) break;
    await new Promise((ok) => setTimeout(ok, 5000));
  }
  if (result.startsWith('published')) {
    items.forEach((li) => { li.className = 'done'; });
    note.replaceChildren('Done. It ran in EmeraldStrata and is ', o.isPublic ? 'public' : 'private', ' at ', link(`${HUB}/${path(o.target)}`, o.target), '.');
  } else {
    note.className = 'no';
    note.textContent = result ? `The job stopped: ${result.replace(/^failed: /, '')}.` : 'The job stopped early. Its log has the reason.';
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

async function guard(work) {
  try { await work(); } catch (e) { status(e instanceof TypeError ? 'Hugging Face could not be reached. Check your connection and try again.' : e.message); }
}

function showAccount() {
  const s = session(), b = $('account');
  b.hidden = !s;
  if (s) { b.textContent = `Sign out ${s.user}`; b.onclick = () => { signOut(); showAccount(); $('detail').hidden = true; status('Signed out.'); }; }
}

$('search').onsubmit = (e) => {
  e.preventDefault();
  const q = $('q').value.trim().replace(/^https?:\/\/huggingface\.co\//, '').replace(/\/(tree|blob|resolve)\/.*$/, '').replace(/\/$/, '');
  if (!q) { status('Type a model name first.'); $('q').focus(); return; }
  guard(() => search(q));
};
for (const r of document.querySelectorAll('input[name=kind]')) r.onchange = () => { if ($('q').value.trim()) $('search').requestSubmit(); };

guard(async () => {
  let back = null;
  try { back = await finishSignIn(); } finally { showAccount(); }
  if (back?.carry?.open) { status(''); await open(back.carry.open); }
});
