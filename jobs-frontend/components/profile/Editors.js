"use client";

import { useState } from 'react';
import Modal from './Modal';
import Icon from './Icon';
import { SECTIONS, LINK_TYPES, GENDERS, MARITAL, CURRENCIES, clean, linkHref, normalizeUrl } from '../../lib/profile';

/* ---------- helpers ---------- */

function useSubmit(onSave, onClose) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  async function run(payload) {
    setErr('');
    setBusy(true);
    try {
      const r = await onSave(payload);
      if (r && r.ok === false) setErr(r.error || 'تعذر الحفظ.');
      else onClose();
    } catch {
      setErr('تعذر الحفظ. حاول مرة أخرى.');
    } finally {
      setBusy(false);
    }
  }
  return { busy, err, setErr, run };
}

function Field({ label, children, span2 = true }) {
  return (
    <label className={`pf-field${span2 ? '' : ' is-half'}`}>
      <span>{label}</span>
      {children}
    </label>
  );
}

function Footer({ busy, onClose, onDelete, deleteLabel = 'حذف' }) {
  const [confirm, setConfirm] = useState(false);
  return (
    <>
      <button type="submit" className="pf-btn pf-btn-primary" disabled={busy}>{busy ? 'جاري الحفظ...' : 'حفظ'}</button>
      <button type="button" className="pf-btn" onClick={onClose} disabled={busy}>إلغاء</button>
      {onDelete && (
        <button
          type="button"
          className="pf-btn pf-btn-danger pf-push"
          disabled={busy}
          onClick={() => (confirm ? onDelete() : setConfirm(true))}
          onBlur={() => setConfirm(false)}
        >
          <Icon name="trash" size={16} />
          {confirm ? 'تأكيد الحذف' : deleteLabel}
        </button>
      )}
    </>
  );
}

const ErrorLine = ({ err }) => (err ? <p className="pf-form-error" role="alert">{err}</p> : null);

/* ---------- repeatable items (experience, education, ...) ---------- */

