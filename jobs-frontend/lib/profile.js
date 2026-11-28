// Shared helpers + section schemas for the job-seeker profile (safe on server and client).

export const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);

const nfPlain = new Intl.NumberFormat('ar-EG', { useGrouping: false });
const nfGroup = new Intl.NumberFormat('ar-EG');
export const ar = (n) => (n === null || n === undefined || n === '' ? '' : nfPlain.format(Number(n)));
export const arGroup = (n) => nfGroup.format(Number(n));

export const LIST_KEYS = ['experience', 'education', 'courses', 'certificates', 'projects'];

export const EMPTY = {
  name: '', headline: '', location: '', summary: '',
  personal: {}, links: [],
  experience: [], education: [], courses: [], certificates: [], projects: [],
  interests: [], skills: [],
};

export function normalize(data) {
  const d = data || {};
  const out = { ...EMPTY, ...d, personal: { ...(d.personal || {}) } };
  for (const k of [...LIST_KEYS, 'links', 'skills', 'interests']) out[k] = Array.isArray(out[k]) ? out[k] : [];
  return out;
}

/** Trim strings, turn '' into null, recursively. */
export function clean(v) {
  if (typeof v === 'string') { const t = v.trim(); return t === '' ? null : t; }
  if (Array.isArray(v)) return v.map(clean);
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, clean(x)]));
  return v;
}

export function calcAge(iso) {
  if (!iso) return null;
  const b = new Date(iso);
  if (isNaN(b)) return null;
  const n = new Date();
  let a = n.getFullYear() - b.getFullYear();
  const m = n.getMonth() - b.getMonth();
  if (m < 0 || (m === 0 && n.getDate() < b.getDate())) a--;
  return a >= 0 && a < 120 ? a : null;
}

export function fmtMonth(ym) {
  if (!ym) return '';
  const [y, m] = String(ym).split('-').map(Number);
  if (!y || !m) return '';
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString('ar-EG', { month: 'long', year: 'numeric', timeZone: 'UTC' });
}

const range = (from, to, current) => {
  const f = fmtMonth(from);
  const t = current ? 'حتى الآن' : fmtMonth(to);
  return [f, t].filter(Boolean).join(' - ');
};

/** Add https:// when missing; returns '' for empty. */
export function normalizeUrl(v) {
  const s = String(v || '').trim();
  if (!s) return '';
  return /^https?:\/\//i.test(s) ? s : 'https://' + s.replace(/^\/+/, '');
}

