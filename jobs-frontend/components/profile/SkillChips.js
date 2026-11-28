"use client";

import { useState } from 'react';
import { useT } from '../../lib/i18n/client';

const split = (t) => t.split(/[,\n;،]+/).map((s) => s.trim()).filter(Boolean);

const CSS = `
.sk-box{display:flex;flex-wrap:wrap;gap:10px;margin:2px 0 12px;min-height:38px}
.sk-chip{--sk:var(--accent,#4fd1c5);display:inline-flex;align-items:center;gap:8px;padding:7px 8px 7px 15px;border-radius:999px;border:1px solid color-mix(in srgb,var(--sk) 45%,transparent);background:color-mix(in srgb,var(--sk) 9%,transparent);color:var(--sk);font-size:14px;line-height:1.2;animation:sk-pop .35s cubic-bezier(.3,1.5,.5,1) both;animation-delay:var(--d,0ms)}
.sk-x{all:unset;box-sizing:border-box;display:grid;place-items:center;width:20px;height:20px;border-radius:50%;cursor:pointer;color:inherit;position:relative}
.sk-x svg{width:18px;height:18px}
.sk-x .sk-close{position:absolute;inset:0;display:grid;place-items:center;opacity:0;font-size:15px;line-height:1;border-radius:50%;background:color-mix(in srgb,var(--sk) 25%,transparent);transition:opacity .15s}
.sk-x:hover .sk-close,.sk-x:focus-visible .sk-close{opacity:1}
.sk-x:focus-visible{outline:2px solid var(--sk);outline-offset:2px}
@keyframes sk-pop{from{transform:scale(.6);opacity:0}}
@media (prefers-reduced-motion:reduce){.sk-chip{animation-duration:.01ms}}
`;

export default function SkillChips({ value, onChange, error }) {
  const [draft, setDraft] = useState('');
  const t = useT();
  const list = split(value || '');

  function commit(raw) {
    const incoming = split(raw);
    if (!incoming.length) return;
    const seen = new Set(list.map((s) => s.toLowerCase()));
    const next = [...list];
    for (const s of incoming) {
      if (!seen.has(s.toLowerCase())) { seen.add(s.toLowerCase()); next.push(s); }
    }
    onChange(next.join(', '));
    setDraft('');
  }

  function remove(i) {
    onChange(list.filter((_, k) => k !== i).join(', '));
  }

  function onKeyDown(e) {
    if (e.key === 'Enter' || e.key === ',' || e.key === '،') {
      e.preventDefault();
      commit(draft);
    } else if (e.key === 'Backspace' && !draft && list.length) {
      remove(list.length - 1);
    }
  }

  return (
    <div className="fld">
      <style dangerouslySetInnerHTML={{ __html: CSS }} />
      <label htmlFor="skill-draft">{t('Skills')}</label>
      <div className="sk-box" aria-live="polite">
        {list.map((s, i) => (
          <span className="sk-chip" key={s.toLowerCase()} dir="auto" style={{ '--d': `${Math.min(i, 12) * 45}ms` }}>
            {s}
            <button type="button" className="sk-x" onClick={() => remove(i)} aria-label={t('Remove {name}', { name: s })}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <circle cx="12" cy="12" r="8.5" /><path d="M8.5 12.3l2.4 2.4 4.6-5" />
              </svg>
              <span className="sk-close" aria-hidden="true">×</span>
            </button>
          </span>
        ))}
      </div>
      <input
        id="skill-draft" value={draft} maxLength={40} placeholder={t('Type a skill and press Enter')}
        onChange={(e) => setDraft(e.target.value)} onKeyDown={onKeyDown} onBlur={() => commit(draft)}
        aria-invalid={error ? 'true' : undefined}
      />
      {error ? <p className="err">{error}</p> : <p className="hint">{t('Press Enter or comma to add. Click the check on a skill to remove it.')}</p>}
    </div>
  );
}
