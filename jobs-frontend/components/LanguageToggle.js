"use client";

import { useTransition } from 'react';
import { useRouter } from 'next/navigation';
import { useLocale } from '../lib/i18n/client';

export default function LanguageToggle() {
  const { locale } = useLocale();
  const router = useRouter();
  const [pending, start] = useTransition();
  const next = locale === 'ar' ? 'en' : 'ar';
  const label = next === 'ar' ? 'التبديل إلى العربية' : 'Switch to English';

  function change() {
    document.cookie = `applyra_lang=${next}; path=/; max-age=31536000; samesite=lax`;
    document.documentElement.lang = next;
    document.documentElement.dir = next === 'ar' ? 'rtl' : 'ltr';
    start(() => router.refresh());
  }

  return (
    <button type="button" className="lang-toggle" onClick={change} disabled={pending} lang={next} aria-label={label} title={label}>
      {next === 'ar' ? 'العربية' : 'English'}
    </button>
  );
}
