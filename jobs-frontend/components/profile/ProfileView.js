"use client";

import { useEffect, useRef, useState } from 'react';
import { useRouter } from 'next/navigation';
import Icon from './Icon';
import ShareMenu from './ShareMenu';
import { ItemEditor, PersonalEditor, HeaderEditor, LinksEditor, TagsEditor } from './Editors';
import ProfileImageModal from '../ProfileImageModal';
import { saveProfileAction, saveAvatarAction } from '../../app/auth/profile-actions';
import {
  SECTIONS, LIST_KEYS, LINK_TYPES, GENDERS, MARITAL, CURRENCIES,
  normalize, blank, calcAge, ar, arGroup, linkHref,
} from '../../lib/profile';
import './profile.css';

const SKILL_SUGGESTIONS = ['Python', 'JavaScript', 'SQL', 'Excel', 'التواصل', 'العمل الجماعي', 'حل المشكلات', 'إدارة الوقت'];
const INTEREST_SUGGESTIONS = ['القراءة', 'البرمجة', 'التطوع', 'السفر', 'الرياضة', 'التصوير'];

const readAsDataURL = (file) =>
  new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result);
    r.onerror = () => reject(new Error('read'));
    r.readAsDataURL(file);
  });

/* ---------- small pieces ---------- */

function ExpandText({ text, lines = 3 }) {
  const ref = useRef(null);
  const [open, setOpen] = useState(false);
  const [clamped, setClamped] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (el) setClamped(el.scrollHeight > el.clientHeight + 1);
  }, [text]);

  return (
    <>
      <p ref={ref} className={`pf-text${open ? '' : ' is-clamped'}`} style={{ '--lines': lines }}>{text}</p>
      {(clamped || open) && (
        <button type="button" className="pf-more" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
          {open ? 'عرض أقل' : 'عرض المزيد'}
        </button>
      )}
    </>
  );
}

function SectionHead({ title, editable, onClick, icon = 'plus', label }) {
  return (
    <header className="pf-card-head">
      <h2>{title}</h2>
      {editable && (
        <button type="button" className={`pf-icon-btn${icon === 'plus' ? ' pf-add' : ''}`} onClick={onClick} aria-label={label}>
          <Icon name={icon} />
        </button>
      )}
    </header>
  );
}

