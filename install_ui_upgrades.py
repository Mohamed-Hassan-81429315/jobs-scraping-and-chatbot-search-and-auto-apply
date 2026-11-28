#!/usr/bin/env python3
"""
Installs, from the project root (the folder that contains jobs-frontend):

  - Profile image modal (drag to move + zoom slider)   components/ProfileImageModal.js
  - Animated eye toggle for password / National ID      components/auth/SecretField.js
  - Sun/Moon light-dark mode (no flash, remembers)      components/ThemeToggle.js, app/theme.css
  - layout.js wired with the theme script + toggle

Run:  python3 install_ui_upgrades.py
Every file that already exists is backed up as <name>.prepatch first.
"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(".")
FRONT = ROOT / "jobs-frontend"

if not (FRONT / "app").exists():
    sys.exit("Run this from the project root (the folder that contains jobs-frontend).")

FILES = {}


FILES[FRONT / "app/layout.js"] = r'''import './globals.css';
import './theme.css';
import Link from 'next/link';
import { Inter, Space_Grotesk } from 'next/font/google';
import { BRAND } from '../lib/brand';
import { LogoMark } from '../components/Logo';
import UserMenu from '../components/UserMenu';
import ThemeToggle from '../components/ThemeToggle';

const body = Inter({ subsets: ['latin'], variable: '--font-body', display: 'swap' });
const display = Space_Grotesk({ subsets: ['latin'], variable: '--font-display', display: 'swap' });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000';
const DEFAULT_TITLE = `${BRAND.name}: ${BRAND.tagline} Search jobs from every platform`;

export const metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: DEFAULT_TITLE, template: `%s | ${BRAND.name}` },
  description: BRAND.description,
  applicationName: BRAND.name,
  openGraph: {
    type: 'website',
    siteName: BRAND.name,
    title: DEFAULT_TITLE,
    description: BRAND.description,
    url: '/',
  },
  twitter: { card: 'summary_large_image' },
  robots: { index: true, follow: true },
};

export const viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: dark)', color: '#080c1a' },
    { media: '(prefers-color-scheme: light)', color: '#f6f7fb' },
  ],
  colorScheme: 'dark light',
};

const organization = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: BRAND.name,
  url: SITE_URL,
  logo: `${SITE_URL}/icon.svg`,
  description: BRAND.description,
};

// Runs before first paint so there is no flash of the wrong theme.
// Saved choice wins; otherwise follow the operating system.
const THEME_INIT = `(function(){try{var t=localStorage.getItem('theme');if(t!=='light'&&t!=='dark'){t=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'}var r=document.documentElement;r.dataset.theme=t;r.style.colorScheme=t}catch(e){document.documentElement.dataset.theme='dark'}})();`;

export default function RootLayout({ children }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className={`${body.variable} ${display.variable}`}>
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(organization).replace(/</g, '\\u003c') }}
        />
        <a className="skip" href="#main">Skip to content</a>
        <header className="site-header">
          <div className="wrap">
            <Link href="/" className="brand" aria-label={`${BRAND.name} home`}>
              <span className="brand-mark"><LogoMark /></span>
              <span>{BRAND.parts[0]}<b>{BRAND.parts[1]}</b></span>
            </Link>
            <nav className="nav" aria-label="Main">
              <Link href="/?remote=1" prefetch={false}>Remote jobs</Link>
              <Link href="/?posted=24h" prefetch={false}>New today</Link>
            </nav>
            <div className="header-actions">
              <ThemeToggle />
              <UserMenu />
            </div>
          </div>
        </header>
        {children}
        <footer className="site-footer">
          <div className="wrap">
            <p>
              © {new Date().getFullYear()} {BRAND.name}. Listings are collected from public sources and licensed
              data providers; you apply on the original site.
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
'''

FILES[FRONT / "app/theme.css"] = r'''/* =========================================================
   Theme: import AFTER globals.css in app/layout.js
   Dark stays the default look; light is applied via
   <html data-theme="light"> (set before paint by the inline script).
   ========================================================= */

:root { color-scheme: dark; }

:root[data-theme="light"] {
  color-scheme: light;
  --bg: #f6f7fb;
  --text: #0f172a;
  --muted: #5b6480;
  --panel: #ffffff;
  --line: #dde1ee;
  --accent: #0d9488;
  --accent2: #4f46e5;
}

/* Surfaces that hard-code dark colours in the original CSS */
:root[data-theme="light"] body { background: var(--bg); color: var(--text); }
:root[data-theme="light"] .site-header { background: color-mix(in srgb, #ffffff 82%, transparent); }
:root[data-theme="light"] .auth-card { background: #ffffff; box-shadow: 0 24px 60px -28px rgba(79, 70, 229, .35); }
:root[data-theme="light"] .usermenu-panel { background: #ffffff; box-shadow: 0 24px 60px -20px rgba(15, 23, 42, .25); }
:root[data-theme="light"] .usermenu-panel a:hover,
:root[data-theme="light"] .usermenu-panel button:hover { background: rgba(15, 23, 42, .06); }
:root[data-theme="light"] .fld label { color: #1e293b; }
:root[data-theme="light"] .fld input { background: #f8fafc; }
:root[data-theme="light"] .fld .err { color: #b91c1c; }
:root[data-theme="light"] .alert { background: #fef2f2; border-color: #fecaca; color: #991b1b; }
:root[data-theme="light"] .alert.ok { background: #ecfdf5; border-color: #a7f3d0; color: #065f46; }
:root[data-theme="light"] .btn-solid,
:root[data-theme="light"] .auth-submit,
:root[data-theme="light"] .avatar { color: #ffffff; }
:root[data-theme="light"] .btn-ghost:hover { background: rgba(15, 23, 42, .05); }

/* Smooth colour changes for browsers without View Transitions */
@media (prefers-reduced-motion: no-preference) {
  body, .site-header, .auth-card, .usermenu-panel, .fld input {
    transition: background-color .3s ease, color .3s ease, border-color .3s ease;
  }
}

/* Circular reveal (driven from ThemeToggle.js) */
::view-transition-old(root),
::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
::view-transition-old(root) { z-index: 1; }
::view-transition-new(root) { z-index: 2; }

/* ---------- Header layout ---------- */
.header-actions { display: flex; align-items: center; gap: 10px; }

/* ---------- Sun / Moon toggle ---------- */
.theme-toggle {
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  padding: 0;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: var(--panel);
  color: var(--text);
  cursor: pointer;
  transition: background-color .2s ease, border-color .2s ease, transform .15s ease;
}
.theme-toggle:hover { border-color: color-mix(in srgb, var(--accent) 60%, var(--line)); }
.theme-toggle:active { transform: scale(.92); }
.theme-toggle:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

.theme-ico { width: 22px; height: 22px; overflow: visible; }

.theme-ico .sun-core,
.theme-ico .sun-rays,
.theme-ico .moon-cut {
  transition: transform .55s cubic-bezier(.2, .8, .2, 1), opacity .4s ease;
}
.theme-ico .sun-core,
.theme-ico .sun-rays { transform-origin: 12px 12px; }

/* Light = sun */
:root[data-theme="light"] .theme-ico { color: #f59e0b; }
:root[data-theme="light"] .theme-ico .moon-cut { transform: translate(24px, -12px); }
:root[data-theme="light"] .theme-ico .sun-core { transform: scale(1); }
:root[data-theme="light"] .theme-ico .sun-rays { transform: rotate(0deg) scale(1); opacity: 1; }

/* Dark = moon */
:root:not([data-theme="light"]) .theme-ico { color: #c7d2fe; }
:root:not([data-theme="light"]) .theme-ico .moon-cut { transform: translate(6px, -5px); }
:root:not([data-theme="light"]) .theme-ico .sun-core { transform: scale(1.75); }
:root:not([data-theme="light"]) .theme-ico .sun-rays { transform: rotate(90deg) scale(.3); opacity: 0; }

@media (prefers-reduced-motion: reduce) {
  .theme-ico .sun-core, .theme-ico .sun-rays, .theme-ico .moon-cut, .theme-toggle { transition: none; }
}
'''

FILES[FRONT / "components/ProfileImageModal.js"] = r'''"use client";

import { useCallback, useEffect, useRef, useState } from 'react';
import './profile-image-modal.css';

const FRAME = 240;          // visible crop frame, px
const OUTPUT = 512;         // exported square size, px
const MAX_ZOOM = 3;
const MAX_BYTES = 5 * 1024 * 1024;

// Long names are cut at the start, like "...gineer Mohamed Hassan (Edited).jpeg"
const shortName = (n, max = 30) => (n.length > max ? '...' + n.slice(-max) : n);

const AR = {
  title: 'الصورة الشخصية',
  hint: 'اسحب لتحريك الصورة، واستخدم الشريط للتكبير',
  choose: 'اختر صورة',
  remove: 'حذف',
  save: 'حفظ',
  saving: 'جاري الحفظ...',
  close: 'إغلاق',
  zoomIn: 'تكبير',
  zoomOut: 'تصغير',
  empty: 'لم يتم اختيار صورة',
  badType: 'الملف يجب أن يكون صورة.',
  tooBig: 'حجم الصورة يجب ألا يتجاوز 5 ميجابايت.',
  failed: 'تعذر حفظ الصورة. حاول مرة أخرى.',
};

/**
 * <ProfileImageModal
 *   open={open}
 *   onClose={() => setOpen(false)}
 *   initialSrc={user.avatarUrl}                 // optional
 *   onSave={async (file) => { ... }}            // file is a 512x512 JPEG File, or null if removed
 *   labels={{ ...overrides }}                   // optional
 * />
 */
export default function ProfileImageModal({ open, onClose, initialSrc = null, initialName = '', onSave, labels = {}, dir = 'rtl' }) {
  const t = { ...AR, ...labels };

  const [src, setSrc] = useState(initialSrc);
  const [name, setName] = useState(initialName);
  const [natural, setNatural] = useState(null);          // { w, h }
  const [zoom, setZoom] = useState(1);
  const [pos, setPos] = useState({ x: 0, y: 0 });        // image centre offset from frame centre
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const fileRef = useRef(null);
  const imgRef = useRef(null);
  const drag = useRef(null);
  const blobUrl = useRef(null);
  const closeRef = useRef(null);

  // Reset whenever the modal opens.
  useEffect(() => {
    if (!open) return;
    setSrc(initialSrc);
    setName(initialName);
    setNatural(null);
    setZoom(1);
    setPos({ x: 0, y: 0 });
    setError('');
    closeRef.current?.focus();
  }, [open, initialSrc, initialName]);

  // Esc to close + lock page scroll.
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === 'Escape' && !busy && onClose?.();
    document.addEventListener('keydown', onKey);
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = prev;
    };
  }, [open, busy, onClose]);

  useEffect(() => () => { if (blobUrl.current) URL.revokeObjectURL(blobUrl.current); }, []);

  // Geometry
  const base = natural ? Math.max(FRAME / natural.w, FRAME / natural.h) : 1;   // "cover" scale
  const scale = base * zoom;
  const clamp = useCallback(
    (p, z = zoom) => {
      if (!natural) return p;
      const s = Math.max(FRAME / natural.w, FRAME / natural.h) * z;
      const mx = Math.max(0, (natural.w * s - FRAME) / 2);
      const my = Math.max(0, (natural.h * s - FRAME) / 2);
      return { x: Math.min(mx, Math.max(-mx, p.x)), y: Math.min(my, Math.max(-my, p.y)) };
    },
    [natural, zoom]
  );

  function changeZoom(z) {
    const next = Math.min(MAX_ZOOM, Math.max(1, z));
    setZoom(next);
    setPos((p) => clamp(p, next));
  }

  function onPointerDown(e) {
    if (!src) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    drag.current = { sx: e.clientX, sy: e.clientY, ox: pos.x, oy: pos.y };
    setDragging(true);
  }
  function onPointerMove(e) {
    if (!drag.current) return;
    setPos(clamp({ x: drag.current.ox + e.clientX - drag.current.sx, y: drag.current.oy + e.clientY - drag.current.sy }));
  }
  function endDrag() {
    drag.current = null;
    setDragging(false);
  }
  function onWheel(e) {
    if (!src) return;
    changeZoom(zoom - e.deltaY * 0.002);
  }
  function onFrameKey(e) {
    const step = 12;
    const d = { ArrowLeft: [step, 0], ArrowRight: [-step, 0], ArrowUp: [0, step], ArrowDown: [0, -step] }[e.key];
    if (!d) return;
    e.preventDefault();
    setPos((p) => clamp({ x: p.x + d[0], y: p.y + d[1] }));
  }

  function pickFile(e) {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    if (!file.type.startsWith('image/')) return setError(t.badType);
    if (file.size > MAX_BYTES) return setError(t.tooBig);
    if (blobUrl.current) URL.revokeObjectURL(blobUrl.current);
    blobUrl.current = URL.createObjectURL(file);
    setError('');
    setNatural(null);
    setZoom(1);
    setPos({ x: 0, y: 0 });
    setName(file.name);
    setSrc(blobUrl.current);
  }

  function removeImage() {
    if (blobUrl.current) { URL.revokeObjectURL(blobUrl.current); blobUrl.current = null; }
    setSrc(null);
    setName('');
    setNatural(null);
    setZoom(1);
    setPos({ x: 0, y: 0 });
    setError('');
  }

  async function save() {
    setError('');
    setBusy(true);
    try {
      if (!src) {
        await onSave?.(null);
      } else if (src === initialSrc && zoom === 1 && pos.x === 0 && pos.y === 0) {
        await onSave?.(undefined);   // unchanged
      } else {
        const img = imgRef.current;
        const canvas = document.createElement('canvas');
        canvas.width = OUTPUT;
        canvas.height = OUTPUT;
        const ctx = canvas.getContext('2d');
        const r = OUTPUT / FRAME;
        const w = natural.w * scale * r;
        const h = natural.h * scale * r;
        ctx.fillStyle = '#fff';
        ctx.fillRect(0, 0, OUTPUT, OUTPUT);
        ctx.drawImage(img, OUTPUT / 2 + pos.x * r - w / 2, OUTPUT / 2 + pos.y * r - h / 2, w, h);
        const blob = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', 0.92));
        if (!blob) throw new Error('encode');
        await onSave?.(new File([blob], 'profile.jpg', { type: 'image/jpeg' }));
      }
      onClose?.();
    } catch {
      setError(t.failed);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return null;

  const pct = ((zoom - 1) / (MAX_ZOOM - 1)) * 100;

  return (
    <div className="pim-backdrop" dir={dir} onMouseDown={(e) => e.target === e.currentTarget && !busy && onClose?.()}>
      <div className="pim-dialog" role="dialog" aria-modal="true" aria-labelledby="pim-title">
        <header className="pim-head">
          <h2 id="pim-title">{t.title}</h2>
          <button ref={closeRef} type="button" className="pim-x" onClick={onClose} disabled={busy} aria-label={t.close}>
            <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9.5" /><path d="M9 9l6 6M15 9l-6 6" /></svg>
          </button>
        </header>

        <div className="pim-body">
          <div
            className={`pim-frame${dragging ? ' is-dragging' : ''}${src ? '' : ' is-empty'}`}
            style={{ width: FRAME, height: FRAME }}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={endDrag}
            onPointerCancel={endDrag}
            onWheel={onWheel}
            onKeyDown={onFrameKey}
            tabIndex={src ? 0 : -1}
            role={src ? 'img' : undefined}
            aria-label={src ? t.hint : undefined}
          >
            {src ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                ref={imgRef}
                src={src}
                alt=""
                draggable={false}
                crossOrigin="anonymous"
                onLoad={(e) => setNatural({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })}
                style={
                  natural
                    ? {
                        width: natural.w * scale,
                        height: natural.h * scale,
                        transform: `translate(-50%, -50%) translate(${pos.x}px, ${pos.y}px)`,
                      }
                    : { opacity: 0 }
                }
              />
            ) : (
              <span className="pim-empty">
                <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8.5" r="3.8" /><path d="M4.5 20c.9-3.6 3.9-5.6 7.5-5.6s6.6 2 7.5 5.6" /></svg>
                {t.empty}
              </span>
            )}
          </div>

          {src && <p className="pim-hint">{t.hint}</p>}

          {name && (
            <p className="pim-file" dir="ltr" title={name}>
              <span className="pim-file-name">{shortName(name)}</span>
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h7l5 5v13H7z" /><path d="M14 3v5h5" /></svg>
            </p>
          )}

          {src && (
            <div className="pim-zoom">
              <button type="button" onClick={() => changeZoom(zoom + 0.25)} aria-label={t.zoomIn}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M20 20l-4.9-4.9M10.5 7.8v5.4M7.8 10.5h5.4" /></svg>
              </button>
              <input
                type="range"
                dir="rtl"
                min="1"
                max={MAX_ZOOM}
                step="0.01"
                value={zoom}
                onChange={(e) => changeZoom(parseFloat(e.target.value))}
                style={{ '--p': `${pct}%` }}
                aria-label={t.hint}
              />
              <button type="button" onClick={() => changeZoom(zoom - 0.25)} aria-label={t.zoomOut}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="M20 20l-4.9-4.9M7.8 10.5h5.4" /></svg>
              </button>
            </div>
          )}

          <div className="pim-actions">
            <button type="button" className="pim-btn pim-btn-outline" onClick={() => fileRef.current?.click()} disabled={busy}>
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V4M8 8l4-4 4 4" /><path d="M4 14v5h16v-5" /></svg>
              {t.choose}
            </button>
            {src && (
              <button type="button" className="pim-btn pim-btn-danger" onClick={removeImage} disabled={busy}>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18" /></svg>
                {t.remove}
              </button>
            )}
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={pickFile} />
          </div>

          {error && <p className="pim-error" role="alert">{error}</p>}
        </div>

        <footer className="pim-foot">
          <button type="button" className="pim-save" onClick={save} disabled={busy}>
            {busy ? t.saving : t.save}
          </button>
        </footer>
      </div>
    </div>
  );
}
'''

FILES[FRONT / "components/ThemeToggle.js"] = r'''"use client";

import { useEffect, useState } from 'react';

const KEY = 'theme';

function apply(theme) {
  const root = document.documentElement;
  root.dataset.theme = theme;
  root.style.colorScheme = theme;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', theme === 'dark' ? '#080c1a' : '#f6f7fb');
}

export default function ThemeToggle() {
  const [theme, setTheme] = useState(null); // null until mounted (avoids hydration mismatch)

  useEffect(() => {
    setTheme(document.documentElement.dataset.theme === 'light' ? 'light' : 'dark');

    // Follow the OS only while the user has not chosen manually.
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onSystem = (e) => {
      let saved = null;
      try { saved = localStorage.getItem(KEY); } catch {}
      if (saved === 'light' || saved === 'dark') return;
      const next = e.matches ? 'dark' : 'light';
      apply(next);
      setTheme(next);
    };
    mq.addEventListener('change', onSystem);

    // Keep multiple tabs in sync.
    const onStorage = (e) => {
      if (e.key === KEY && (e.newValue === 'light' || e.newValue === 'dark')) {
        apply(e.newValue);
        setTheme(e.newValue);
      }
    };
    window.addEventListener('storage', onStorage);

    return () => {
      mq.removeEventListener('change', onSystem);
      window.removeEventListener('storage', onStorage);
    };
  }, []);

  function toggle(e) {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem(KEY, next); } catch {}

    const commit = () => { apply(next); setTheme(next); };
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (!document.startViewTransition || reduce) {
      commit();
      return;
    }

    // Circular reveal that grows from the button.
    const r = e.currentTarget.getBoundingClientRect();
    const x = r.left + r.width / 2;
    const y = r.top + r.height / 2;
    const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));

    const t = document.startViewTransition(commit);
    t.ready.then(() => {
      document.documentElement.animate(
        { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
        { duration: 520, easing: 'cubic-bezier(.4, 0, .2, 1)', pseudoElement: '::view-transition-new(root)' }
      );
    }).catch(() => {});
  }

  const isDark = theme === 'dark';
  const label = theme === null ? 'Toggle theme' : isDark ? 'Switch to light mode' : 'Switch to dark mode';

  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      aria-label={label}
      title={label}
      aria-pressed={theme === null ? undefined : isDark}
    >
      <svg className="theme-ico" viewBox="0 0 24 24" aria-hidden="true">
        <defs>
          <mask id="theme-moon-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">
            <rect width="24" height="24" fill="#fff" />
            <circle className="moon-cut" cx="12" cy="12" r="7" fill="#000" />
          </mask>
        </defs>
        <g mask="url(#theme-moon-mask)">
          <circle className="sun-core" cx="12" cy="12" r="5" fill="currentColor" />
        </g>
        <g className="sun-rays" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
          <path d="M12 1.5v2.2" />
          <path d="M12 20.3v2.2" />
          <path d="M1.5 12h2.2" />
          <path d="M20.3 12h2.2" />
          <path d="M4.6 4.6l1.6 1.6" />
          <path d="M17.8 17.8l1.6 1.6" />
          <path d="M4.6 19.4l1.6-1.6" />
          <path d="M17.8 6.2l1.6-1.6" />
        </g>
      </svg>
    </button>
  );
}
'''

FILES[FRONT / "components/auth/PasswordField.js"] = r'''"use client";

import SecretField from './SecretField';

// Keeps existing imports (LoginForm, RegisterForm, PasswordForm) working unchanged.
export default function PasswordField(props) {
  return <SecretField {...props} />;
}
'''

FILES[FRONT / "components/auth/SecretField.js"] = r'''"use client";

import { useState } from 'react';
import './secret-field.css';

/**
 * Masked input with an animated eye toggle (no "Show"/"Hide" text).
 * Use for passwords and for the National ID number.
 *
 *   <SecretField id="national_id" name="national_id" label="الرقم القومي"
 *                inputMode="numeric" digitsOnly maxLength={14} />
 */
export default function SecretField({
  id,
  name,
  label,
  autoComplete,
  error,
  hint,
  minLength,
  maxLength,
  inputMode,
  pattern,
  digitsOnly = false,
  required = true,
  defaultValue,
  showLabel = 'Show',
  hideLabel = 'Hide',
}) {
  const [shown, setShown] = useState(false);
  const describedBy = error ? `${id}-err` : hint ? `${id}-hint` : undefined;

  return (
    <div className="fld">
      <label htmlFor={id}>{label}</label>
      <div className="pw">
        <input
          id={id}
          name={name}
          type={shown ? 'text' : 'password'}
          autoComplete={autoComplete}
          required={required}
          minLength={minLength}
          maxLength={maxLength}
          inputMode={inputMode}
          pattern={pattern}
          defaultValue={defaultValue}
          onInput={
            digitsOnly
              ? (e) => {
                  e.currentTarget.value = e.currentTarget.value.replace(/\D/g, '');
                }
              : undefined
          }
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={describedBy}
        />
        <button
          type="button"
          className={`eye${shown ? ' is-open' : ''}`}
          onClick={() => setShown((v) => !v)}
          aria-pressed={shown}
          aria-label={shown ? hideLabel : showLabel}
          title={shown ? hideLabel : showLabel}
        >
          <svg className="eye-ico" viewBox="0 0 24 24" aria-hidden="true">
            <path className="eye-lid" d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" />
            <circle className="eye-pupil" cx="12" cy="12" r="3" />
            <path className="eye-slash" d="M4 4l16 16" pathLength="1" />
          </svg>
        </button>
      </div>
      {error ? (
        <p className="err" id={`${id}-err`}>{error}</p>
      ) : hint ? (
        <p className="hint" id={`${id}-hint`}>{hint}</p>
      ) : null}
    </div>
  );
}
'''

FILES[FRONT / "components/auth/secret-field.css"] = r'''/* Eye toggle: masked = slashed, thin, slightly slanted ("light italic"); shown = open, regular weight */
.pw input { padding-inline-end: 52px; }

.pw .eye {
  position: absolute;
  inset-inline-end: 8px;
  top: 50%;
  translate: 0 -50%;
  width: 36px;
  height: 36px;
  padding: 0;
  display: grid;
  place-items: center;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: var(--muted);
  cursor: pointer;
  transition: color .2s ease, background-color .2s ease, transform .15s ease;
}
.pw .eye:hover { color: var(--text); background: color-mix(in srgb, var(--text) 8%, transparent); }
.pw .eye:active { transform: scale(.9); }
.pw .eye:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.pw .eye.is-open { color: var(--accent); }

.eye-ico {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-linecap: round;
  stroke-linejoin: round;
  transform-origin: 50% 50%;
  transition: transform .4s cubic-bezier(.2, .8, .2, 1), stroke-width .3s ease;
}

/* masked (hide state): light weight + italic slant */
.eye:not(.is-open) .eye-ico { stroke-width: 1.35; transform: skewX(-12deg); }
.eye.is-open .eye-ico { stroke-width: 1.9; transform: none; }

.eye-lid {
  transform-origin: 50% 50%;
  transition: transform .4s cubic-bezier(.2, .8, .2, 1);
}
.eye:not(.is-open) .eye-lid { transform: scaleY(.8); }

.eye-pupil {
  transform-origin: 12px 12px;
  transition: transform .35s cubic-bezier(.2, .8, .2, 1), opacity .3s ease;
}
.eye:not(.is-open) .eye-pupil { transform: scale(.55); opacity: .65; }

/* slash draws in / out */
.eye-slash {
  stroke-dasharray: 1;
  transition: stroke-dashoffset .35s ease, opacity .2s ease;
}
.eye:not(.is-open) .eye-slash { stroke-dashoffset: 0; opacity: 1; }
.eye.is-open .eye-slash { stroke-dashoffset: 1; opacity: 0; }

@media (prefers-reduced-motion: reduce) {
  .eye-ico, .eye-lid, .eye-pupil, .eye-slash, .pw .eye { transition: none; }
}
'''

FILES[FRONT / "components/profile-image-modal.css"] = r'''.pim-backdrop {
  --pim-primary: #0a37a6;
  --pim-primary-hover: #0c43c9;
  --pim-surface: #ffffff;
  --pim-text: #0f172a;
  --pim-muted: #8a93a8;
  --pim-line: #e6e9f2;
  --pim-track: #e3e6ef;
  --pim-danger: #e11d48;
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(8, 12, 26, .55);
  backdrop-filter: blur(3px);
  animation: pim-fade .2s ease;
}
:root:not([data-theme="light"]) .pim-backdrop {
  --pim-primary: #3b6cf6;
  --pim-primary-hover: #5b84f8;
  --pim-surface: #0e1328;
  --pim-text: #e8ecfb;
  --pim-muted: #8c96b8;
  --pim-line: #232a4a;
  --pim-track: #272e50;
  --pim-danger: #fb7185;
}

.pim-dialog {
  width: 100%;
  max-width: 560px;
  border-radius: 20px;
  background: var(--pim-surface);
  color: var(--pim-text);
  border: 1px solid var(--pim-line);
  box-shadow: 0 40px 100px -30px rgba(0, 0, 0, .55);
  animation: pim-pop .28s cubic-bezier(.2, .8, .2, 1);
}

.pim-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 0 22px;
  padding: 18px 0 14px;
  border-bottom: 1px solid var(--pim-line);
}
.pim-head h2 { margin: 0; font-size: 1.05rem; font-weight: 600; }

.pim-x {
  width: 32px; height: 32px; padding: 0; display: grid; place-items: center;
  border: 0; border-radius: 50%; background: none; color: var(--pim-text); cursor: pointer;
  transition: background-color .2s ease, transform .2s ease;
}
.pim-x:hover { background: color-mix(in srgb, var(--pim-text) 8%, transparent); transform: rotate(90deg); }
.pim-x svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }

.pim-body { display: flex; flex-direction: column; align-items: center; gap: 12px; padding: 22px 22px 8px; }

/* The crop frame */
.pim-frame {
  position: relative;
  overflow: hidden;
  border-radius: 22px;
  border: 2px solid var(--pim-primary);
  background: color-mix(in srgb, var(--pim-primary) 8%, var(--pim-surface));
  box-shadow: 0 0 0 4px color-mix(in srgb, var(--pim-primary) 16%, transparent), 0 14px 34px -14px rgba(10, 55, 166, .55);
  cursor: grab;
  touch-action: none;
  user-select: none;
  outline: none;
}
.pim-frame.is-dragging { cursor: grabbing; }
.pim-frame.is-empty { cursor: default; }
.pim-frame:focus-visible { box-shadow: 0 0 0 4px color-mix(in srgb, var(--pim-primary) 40%, transparent); }
.pim-frame img {
  position: absolute;
  left: 50%;
  top: 50%;
  max-width: none;
  pointer-events: none;
  will-change: transform;
}
.pim-empty { position: absolute; inset: 0; display: grid; place-content: center; justify-items: center; gap: 8px; color: var(--pim-muted); font-size: .85rem; }
.pim-empty svg { width: 54px; height: 54px; fill: none; stroke: currentColor; stroke-width: 1.4; stroke-linecap: round; }

.pim-hint { margin: 2px 0 0; font-size: .78rem; color: var(--pim-muted); }

.pim-file { display: flex; align-items: center; gap: 6px; max-width: 100%; margin: 0; font-size: .82rem; color: var(--pim-text); opacity: .85; }
.pim-file-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 300px; }
.pim-file svg { flex: none; width: 14px; height: 14px; fill: none; stroke: var(--pim-muted); stroke-width: 1.8; stroke-linejoin: round; }

/* Zoom row */
.pim-zoom { display: flex; align-items: center; gap: 10px; width: 240px; color: var(--pim-muted); }
.pim-zoom button { flex: none; width: 24px; height: 24px; padding: 0; display: grid; place-items: center; border: 0; background: none; color: inherit; cursor: pointer; border-radius: 6px; transition: color .2s ease; }
.pim-zoom button:hover { color: var(--pim-primary); }
.pim-zoom button svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 1.8; stroke-linecap: round; }

.pim-zoom input[type="range"] {
  flex: 1;
  height: 18px;
  margin: 0;
  background: transparent;
  appearance: none;
  -webkit-appearance: none;
  cursor: pointer;
}
.pim-zoom input[type="range"]::-webkit-slider-runnable-track {
  height: 6px; border-radius: 999px;
  background: linear-gradient(to left, var(--pim-primary) var(--p), var(--pim-track) var(--p));
}
.pim-zoom input[type="range"]::-moz-range-track { height: 6px; border-radius: 999px; background: var(--pim-track); }
.pim-zoom input[type="range"]::-moz-range-progress { height: 6px; border-radius: 999px; background: var(--pim-primary); }
.pim-zoom input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 16px; height: 16px; margin-top: -5px; border-radius: 50%;
  background: var(--pim-primary); border: 2px solid var(--pim-surface);
  box-shadow: 0 0 0 1px var(--pim-primary), 0 2px 6px rgba(0, 0, 0, .3);
  transition: transform .15s ease;
}
.pim-zoom input[type="range"]::-moz-range-thumb {
  width: 12px; height: 12px; border-radius: 50%;
  background: var(--pim-primary); border: 2px solid var(--pim-surface);
  box-shadow: 0 0 0 1px var(--pim-primary);
}
.pim-zoom input[type="range"]:active::-webkit-slider-thumb { transform: scale(1.2); }
.pim-zoom input[type="range"]:focus-visible { outline: 2px solid var(--pim-primary); outline-offset: 3px; border-radius: 6px; }

/* Buttons under the preview */
.pim-actions { display: flex; align-items: center; justify-content: center; gap: 10px; margin-top: 4px; }
.pim-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 7px 14px; border-radius: 9px; font: inherit; font-size: .85rem; font-weight: 500;
  background: transparent; cursor: pointer;
  transition: background-color .2s ease, color .2s ease, transform .15s ease;
}
.pim-btn:active { transform: scale(.96); }
.pim-btn:disabled { opacity: .6; cursor: not-allowed; }
.pim-btn svg { width: 15px; height: 15px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.pim-btn-outline { border: 1px solid var(--pim-primary); color: var(--pim-primary); }
.pim-btn-outline:hover { background: color-mix(in srgb, var(--pim-primary) 10%, transparent); }
.pim-btn-danger { border: 1px solid var(--pim-danger); color: var(--pim-danger); }
.pim-btn-danger:hover { background: color-mix(in srgb, var(--pim-danger) 10%, transparent); }

.pim-error { margin: 4px 0 0; font-size: .82rem; color: var(--pim-danger); text-align: center; }

.pim-foot { padding: 14px 22px 22px; }
.pim-save {
  width: 100%; padding: 13px; border: 0; border-radius: 10px;
  background: var(--pim-primary); color: #fff; font: inherit; font-weight: 700; font-size: .95rem; cursor: pointer;
  transition: background-color .2s ease, transform .15s ease;
}
.pim-save:hover:not(:disabled) { background: var(--pim-primary-hover); }
.pim-save:active:not(:disabled) { transform: scale(.99); }
.pim-save:disabled { opacity: .7; cursor: progress; }
.pim-btn:focus-visible, .pim-save:focus-visible, .pim-x:focus-visible, .pim-zoom button:focus-visible { outline: 2px solid var(--pim-primary); outline-offset: 2px; }

@keyframes pim-fade { from { opacity: 0; } }
@keyframes pim-pop { from { opacity: 0; transform: translateY(10px) scale(.97); } }

@media (prefers-reduced-motion: reduce) {
  .pim-backdrop, .pim-dialog { animation: none; }
  .pim-x, .pim-btn, .pim-save { transition: none; }
}
'''

for path, content in FILES.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".prepatch"))
        print(f"backup  {path}.prepatch")
    path.write_text(content, encoding="utf-8")
    print(f"write   {path}")

print("\nDone. Restart the dev server:  cd jobs-frontend && npm run dev")
