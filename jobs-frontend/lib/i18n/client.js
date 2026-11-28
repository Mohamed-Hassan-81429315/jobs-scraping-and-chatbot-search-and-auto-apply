"use client";

import { createContext, useContext, useMemo } from 'react';
import { createT } from './translate';

const Ctx = createContext({ locale: 'en', dir: 'ltr', t: (k, v) => createT('en', {})(k, v) });

export function I18nProvider({ locale, messages, children }) {
  const value = useMemo(
    () => ({ locale, dir: locale === 'ar' ? 'rtl' : 'ltr', t: createT(locale, messages) }),
    [locale, messages]
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useLocale = () => useContext(Ctx);
export const useT = () => useContext(Ctx).t;