function ListSection({ section, items, editable, onAdd, onEdit }) {
  const cfg = SECTIONS[section];
  if (!editable && !items.length) return null;

  return (
    <section className="pf-card" aria-label={cfg.title}>
      <SectionHead title={cfg.title} editable={editable} onClick={onAdd} label={`إضافة ${cfg.singular}`} />
      {items.length ? (
        <ul className="pf-items">
          {items.map((it, i) => {
            const v = cfg.view(it);
            const href = v.url ? linkHref('website', v.url) : null;
            return (
              <li key={it.id || i} className="pf-item">
                <span className="pf-item-ico"><Icon name={cfg.icon} size={20} /></span>
                <div className="pf-item-body">
                  <h3>{v.title}</h3>
                  {v.sub && <p className="pf-sub">{v.sub}</p>}
                  {v.meta && <p className="pf-meta">{v.meta}</p>}
                  {v.extra && <p className="pf-meta">{v.extra}</p>}
                  {v.desc && <ExpandText text={v.desc} />}
                  {href && (
                    <a className="pf-ext" href={href} target="_blank" rel="noopener noreferrer nofollow">
                      <Icon name="external" size={14} /> عرض الرابط
                    </a>
                  )}
                </div>
                {editable && (
                  <button type="button" className="pf-icon-btn pf-item-edit" onClick={() => onEdit(i)} aria-label={`تعديل ${v.title}`}>
                    <Icon name="pencil" size={16} />
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      ) : (
        <div className="pf-empty">
          <p>{cfg.empty}</p>
          <button type="button" className="pf-btn pf-btn-outline" onClick={onAdd}><Icon name="plus" size={16} /> إضافة {cfg.singular}</button>
        </div>
      )}
    </section>
  );
}

function TagsSection({ title, items, editable, onEdit, emptyText }) {
  if (!editable && !items.length) return null;
  return (
    <section className="pf-card" aria-label={title}>
      <SectionHead title={title} editable={editable} onClick={onEdit} icon={items.length ? 'pencil' : 'plus'} label={`تعديل ${title}`} />
      {items.length ? (
        <ul className="pf-chips">
          {items.map((t) => (
            <li className="pf-chip" key={t}><Icon name="checkCircle" size={14} />{t}</li>
          ))}
        </ul>
      ) : (
        <div className="pf-empty">
          <p>{emptyText}</p>
          <button type="button" className="pf-btn pf-btn-outline" onClick={onEdit}><Icon name="plus" size={16} /> إضافة</button>
        </div>
      )}
    </section>
  );
}

/* ---------- main view ---------- */

export default function ProfileView({ initial, editable = false }) {
  const [profile, setProfile] = useState(() => ({ ...initial, data: normalize(initial.data) }));
  const [editor, setEditor] = useState(null);
  const [photoOpen, setPhotoOpen] = useState(false);
  const [toast, setToast] = useState(null);
  const timer = useRef(null);
  const router = useRouter();

  useEffect(() => () => clearTimeout(timer.current), []);

  const d = profile.data;
  const p = d.personal || {};
  const close = () => setEditor(null);

  function flash(msg) {
    setToast(msg);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setToast(null), 2600);
  }

  async function persist(nextData, nextPublic = profile.is_public) {
    const res = await saveProfileAction(nextData, nextPublic);
    if (!res.ok) return { ok: false, error: res.error };
    setProfile((prev) => ({
      ...prev,
      slug: res.profile.slug,
      is_public: res.profile.is_public,
      data: normalize(res.profile.data),
    }));
    flash('تم الحفظ بنجاح');
    return { ok: true };
  }

  const saveItem = (section, index, item) => {
    const list = [...d[section]];
    if (index === null) list.unshift(item);
    else list[index] = item;
    return persist({ ...d, [section]: list });
  };
  const deleteItem = (section, index) => persist({ ...d, [section]: d[section].filter((_, i) => i !== index) });

  async function togglePublic(next) {
    const r = await persist(d, next);
    if (!r.ok) flash(r.error);
  }

  async function onAvatar(file) {
    if (file === undefined) return; // unchanged
    const dataUrl = file ? await readAsDataURL(file) : null;
    const res = await saveAvatarAction(dataUrl);
    if (!res.ok) throw new Error(res.error);
    setProfile((prev) => ({ ...prev, avatar: res.avatar }));
    flash(file ? 'تم تحديث الصورة الشخصية' : 'تم حذف الصورة الشخصية');
    router.refresh(); // header menu + other pages read the same photo
  }

  /* personal card rows */
  const age = p.age ?? calcAge(p.birth_date);
  const salary = p.expected_salary ? `${arGroup(p.expected_salary)} ${CURRENCIES[p.salary_currency || 'EGP'] || ''}` : null;
  const rows = [
    { label: 'العمر', value: age !== null && age !== undefined ? `${ar(age)} سنة` : null },
    { label: 'الجنسية', value: p.nationality },
    { label: 'النوع', value: GENDERS[p.gender] },
    { label: 'الحالة الاجتماعية', value: MARITAL[p.marital_status] },
    ...(editable ? [{ label: 'الراتب المتوقع', value: salary, hint: 'خاص بك' }] : []),
  ];
  const visibleRows = editable ? rows : rows.filter((r) => r.value);
  const showPersonal = editable || visibleRows.length > 0 || d.summary;

  const initialLetter = (d.name || '?').trim().charAt(0).toUpperCase();
  const avatarEl = profile.avatar ? <img src={profile.avatar} alt="" /> : <span aria-hidden="true">{initialLetter}</span>;

  return (
    <>
      {/* ---------- header card ---------- */}
      <section className="pf-card pf-head" aria-label="البيانات الأساسية">
        <div className="pf-head-main">
          {editable ? (
            <button type="button" className="pf-avatar pf-avatar-btn" onClick={() => setPhotoOpen(true)} aria-label="تغيير الصورة الشخصية">
              {avatarEl}
              <span className="pf-avatar-cam"><Icon name="camera" size={22} /></span>
            </button>
          ) : (
            <div className="pf-avatar" role="img" aria-label={d.name}>{avatarEl}</div>
          )}

          <div className="pf-id">
            <h1>{d.name}</h1>
            {d.headline && <p className="pf-headline">{d.headline}</p>}
            {d.location && <p className="pf-loc">{d.location}</p>}

            {d.links.length > 0 && (
              <ul className="pf-links">
                {d.links.map((l, i) => {
                  const href = linkHref(l.type, l.value);
                  const t = LINK_TYPES.find((x) => x.id === l.type);
                  if (!href) return null;
                  const ext = href.startsWith('http');
                  return (
                    <li key={`${l.type}-${i}`}>
                      <a href={href} {...(ext ? { target: '_blank', rel: 'noopener noreferrer nofollow' } : {})}>
                        <Icon name={t?.icon || 'link'} size={15} />
                        {t?.label || l.type}
                      </a>
                    </li>
                  );
                })}
              </ul>
            )}
            {editable && (
              <button type="button" className="pf-linkbtn" onClick={() => setEditor({ kind: 'links' })}>
                {d.links.length ? 'تعديل روابط التواصل' : '+ أضف روابط التواصل'}
              </button>
            )}
          </div>
        </div>

        <div className="pf-actions">
          {editable && (
            <button type="button" className="pf-icon-btn" onClick={() => setEditor({ kind: 'header' })} aria-label="تعديل البيانات الأساسية">
              <Icon name="pencil" />
            </button>
          )}
          <ShareMenu
            slug={profile.slug}
            name={d.name}
            headline={d.headline}
            isPublic={profile.is_public}
            canToggle={editable}
            onTogglePublic={togglePublic}
          />
        </div>
      </section>

      {/* ---------- personal info ---------- */}
      {showPersonal && (
        <section className="pf-card" aria-label="المعلومات الشخصية">
          <SectionHead title="المعلومات الشخصية" editable={editable} icon="pencil" onClick={() => setEditor({ kind: 'personal' })} label="تعديل المعلومات الشخصية" />
          {visibleRows.length > 0 && (
            <dl className="pf-facts">
              {visibleRows.map((r) => (
                <div key={r.label}>
                  <dt>{r.label}{r.hint && <small>{r.hint}</small>}</dt>
                  <dd>{r.value || '—'}</dd>
                </div>
              ))}
            </dl>
          )}
          {(d.summary || editable) && (
            <div className="pf-summary">
              <h3>الملخص المهني</h3>
              {d.summary ? <ExpandText text={d.summary} /> : <p className="pf-muted">أضف نبذة قصيرة تعرّف بك.</p>}
            </div>
          )}
        </section>
      )}

      {/* ---------- repeatable sections ---------- */}
      {LIST_KEYS.map((s) => (
        <ListSection
          key={s}
          section={s}
          items={d[s]}
          editable={editable}
          onAdd={() => setEditor({ kind: 'item', section: s, index: null, item: blank(s) })}
          onEdit={(i) => setEditor({ kind: 'item', section: s, index: i, item: d[s][i] })}
        />
      ))}

      <TagsSection title="الاهتمامات" items={d.interests} editable={editable} onEdit={() => setEditor({ kind: 'tags', key: 'interests' })} emptyText="أضف اهتماماتك ليتعرف عليك أصحاب العمل أكثر." />
      <TagsSection title="المهارات" items={d.skills} editable={editable} onEdit={() => setEditor({ kind: 'tags', key: 'skills' })} emptyText="أضف مهاراتك لتظهر في نتائج البحث." />

      {/* ---------- editors ---------- */}
      {editable && editor?.kind === 'header' && (
        <HeaderEditor data={d} onClose={close} onSave={(patch) => persist({ ...d, ...patch })} />
      )}
      {editable && editor?.kind === 'personal' && (
        <PersonalEditor personal={p} summary={d.summary} onClose={close} onSave={({ personal, summary }) => persist({ ...d, personal, summary })} />
      )}
      {editable && editor?.kind === 'links' && (
        <LinksEditor links={d.links} onClose={close} onSave={(links) => persist({ ...d, links })} />
      )}
      {editable && editor?.kind === 'tags' && (
        <TagsEditor
          title={editor.key === 'skills' ? 'المهارات' : 'الاهتمامات'}
          items={d[editor.key]}
          max={editor.key === 'skills' ? 60 : 20}
          placeholder={editor.key === 'skills' ? 'اكتب مهارة ثم اضغط Enter' : 'اكتب اهتماماً ثم اضغط Enter'}
          suggestions={editor.key === 'skills' ? SKILL_SUGGESTIONS : INTEREST_SUGGESTIONS}
          onClose={close}
          onSave={(list) => persist({ ...d, [editor.key]: list })}
        />
      )}
      {editable && editor?.kind === 'item' && (
        <ItemEditor
          key={editor.item.id}
          section={editor.section}
          item={editor.item}
          isNew={editor.index === null}
          onClose={close}
          onSave={(item) => saveItem(editor.section, editor.index, item)}
          onDelete={() => deleteItem(editor.section, editor.index)}
        />
      )}

      {editable && (
        <ProfileImageModal open={photoOpen} onClose={() => setPhotoOpen(false)} initialSrc={profile.avatar || null} onSave={onAvatar} />
      )}

      {toast && <div className="pf-toast" role="status">{toast}</div>}
    </>
  );
}
