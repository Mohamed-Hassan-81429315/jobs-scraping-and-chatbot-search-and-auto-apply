"use client";

import { useEffect, useRef, useState } from 'react';
import ProfileImageModal from '../ProfileImageModal';
import { saveAvatarAction } from '../../app/auth/profile-actions';

/**
 * Mounted on /account/profile. It does not replace that page: it only takes over the clicks on the
 * "Change photo" and "Remove" buttons inside the card titled "Photo", so they use the same photo editor
 * and the same shared photo as /profile. CV upload, auto-fill and the details form are untouched.
 */

const CHANGE = /^(change|upload|add|edit)\s+(profile\s+)?(photo|picture|image)$/i;
const REMOVE = /^(remove|delete)(\s+(profile\s+)?(photo|picture|image))?$/i;
const TITLE = /^(profile\s+)?(photo|picture|image)$/i;
const norm = (s) => (s || '').replace(/\s+/g, ' ').trim();

/** The card (ancestor) whose title is "Photo", or null when the button is somewhere else. */
function photoCard(el) {
  let n = el.parentElement;
  for (let i = 0; i < 10 && n && n !== document.body; i += 1, n = n.parentElement) {
    const h = n.querySelector('h1,h2,h3,h4,legend');
    if (h) return TITLE.test(norm(h.textContent)) ? n : null;
    const first = n.firstElementChild;
    if (first && TITLE.test(norm(first.textContent))) return n;
  }
  return null;
}

const blobToDataURL = (blob) =>
  new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(r.result);
    r.onerror = () => reject(new Error('read'));
    r.readAsDataURL(blob);
  });

async function imageToDataURL(src) {
  try {
    const res = await fetch(src, { credentials: 'same-origin' });
    if (!res.ok) return null;
    return await blobToDataURL(await res.blob());
  } catch {
    return null;
  }
}

export default function AccountPhotoBridge() {
  const [open, setOpen] = useState(false);
  const [initial, setInitial] = useState(null);
  const busy = useRef(false);

  async function commit(dataUrl) {
    const res = await saveAvatarAction(dataUrl);
    if (!res.ok) throw new Error(res.error);
    window.location.reload(); // the page, the header and /profile all read the same saved photo
  }

  useEffect(() => {
    const onClick = (e) => {
      const btn = e.target instanceof Element ? e.target.closest('button, label, a, [role="button"]') : null;
      if (!btn) return;

      const text = norm(btn.textContent);
      const isChange = CHANGE.test(text);
      const isRemove = REMOVE.test(text);
      if (!isChange && !isRemove) return;

      const card = photoCard(btn);
      if (!card) return;

      // Stop the page's own handler (and any file dialog) before it runs.
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      if (busy.current) return;

      if (isChange) {
        busy.current = true;
        const img = card.querySelector('img');
        const src = img ? img.currentSrc || img.src : null;
        (src ? imageToDataURL(src) : Promise.resolve(null)).then((data) => {
          setInitial(data);
          setOpen(true);
          busy.current = false;
        });
      } else if (window.confirm('حذف الصورة الشخصية؟')) {
        busy.current = true;
        commit(null).catch(() => {
          busy.current = false;
          window.alert('تعذر حذف الصورة. حاول مرة أخرى.');
        });
      }
    };

    document.addEventListener('click', onClick, true);
    return () => document.removeEventListener('click', onClick, true);
  }, []);

  async function onSave(file) {
    if (file === undefined) return; // unchanged
    const dataUrl = file ? await blobToDataURL(file) : null;
    await commit(dataUrl); // reloads on success; a thrown error shows inside the modal
  }

  return <ProfileImageModal open={open} onClose={() => setOpen(false)} initialSrc={initial} onSave={onSave} />;
}
