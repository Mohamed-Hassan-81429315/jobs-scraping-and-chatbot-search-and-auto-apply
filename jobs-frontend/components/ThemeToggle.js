"use client";

import { useEffect, useState } from 'react';
import { useT } from '../lib/i18n/client';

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
  const t = useT();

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
  const label = theme === null ? t('Toggle theme') : isDark ? t('Switch to light mode') : t('Switch to dark mode');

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
