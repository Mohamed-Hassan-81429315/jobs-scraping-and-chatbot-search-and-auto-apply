import { api, getToken } from './auth';

/** The signed-in user's full profile (server side), or null. */
async function getAccountProfileRaw() {
  const token = await getToken();
  if (!token) return null;
  const res = await api('/account-profile', { token });
  return res.ok ? res.data?.profile ?? null : null;
}

export { formatDate, initials } from './profile-format';

/* ---- merge in what the user saved on /profile (the profiles table) ---- */
import { api as __api, getToken as __getToken } from './auth';

async function getSharedProfile() {
  const token = await __getToken();
  if (!token) return null;
  const res = await __api('/profile', { token });
  return res && res.ok ? res.data?.profile ?? null : null;
}

function mergeShared(p, shared) {
  const d = shared?.data || {};
  const out = { ...p };
  const used = [];

  for (const [key, label] of [['name', 'name'], ['headline', 'job title'], ['location', 'location'], ['summary', 'about you']]) {
    if (!out[key] && d[key]) { out[key] = d[key]; used.push(label); }
  }
  if ((!out.skills || !out.skills.length) && Array.isArray(d.skills) && d.skills.length) {
    out.skills = d.skills; used.push('skills');
  }
  if (!out.birth_date && d.personal?.birth_date) { out.birth_date = d.personal.birth_date; used.push('birth date'); }
  if (!out.phone) {
    const ph = (d.links || []).find((l) => l.type === 'phone' && l.value);
    if (ph) { out.phone = ph.value; used.push('phone'); }
  }
  if (!out.has_photo && shared?.avatar) { out.shared_avatar = shared.avatar; used.push('photo'); }
  out.from_shared = used;
  return out;
}

export async function getProfile(...args) {
  const base = await getAccountProfileRaw(...args);
  if (!base || typeof base !== 'object') return base;

  let shared = null;
  try { shared = await getSharedProfile(); } catch { shared = null; }
  if (!shared) return base;

  if (base.profile && typeof base.profile === 'object') return { ...base, profile: mergeShared(base.profile, shared) };
  if (base.data?.profile && typeof base.data.profile === 'object') {
    return { ...base, data: { ...base.data, profile: mergeShared(base.data.profile, shared) } };
  }
  return mergeShared(base, shared);
}
