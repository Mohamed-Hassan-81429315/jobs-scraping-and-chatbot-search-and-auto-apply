"use client";

import { useEffect, useRef, useState } from 'react';
import Icon from './Icon';
import { BRAND } from '../../lib/brand';

const enc = encodeURIComponent;

export default function ShareMenu({ slug, name, headline, isPublic, canToggle = false, onTogglePublic }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const [origin, setOrigin] = useState('');
  const [canNative, setCanNative] = useState(false);
  const [toggling, setToggling] = useState(false);
  const wrap = useRef(null);
  const input = useRef(null);

  useEffect(() => {
    setOrigin(window.location.origin);
    setCanNative(typeof navigator.share === 'function');
  }, []);

  useEffect(() => {
    if (!open) return;
    const onDown = (e) => { if (!wrap.current?.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', onDown);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('mousedown', onDown);
      document.removeEventListener('keydown', onKey);
    };
  }, [open]);

  const url = origin && slug ? `${origin}/p/${slug}` : '';
  const text = `${name}${headline ? ` — ${headline}` : ''} | ${BRAND.name}`;

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      input.current?.select();
      document.execCommand('copy');
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  async function nativeShare() {
    try { await navigator.share({ title: name, text, url }); } catch {}
  }

  async function toggle() {
    setToggling(true);
    try { await onTogglePublic?.(!isPublic); } finally { setToggling(false); }
  }

  const targets = [
    { id: 'whatsapp', label: 'واتساب', glyph: 'W', color: '#25d366', href: `https://wa.me/?text=${enc(`${text} ${url}`)}` },
    { id: 'linkedin', label: 'لينكدإن', glyph: 'in', color: '#0a66c2', href: `https://www.linkedin.com/sharing/share-offsite/?url=${enc(url)}` },
    { id: 'facebook', label: 'فيسبوك', glyph: 'f', color: '#1877f2', href: `https://www.facebook.com/sharer/sharer.php?u=${enc(url)}` },
    { id: 'x', label: 'إكس', glyph: 'X', color: '#111827', href: `https://twitter.com/intent/tweet?text=${enc(text)}&url=${enc(url)}` },
    { id: 'telegram', label: 'تيليجرام', glyph: 'T', color: '#229ed9', href: `https://t.me/share/url?url=${enc(url)}&text=${enc(text)}` },
    { id: 'email', label: 'البريد', icon: 'mail', color: '#6b7280', href: `mailto:?subject=${enc(text)}&body=${enc(url)}` },
  ];

  return (
    <div className="pf-share" ref={wrap}>
      <button
        type="button"
        className="pf-icon-btn"
        onClick={() => setOpen((v) => !v)}
        aria-label="مشاركة الملف الشخصي"
        aria-haspopup="dialog"
        aria-expanded={open}
      >
        <Icon name="share" />
      </button>

      {open && (
        <div className="pf-pop" role="dialog" aria-label="مشاركة الملف الشخصي">
          <p className="pf-pop-title">مشاركة الملف الشخصي</p>

          {isPublic ? (
            <>
              <div className="pf-copy">
                <input ref={input} readOnly dir="ltr" value={url} onFocus={(e) => e.target.select()} aria-label="رابط الملف الشخصي" />
                <button type="button" className={`pf-copy-btn${copied ? ' is-done' : ''}`} onClick={copy}>
                  <Icon name={copied ? 'check' : 'copy'} size={16} />
                  <span>{copied ? 'تم النسخ' : 'نسخ'}</span>
                </button>
              </div>

              <ul className="pf-targets">
                {targets.map((t) => (
                  <li key={t.id}>
                    <a href={t.href} target="_blank" rel="noopener noreferrer">
                      <span className="pf-target-dot" style={{ background: t.color }}>
                        {t.icon ? <Icon name={t.icon} size={16} /> : t.glyph}
                      </span>
                      {t.label}
                    </a>
                  </li>
                ))}
              </ul>

              {canNative && (
                <button type="button" className="pf-pop-native" onClick={nativeShare}>مشاركة عبر التطبيقات…</button>
              )}
            </>
          ) : (
            <p className="pf-pop-note">ملفك الشخصي خاص حالياً. فعّل المشاركة العامة ليتمكن الآخرون من فتح الرابط.</p>
          )}

          {canToggle && (
            <div className="pf-switch-row">
              <span id="pf-public-label">{isPublic ? 'الملف عام عبر الرابط' : 'الملف خاص'}</span>
              <button
                type="button"
                role="switch"
                aria-checked={isPublic}
                aria-labelledby="pf-public-label"
                className={`pf-switch${isPublic ? ' is-on' : ''}`}
                onClick={toggle}
                disabled={toggling}
              >
                <span />
              </button>
            </div>
          )}
          {canToggle && isPublic && (
            <p className="pf-pop-hint">يرى الزائر اسمك وخبراتك ومهاراتك وروابطك. لا يظهر الراتب المتوقع ولا تاريخ الميلاد.</p>
          )}
        </div>
      )}
    </div>
  );
}
