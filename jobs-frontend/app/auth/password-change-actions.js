"use server";

import { redirect } from 'next/navigation';
import { api, getToken } from '../../lib/auth';

const raw = (form, key) => String(form.get(key) ?? '');
const LOGIN = '/login?next=%2Faccount%2Fpassword';

function firstErrors(data) {
  const out = {};
  for (const [field, messages] of Object.entries(data?.errors ?? {})) {
    out[field] = Array.isArray(messages) ? messages[0] : String(messages);
  }
  return out;
}

/** Step 1: check the passwords and email a code. Nothing is changed yet. */
export async function requestPasswordChangeAction(_prev, formData) {
  const token = await getToken();
  if (!token) redirect(LOGIN);

  const res = await api('/auth/password/change/request', {
    method: 'POST',
    token,
    body: {
      current_password: raw(formData, 'current_password'),
      password: raw(formData, 'password'),
      password_confirmation: raw(formData, 'password_confirmation'),
    },
  });

  if (res.status === 401) redirect(LOGIN);
  if (!res.ok) {
    const errors = firstErrors(res.data);
    let error = '';
    if (!Object.keys(errors).length) {
      error = res.status === 0
        ? 'We could not reach the server. Please try again in a moment.'
        : res.data?.message || 'Something went wrong. Please try again.';
    }
    return { errors, error, success: '', values: {} };
  }

  return { errors: {}, error: '', success: 'code-sent', sentAt: Date.now(), values: {} };
}

/** Step 2: check the emailed code. Three wrong codes cancel the whole change. */
export async function verifyPasswordChangeAction(_prev, formData) {
  const token = await getToken();
  if (!token) redirect(LOGIN);

  const code = raw(formData, 'code').replace(/\D/g, '').slice(0, 6);
  if (code.length !== 6) {
    return { status: 'wrong', error: 'Enter the 6-digit code from the email.', attemptsLeft: _prev?.attemptsLeft ?? 3 };
  }

  const res = await api('/auth/password/change/verify', { method: 'POST', token, body: { code } });
  if (res.status === 401) redirect(LOGIN);

  if (res.ok) return { status: 'done', error: '', attemptsLeft: 0 };

  const status = res.data?.status;
  if (status === 'locked') return { status: 'locked', error: res.data.message, attemptsLeft: 0 };
  if (status === 'expired' || res.status === 410) {
    return { status: 'expired', error: res.data?.message || 'The code expired.', attemptsLeft: 0 };
  }
  if (status === 'wrong') {
    return { status: 'wrong', error: res.data.message, attemptsLeft: Number(res.data.attempts_left ?? 0) };
  }
  return {
    status: 'wrong',
    error: res.status === 429 ? 'Too many requests. Wait a moment and try again.' : 'Something went wrong. Please try again.',
    attemptsLeft: _prev?.attemptsLeft ?? 3,
  };
}