/** Only http(s), mailto and tel links are ever rendered. */
export function linkHref(type, value) {
  const v = String(value || '').trim();
  if (!v) return null;
  if (type === 'email') return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? `mailto:${v}` : null;
  if (type === 'phone') {
    const d = v.replace(/[^\d+]/g, '');
    return d.length >= 6 ? `tel:${d}` : null;
  }
  if (!/^https?:\/\//i.test(v) && /^[a-z][a-z0-9+.-]*:/i.test(v) && !/^[a-z0-9.-]+:\d+/i.test(v)) return null;
  try {
    const url = new URL(normalizeUrl(v));
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.toString() : null;
  } catch {
    return null;
  }
}

export const LINK_TYPES = [
  { id: 'linkedin', label: 'LinkedIn', icon: 'link', placeholder: 'linkedin.com/in/username' },
  { id: 'github', label: 'GitHub', icon: 'link', placeholder: 'github.com/username' },
  { id: 'website', label: 'موقع شخصي', icon: 'globe', placeholder: 'example.com' },
  { id: 'twitter', label: 'X (Twitter)', icon: 'link', placeholder: 'x.com/username' },
  { id: 'facebook', label: 'Facebook', icon: 'link', placeholder: 'facebook.com/username' },
  { id: 'behance', label: 'Behance', icon: 'link', placeholder: 'behance.net/username' },
  { id: 'email', label: 'البريد الإلكتروني', icon: 'mail', placeholder: 'name@example.com' },
  { id: 'phone', label: 'رقم الهاتف', icon: 'phone', placeholder: '+20 10 0000 0000' },
];

export const GENDERS = { male: 'ذكر', female: 'أنثى' };
export const MARITAL = { single: 'أعزب', married: 'متزوج', divorced: 'مطلق', widowed: 'أرمل' };
export const CURRENCIES = { EGP: 'جنيه مصري', USD: 'دولار', SAR: 'ريال سعودي', AED: 'درهم إماراتي', EUR: 'يورو' };

const DEGREES = ['ثانوية عامة', 'دبلوم', 'بكالوريوس / ليسانس', 'ماجستير', 'دكتوراه'].map((v) => ({ value: v, label: v }));

/** Field types: text | area | month | year | select | check | url */
export const SECTIONS = {
  experience: {
    title: 'الخبرة', singular: 'خبرة', icon: 'building',
    empty: 'أضف خبراتك العملية لتزيد فرصتك أمام أصحاب العمل.',
    fields: [
      { k: 'title', l: 'المسمى الوظيفي', req: true, max: 120 },
      { k: 'company', l: 'الشركة', req: true, max: 120 },
      { k: 'location', l: 'المكان', max: 120 },
      { k: 'from', l: 'من', t: 'month', half: true },
      { k: 'to', l: 'إلى', t: 'month', half: true, hideIf: 'current' },
      { k: 'current', l: 'ما زلت أعمل هنا', t: 'check' },
      { k: 'description', l: 'الوصف', t: 'area', max: 2000 },
    ],
    view: (i) => ({
      title: i.title,
      sub: [i.company, i.location].filter(Boolean).join('، '),
      meta: range(i.from, i.to, i.current),
      desc: i.description,
    }),
  },
  education: {
    title: 'التعليم', singular: 'مؤهل', icon: 'cap',
    empty: 'أضف مؤهلاتك الدراسية.',
    fields: [
      { k: 'degree', l: 'الدرجة العلمية', t: 'select', options: DEGREES },
      { k: 'school', l: 'الجامعة / المعهد', req: true, max: 160 },
      { k: 'field', l: 'الكلية / التخصص', max: 160 },
      { k: 'from', l: 'سنة البداية', t: 'year', half: true },
      { k: 'to', l: 'سنة التخرج', t: 'year', half: true },
      { k: 'grade', l: 'التقدير', max: 60 },
    ],
    view: (i) => ({
      title: i.school,
      sub: [i.degree, i.field].filter(Boolean).join(' - '),
      meta: [i.from, i.to].filter(Boolean).map(ar).join(' - '),
      extra: i.grade ? `التقدير: ${i.grade}` : '',
    }),
  },
  courses: {
    title: 'الدورات التعليمية', singular: 'دورة', icon: 'book',
    empty: 'لم تُضف أي دورات بعد. أضف الدورات التي أتممتها.',
    fields: [
      { k: 'title', l: 'اسم الدورة', req: true, max: 160 },
      { k: 'provider', l: 'الجهة المقدمة', max: 160 },
      { k: 'date', l: 'تاريخ الإتمام', t: 'month' },
    ],
    view: (i) => ({ title: i.title, sub: i.provider, meta: fmtMonth(i.date) }),
  },
  certificates: {
    title: 'الشهادات', singular: 'شهادة', icon: 'award',
    empty: 'لم تُضف أي شهادات بعد. أضف شهاداتك واعتماداتك المهنية.',
    fields: [
      { k: 'title', l: 'اسم الشهادة', req: true, max: 160 },
      { k: 'issuer', l: 'الجهة المانحة', max: 160 },
      { k: 'date', l: 'تاريخ الإصدار', t: 'month' },
      { k: 'url', l: 'رابط الشهادة', t: 'url', max: 300 },
    ],
    view: (i) => ({ title: i.title, sub: i.issuer, meta: fmtMonth(i.date), url: i.url }),
  },
  projects: {
    title: 'المشاريع', singular: 'مشروع', icon: 'folder',
    empty: 'لم تُضف أي مشاريع بعد. اعرض أعمالك ومشاريعك.',
    fields: [
      { k: 'title', l: 'اسم المشروع', req: true, max: 160 },
      { k: 'date', l: 'التاريخ', t: 'month', half: true },
      { k: 'url', l: 'رابط المشروع', t: 'url', max: 300, half: true },
      { k: 'description', l: 'الوصف', t: 'area', max: 2000 },
    ],
    view: (i) => ({ title: i.title, meta: fmtMonth(i.date), desc: i.description, url: i.url }),
  },
};

export function blank(section) {
  return { id: uid(), ...(section === 'experience' ? { current: false } : {}) };
}
