"use client";

import { useEffect, useRef } from 'react';
import Icon from './Icon';

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled])';

export default function Modal({ title, onClose, onSubmit, busy = false, footer, children }) {
  const ref = useRef(null);
  const closeRef = useRef(onClose);
  const busyRef = useRef(busy);
  closeRef.current = onClose;
  busyRef.current = busy;

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const root = ref.current;
    root?.querySelector('input:not([type=hidden]):not([type=checkbox]),select,textarea')?.focus();

    const onKey = (e) => {
      if (e.key === 'Escape' && !busyRef.current) { closeRef.current(); return; }
      if (e.key !== 'Tab' || !root) return;
      const items = [...root.querySelectorAll(FOCUSABLE)];
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.body.style.overflow = prev;
    };
  }, []);

  const content = (
    <>
      <div className="pf-modal-body">{children}</div>
      {footer && <div className="pf-modal-foot">{footer}</div>}
    </>
  );

  return (
    <div className="pf-backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget && !busy) onClose(); }}>
      <div className="pf-modal" role="dialog" aria-modal="true" aria-labelledby="pf-modal-title" ref={ref}>
        <header className="pf-modal-head">
          <h2 id="pf-modal-title">{title}</h2>
          <button type="button" className="pf-icon-btn" onClick={onClose} disabled={busy} aria-label="إغلاق">
            <Icon name="x" />
          </button>
        </header>
        {onSubmit ? <form onSubmit={onSubmit} noValidate>{content}</form> : content}
      </div>
    </div>
  );
}
