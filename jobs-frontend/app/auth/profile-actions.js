"use server";

import { api, getToken } from '../../lib/auth';

function failure(res) {
  if (res.status === 0) return 'تعذر الاتصال بالخادم. حاول مرة أخرى.';
  if (res.status === 401) return 'انتهت الجلسة. سجّل الدخول مرة أخرى.';
  if (res.status === 429) return 'محاولات كثيرة. انتظر قليلاً ثم أعد المحاولة.';
  return 'تعذر الحفظ. تحقق من البيانات وحاول مرة أخرى.';
}

export async function saveProfileAction(data, isPublic) {
  const token = await getToken();
  if (!token) return { ok: false, error: failure({ status: 401 }) };

  const res = await api('/profile', { method: 'PUT', token, body: { data, is_public: !!isPublic } });
  if (!res.ok) return { ok: false, error: failure(res) };

  const { avatar, ...profile } = res.data.profile; // avatar is large and unchanged here
  return { ok: true, profile };
}

export async function saveAvatarAction(avatar) {
  const token = await getToken();
  if (!token) return { ok: false, error: failure({ status: 401 }) };

  const res = await api('/profile/avatar', { method: 'PUT', token, body: { avatar: avatar || null } });
  if (!res.ok) return { ok: false, error: failure(res) };

  return { ok: true, avatar: res.data.avatar ?? null };
}
