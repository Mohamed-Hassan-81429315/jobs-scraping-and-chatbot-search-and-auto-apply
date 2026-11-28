/** t('English text', { name: value }) -> Arabic when locale is "ar", otherwise the English text. */
export function createT(locale, messages) {
  return function t(key, vars) {
    let s = locale === 'ar' ? (messages[key] ?? key) : key;
    if (vars) s = s.replace(/\{(\w+)\}/g, (m, n) => (n in vars ? String(vars[n]) : m));
    return s;
  };
}
