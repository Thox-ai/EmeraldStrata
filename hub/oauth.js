// "Sign in with Hugging Face" for a page without a server: OAuth with PKCE.
// Copyright (c) 2026 THOX.ai LLC. RustingStrata License 1.0.

const HUB = 'https://huggingface.co', SESSION = 'es.session', FLOW = 'es.flow';
const IDENTITY = 'openid profile', CONVERT = 'contribute-repos jobs';
const b64 = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const random = (n) => b64(crypto.getRandomValues(new Uint8Array(n)));
const read = (k) => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } };
const write = (k, v) => { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
const here = () => location.origin + location.pathname;
const clientId = () => window.huggingface?.variables?.OAUTH_CLIENT_ID;

export const canSignIn = () => Boolean(clientId());
export function session() {
  const s = read(SESSION);
  if (s && s.until > Date.now() + 60_000) return s;
  if (s) write(SESSION, null);
  return null;
}
export const signOut = () => write(SESSION, null);

// Hugging Face shows Spaces in a frame. Its sign-in page refuses frames, and
// Safari gives a framed page storage of its own, so the whole sign-in runs in a tab.
export const inFrame = () => window.top !== window.self;
export function ownTab(id) {
  if (!window.open(`${here()}#${id ? `convert=${encodeURIComponent(id)}` : 'signin'}`, '_blank')) throw new Error('Your browser blocked the new tab. Allow pop-ups for this page and try again.');
}
export const wantsSignIn = () => !inFrame() && canSignIn() && /^#(signin$|convert=)/.test(location.hash);
export function wanted() {
  const m = /^#convert=([\w.%-]+)$/.exec(location.hash), id = m ? decodeURIComponent(m[1]) : '';
  return /^[\w.-]+\/[\w.-]+$/.test(id) ? id : null;
}

// Go to the sign-in page. `carry` comes back from finishSignIn; `carry.open` is the model to convert, if any.
// Hugging Face does not show its consent page again for permissions it has already asked about, so someone
// who left them unticked could never tick them. Signing in asks only who you are; converting asks for the rest.
export async function signIn(carry) {
  const known = session()?.user, scope = !carry?.open ? IDENTITY : known ? CONVERT : `${IDENTITY} ${CONVERT}`;
  const verifier = random(48), state = random(24);
  if (!write(FLOW, { verifier, state, carry, user: known, at: Date.now() })) throw new Error('Your browser blocks storage for this page, so signing in cannot work. Turn off private browsing for it, or try another browser.');
  const challenge = b64(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))));
  const url = `${HUB}/oauth/authorize?` + new URLSearchParams({
    client_id: clientId(), redirect_uri: here(), response_type: 'code', scope,
    state, code_challenge: challenge, code_challenge_method: 'S256',
  });
  location.assign(url);
}

// After the sign-in page sends the person back. Null if this is a plain visit.
export async function finishSignIn() {
  const p = new URLSearchParams(location.search), code = p.get('code'), state = p.get('state');
  if (!code && !p.get('error')) return null;
  const flow = read(FLOW);
  write(FLOW, null);
  history.replaceState(null, '', here());
  if (p.get('error')) throw new Error('The sign-in was cancelled.');
  if (!flow || flow.state !== state || Date.now() - flow.at > 15 * 60_000) throw new Error('The sign-in expired. Please try again.');
  const r = await fetch(`${HUB}/oauth/token`, {
    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({ grant_type: 'authorization_code', client_id: clientId(), code, redirect_uri: here(), code_verifier: flow.verifier }),
  });
  if (!r.ok) throw new Error(`Hugging Face refused the sign-in (${r.status}).`);
  const t = await r.json();
  // People can approve without ticking the permissions. They are signed in all the same, and asked again when they convert.
  const granted = t.scope?.split(' '), can = !granted || CONVERT.split(' ').every((x) => granted.includes(x));
  const u = await fetch(`${HUB}/oauth/userinfo`, { headers: { Authorization: `Bearer ${t.access_token}` } });
  const user = (u.ok && (await u.json()).preferred_username) || flow.user; // Without `profile` the answer may leave the name out.
  if (!user) throw new Error('Hugging Face did not say who signed in.');
  write(SESSION, { token: t.access_token, user, can, until: Date.now() + t.expires_in * 1000 });
  return { carry: flow.carry };
}
