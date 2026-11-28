"use client";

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