export function ItemEditor({ section, item, isNew, onSave, onDelete, onClose }) {
  const cfg = SECTIONS[section];
  const [v, setV] = useState({ ...item });
  const { busy, err, setErr, run } = useSubmit(onSave, onClose);
  const del = useSubmit(onDelete || (async () => ({ ok: true })), onClose);
  const set = (k, val) => setV((p) => ({ ...p, [k]: val }));

  function submit(e) {
    e.preventDefault();
    const missing = cfg.fields.find((f) => f.req && !String(v[f.k] ?? '').trim());
    if (missing) return setErr(`حقل «${missing.l}» مطلوب.`);
    if (v.from && v.to && !v.current && String(v.to) < String(v.from)) return setErr('تاريخ النهاية يجب أن يكون بعد تاريخ البداية.');

    const next = { ...v };
    for (const f of cfg.fields) if (f.t === 'url' && next[f.k]) next[f.k] = normalizeUrl(next[f.k]);
    if (next.current) next.to = null;
    run(clean(next));
  }

  const title = `${isNew ? 'إضافة' : 'تعديل'} ${cfg.singular}`;
  const shownErr = err || del.err;

  return (
    <Modal
      title={title}
      onClose={onClose}
      onSubmit={submit}
      busy={busy || del.busy}
      footer={<Footer busy={busy || del.busy} onClose={onClose} onDelete={isNew ? null : () => del.run()} />}
    >
      <div className="pf-grid">
        {cfg.fields.map((f) => {
          if (f.hideIf && v[f.hideIf]) return null;
          const val = v[f.k] ?? '';
          if (f.t === 'check') {
            return (
              <label key={f.k} className="pf-check">
                <input type="checkbox" checked={!!v[f.k]} onChange={(e) => set(f.k, e.target.checked)} />
                <span>{f.l}</span>
              </label>
            );
          }
          let control;
          if (f.t === 'area') {
            control = <textarea rows={5} maxLength={f.max} value={val} onChange={(e) => set(f.k, e.target.value)} />;
          } else if (f.t === 'select') {
            control = (
              <select value={val} onChange={(e) => set(f.k, e.target.value)}>
                <option value="">اختر</option>
                {f.options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            );
          } else if (f.t === 'month') {
            control = <input type="month" value={val} max="2100-12" onChange={(e) => set(f.k, e.target.value)} />;
          } else if (f.t === 'year') {
            control = <input type="number" inputMode="numeric" min="1950" max="2100" value={val} onChange={(e) => set(f.k, e.target.value.slice(0, 4))} />;
          } else if (f.t === 'url') {
            control = <input type="text" dir="ltr" inputMode="url" placeholder="https://" maxLength={f.max} value={val} onChange={(e) => set(f.k, e.target.value)} />;
          } else {
            control = <input type="text" maxLength={f.max} value={val} onChange={(e) => set(f.k, e.target.value)} />;
          }
          return <Field key={f.k} label={f.l + (f.req ? ' *' : '')} span2={!f.half}>{control}</Field>;
        })}
      </div>
      <ErrorLine err={shownErr} />
    </Modal>
  );
}

/* ---------- header (name, title, location) ---------- */

export function HeaderEditor({ data, onSave, onClose }) {
  const [v, setV] = useState({ name: data.name || '', headline: data.headline || '', location: data.location || '' });
  const { busy, err, setErr, run } = useSubmit(onSave, onClose);

  function submit(e) {
    e.preventDefault();
    if (v.name.trim().length < 2) return setErr('الاسم مطلوب (حرفان على الأقل).');
    run(clean(v));
  }

  return (
    <Modal title="تعديل البيانات الأساسية" onClose={onClose} onSubmit={submit} busy={busy} footer={<Footer busy={busy} onClose={onClose} />}>
      <div className="pf-grid">
        <Field label="الاسم الكامل *"><input maxLength={100} value={v.name} onChange={(e) => setV({ ...v, name: e.target.value })} /></Field>
        <Field label="المسمى الوظيفي"><input maxLength={120} value={v.headline} onChange={(e) => setV({ ...v, headline: e.target.value })} placeholder="مثال: مهندس ذكاء اصطناعي" /></Field>
        <Field label="الموقع"><input maxLength={120} value={v.location} onChange={(e) => setV({ ...v, location: e.target.value })} placeholder="مصر، القاهرة" /></Field>
      </div>
      <ErrorLine err={err} />
    </Modal>
  );
}

/* ---------- personal info + summary ---------- */

export function PersonalEditor({ personal, summary, onSave, onClose }) {
  const [v, setV] = useState({
    birth_date: personal.birth_date || '',
    nationality: personal.nationality || '',
    gender: personal.gender || '',
    marital_status: personal.marital_status || '',
    expected_salary: personal.expected_salary ?? '',
    salary_currency: personal.salary_currency || 'EGP',
  });
  const [sum, setSum] = useState(summary || '');
  const { busy, err, setErr, run } = useSubmit(onSave, onClose);
  const set = (k, val) => setV((p) => ({ ...p, [k]: val }));
  const today = new Date().toISOString().slice(0, 10);

  function submit(e) {
    e.preventDefault();
    if (v.birth_date && v.birth_date >= today) return setErr('تاريخ الميلاد غير صحيح.');
    const salary = String(v.expected_salary).trim();
    if (salary && !/^\d{1,9}$/.test(salary)) return setErr('الراتب المتوقع يجب أن يكون رقماً صحيحاً.');
    run({
      personal: clean({ ...v, expected_salary: salary ? Number(salary) : null, salary_currency: salary ? v.salary_currency : null }),
      summary: clean(sum),
    });
  }

  return (
    <Modal title="تعديل المعلومات الشخصية" onClose={onClose} onSubmit={submit} busy={busy} footer={<Footer busy={busy} onClose={onClose} />}>
      <div className="pf-grid">
        <Field label="تاريخ الميلاد" span2={false}><input type="date" max={today} value={v.birth_date} onChange={(e) => set('birth_date', e.target.value)} /></Field>
        <Field label="الجنسية" span2={false}><input maxLength={60} value={v.nationality} onChange={(e) => set('nationality', e.target.value)} /></Field>
        <Field label="النوع" span2={false}>
          <select value={v.gender} onChange={(e) => set('gender', e.target.value)}>
            <option value="">اختر</option>
            {Object.entries(GENDERS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </Field>
        <Field label="الحالة الاجتماعية" span2={false}>
          <select value={v.marital_status} onChange={(e) => set('marital_status', e.target.value)}>
            <option value="">اختر</option>
            {Object.entries(MARITAL).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </Field>
        <Field label="الراتب المتوقع (شهرياً)" span2={false}>
          <input inputMode="numeric" dir="ltr" value={v.expected_salary} onChange={(e) => set('expected_salary', e.target.value.replace(/\D/g, '').slice(0, 9))} />
        </Field>
        <Field label="العملة" span2={false}>
          <select value={v.salary_currency} onChange={(e) => set('salary_currency', e.target.value)}>
            {Object.entries(CURRENCIES).map(([k, l]) => <option key={k} value={k}>{l}</option>)}
          </select>
        </Field>
        <Field label="الملخص المهني">
          <textarea rows={6} maxLength={3000} value={sum} onChange={(e) => setSum(e.target.value)} placeholder="اكتب نبذة قصيرة عن خبرتك وما تبحث عنه." />
        </Field>
      </div>
      <p className="pf-form-note">الراتب المتوقع وتاريخ الميلاد لا يظهران في الرابط العام، ويظهر العمر فقط.</p>
      <ErrorLine err={err} />
    </Modal>
  );
}

/* ---------- contact links ---------- */

export function LinksEditor({ links, onSave, onClose }) {
  const [rows, setRows] = useState(links.length ? links.map((l) => ({ ...l })) : [{ type: 'linkedin', value: '' }]);
  const { busy, err, setErr, run } = useSubmit(onSave, onClose);
  const setRow = (i, patch) => setRows((r) => r.map((x, j) => (j === i ? { ...x, ...patch } : x)));

  function submit(e) {
    e.preventDefault();
    const filled = rows.map((r) => ({ type: r.type, value: r.value.trim() })).filter((r) => r.value);
    const bad = filled.find((r) => !linkHref(r.type, r.value));
    if (bad) return setErr(`الرابط غير صالح: ${bad.value}`);
    run(filled);
  }

  return (
    <Modal title="روابط التواصل" onClose={onClose} onSubmit={submit} busy={busy} footer={<Footer busy={busy} onClose={onClose} />}>
      <div className="pf-links-edit">
        {rows.map((r, i) => {
          const t = LINK_TYPES.find((x) => x.id === r.type);
          return (
            <div className="pf-link-row" key={i}>
              <select value={r.type} onChange={(e) => setRow(i, { type: e.target.value })} aria-label="نوع الرابط">
                {LINK_TYPES.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
              </select>
              <input
                dir="ltr"
                maxLength={200}
                value={r.value}
                placeholder={t?.placeholder}
                onChange={(e) => setRow(i, { value: e.target.value })}
                aria-label="الرابط"
              />
              <button type="button" className="pf-icon-btn" onClick={() => setRows((x) => x.filter((_, j) => j !== i))} aria-label="حذف الرابط">
                <Icon name="trash" size={16} />
              </button>
            </div>
          );
        })}
        {rows.length < 8 && (
          <button type="button" className="pf-btn pf-btn-ghost" onClick={() => setRows((x) => [...x, { type: 'website', value: '' }])}>
            <Icon name="plus" size={16} /> إضافة رابط
          </button>
        )}
      </div>
      <p className="pf-form-note">تظهر هذه الروابط لكل من يفتح رابط ملفك العام.</p>
      <ErrorLine err={err} />
    </Modal>
  );
}

/* ---------- tags (skills, interests) ---------- */

export function TagsEditor({ title, items, max, placeholder, suggestions = [], onSave, onClose }) {
  const [list, setList] = useState(items);
  const [draft, setDraft] = useState('');
  const { busy, err, setErr, run } = useSubmit(onSave, onClose);

  function add(raw) {
    const t = raw.trim().replace(/\s+/g, ' ').slice(0, 40);
    if (!t) return;
    if (list.some((x) => x.toLowerCase() === t.toLowerCase())) { setDraft(''); return; }
    if (list.length >= max) return setErr(`الحد الأقصى ${max} عنصراً.`);
    setErr('');
    setList((l) => [...l, t]);
    setDraft('');
  }

  function onKey(e) {
    if (e.key === 'Enter' || e.key === ',' || e.key === '،') { e.preventDefault(); add(draft); }
    else if (e.key === 'Backspace' && !draft && list.length) setList((l) => l.slice(0, -1));
  }

  function submit(e) {
    e.preventDefault();
    run(draft.trim() ? [...list, draft.trim().slice(0, 40)].slice(0, max) : list);
  }

  const free = suggestions.filter((s) => !list.some((x) => x.toLowerCase() === s.toLowerCase())).slice(0, 8);

  return (
    <Modal title={title} onClose={onClose} onSubmit={submit} busy={busy} footer={<Footer busy={busy} onClose={onClose} />}>
      <div className="pf-tags-edit">
        <div className="pf-chips">
          {list.map((t) => (
            <span className="pf-chip is-edit" key={t}>
              {t}
              <button type="button" onClick={() => setList((l) => l.filter((x) => x !== t))} aria-label={`حذف ${t}`}><Icon name="x" size={12} /></button>
            </span>
          ))}
        </div>
        <div className="pf-tag-input">
          <input value={draft} maxLength={40} onChange={(e) => setDraft(e.target.value)} onKeyDown={onKey} placeholder={placeholder} aria-label={title} />
          <button type="button" className="pf-btn" onClick={() => add(draft)}>إضافة</button>
        </div>
        {free.length > 0 && (
          <div className="pf-suggest">
            <span>اقتراحات:</span>
            {free.map((s) => <button type="button" key={s} onClick={() => add(s)}>+ {s}</button>)}
          </div>
        )}
        <p className="pf-form-note">{list.length} / {max}</p>
      </div>
      <ErrorLine err={err} />
    </Modal>
  );
}
