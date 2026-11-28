import { cache } from 'react';
import { cookies, headers } from 'next/headers';
import { createT } from './translate';
import ar from './ar';

export const LANG_COOKIE = 'applyra_lang';
export const dirOf = (locale) => (locale === 'ar' ? 'rtl' : 'ltr');

/** Saved choice first, then the browser language, then English. */
export const getLocale = cache(async () => {
  const saved = (await cookies()).get(LANG_COOKIE)?.value;
  if (saved === 'ar' || saved === 'en') return saved;
  const accept = (await headers()).get('accept-language') || '';
  return /^\s*ar\b/i.test(accept) ? 'ar' : 'en';
});

export const getT = cache(async () => createT(await getLocale(), ar));
