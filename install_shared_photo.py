#!/usr/bin/env python3
"""
ONE shared profile photo for: the header menu, /account/profile and /profile.

  - Backend: ProfileController now reads/writes the SAME photo column on `users` that the header and
    /account/profile already use (same disk, folder and value format as the value already stored).
    New helper: app/Support/SharedPhoto.php
  - /profile: shows that photo, saves to it, and refreshes the header.
  - /account/profile: the "Change photo" and "Remove" buttons in the Photo card open the same photo editor
    (drag + zoom) and save to the same photo. CV upload, auto-fill and the details form are not touched.

Prerequisite: install_profile.py was run.   Run:  python3 install_shared_photo.py
Backups: <name>.prepatch (created once, never overwritten).
"""
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(".")
BACK = ROOT / "jobs-backend"
FRONT = ROOT / "jobs-frontend"

if not (BACK / "app/Http/Controllers/ProfileController.php").exists():
    sys.exit("Run install_profile.py first (this builds on it), from the project root.")

CANDIDATES = [
    "avatar_path", "avatar_url", "avatar", "profile_photo_path", "profile_photo_url", "profile_photo",
    "photo_path", "photo_url", "photo", "profile_image", "profile_picture", "image", "picture",
]

# ---- what does the users table call the photo column? (informational) ----
found = {}
for mig in list((BACK / "database/migrations").glob("*.php")) + list((ROOT / "database/migrations").glob("*.php")):
    text = mig.read_text(encoding="utf-8", errors="ignore")
    if "users" not in text:
        continue
    for col in CANDIDATES:
        if re.search(r"""['"]%s['"]""" % col, text):
            found.setdefault(col, mig.name)
print("Photo column check (database/migrations):")
if found:
    for col, mig in found.items():
        print(f"  found   users.{col}   ({mig})")
else:
    print("  NOT FOUND. The shared photo needs a column such as avatar_path / avatar / photo on `users`.")
    print("  The install continues, but /profile will keep its own photo until that column exists.")
print()

FILES = {}

FILES[BACK / "app/Http/Controllers/ProfileController.php"] = r'''<?php

namespace App\Http\Controllers;

use App\Models\Profile;
use App\Models\User;
use App\Support\SharedPhoto;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Str;
use Illuminate\Validation\ValidationException;

class ProfileController extends Controller
{
    private const MAX_AVATAR_BYTES = 3000000;

    /** Repeatable sections and the rules for each item's fields. */
    private const LISTS = [
        'experience' => [
            'title' => 'required|string|max:120',
            'company' => 'required|string|max:120',
            'location' => 'nullable|string|max:120',
            'from' => 'nullable|date_format:Y-m',
            'to' => 'nullable|date_format:Y-m',
            'current' => 'nullable|boolean',
            'description' => 'nullable|string|max:2000',
        ],
        'education' => [
            'degree' => 'nullable|string|max:60',
            'school' => 'required|string|max:160',
            'field' => 'nullable|string|max:160',
            'from' => 'nullable|digits:4',
            'to' => 'nullable|digits:4',
            'grade' => 'nullable|string|max:60',
        ],
        'courses' => [
            'title' => 'required|string|max:160',
            'provider' => 'nullable|string|max:160',
            'date' => 'nullable|date_format:Y-m',
        ],
        'certificates' => [
            'title' => 'required|string|max:160',
            'issuer' => 'nullable|string|max:160',
            'date' => 'nullable|date_format:Y-m',
            'url' => 'nullable|url:http,https|max:300',
        ],
        'projects' => [
            'title' => 'required|string|max:160',
            'url' => 'nullable|url:http,https|max:300',
            'date' => 'nullable|date_format:Y-m',
            'description' => 'nullable|string|max:2000',
        ],
    ];

    public function show(Request $request): JsonResponse
    {
        $user = $request->user();

        return response()->json(['profile' => $this->present($this->ensure($user), $user)]);
    }

    public function update(Request $request): JsonResponse
    {
        $v = $request->validate($this->rules());
        $user = $request->user();

        $profile = $this->ensure($user);
        $profile->data = $v['data'];
        if (array_key_exists('is_public', $v)) {
            $profile->is_public = (bool) $v['is_public'];
        }
        $profile->save();

        return response()->json(['profile' => $this->present($profile, $user)]);
    }

    /** Save or remove the ONE photo shared by the header, /account/profile and /profile. */
    public function avatar(Request $request): JsonResponse
    {
        $v = $request->validate(['avatar' => ['nullable', 'string', 'max:4500000']]);
        $avatar = $v['avatar'] ?? null;
        $user = $request->user();

        $raw = null;
        $mime = null;
        if ($avatar !== null) {
            if (!preg_match('#^data:(image/(?:jpeg|png|webp));base64,#', substr($avatar, 0, 40), $m)) {
                throw ValidationException::withMessages(['avatar' => ['Unsupported image type.']]);
            }
            $mime = $m[1];
            $raw = base64_decode(substr($avatar, strlen($m[0])), true);
            if ($raw === false || strlen($raw) > self::MAX_AVATAR_BYTES || @getimagesizefromstring($raw) === false) {
                throw ValidationException::withMessages(['avatar' => ['Invalid image.']]);
            }
        }

        $profile = $this->ensure($user);

        $shared = false;
        try {
            $shared = SharedPhoto::write($user, $raw, $mime);
        } catch (\Throwable $e) {
            report($e);
        }

        // With a shared column, profiles.avatar is only a fallback and is cleared to avoid a stale copy.
        $profile->avatar = $shared ? null : $avatar;
        $profile->save();

        $user->refresh();

        return response()->json(['avatar' => SharedPhoto::read($user) ?? $profile->avatar]);
    }

    /** Read-only profile for the share link. Private data is removed. */
    public function publicShow(string $slug): JsonResponse
    {
        $profile = Profile::with('user')->where('slug', $slug)->where('is_public', true)->first();
        abort_if(!$profile, 404);

        $data = $profile->data ?? [];
        $personal = $data['personal'] ?? [];

        if (!empty($personal['birth_date'])) {
            try {
                $personal['age'] = Carbon::parse($personal['birth_date'])->age;
            } catch (\Throwable) {
            }
        }
        unset($personal['birth_date'], $personal['expected_salary'], $personal['salary_currency']);
        $data['personal'] = $personal;

        return response()->json([
            'profile' => [
                'slug' => $profile->slug,
                'is_public' => true,
                'data' => $data,
                'avatar' => SharedPhoto::read($profile->user) ?? $profile->avatar,
            ],
        ]);
    }

    // ---------------------------------------------------------------

    private function rules(): array
    {
        $rules = [
            'is_public' => ['sometimes', 'boolean'],
            'data' => ['required', 'array'],
            'data.name' => ['required', 'string', 'min:2', 'max:100'],
            'data.headline' => ['nullable', 'string', 'max:120'],
            'data.location' => ['nullable', 'string', 'max:120'],
            'data.summary' => ['nullable', 'string', 'max:3000'],

            'data.personal' => ['nullable', 'array'],
            'data.personal.birth_date' => ['nullable', 'date', 'before:today'],
            'data.personal.nationality' => ['nullable', 'string', 'max:60'],
            'data.personal.gender' => ['nullable', 'in:male,female'],
            'data.personal.marital_status' => ['nullable', 'in:single,married,divorced,widowed'],
            'data.personal.expected_salary' => ['nullable', 'integer', 'min:0', 'max:100000000'],
            'data.personal.salary_currency' => ['nullable', 'in:EGP,USD,SAR,AED,EUR'],

            'data.links' => ['nullable', 'array', 'max:8'],
            'data.links.*.type' => ['required', 'in:linkedin,github,website,twitter,facebook,behance,email,phone'],
            'data.links.*.value' => ['required', 'string', 'max:200'],

            'data.skills' => ['nullable', 'array', 'max:60'],
            'data.skills.*' => ['string', 'max:40'],
            'data.interests' => ['nullable', 'array', 'max:20'],
            'data.interests.*' => ['string', 'max:40'],
        ];

        foreach (self::LISTS as $list => $fields) {
            $rules["data.$list"] = ['nullable', 'array', 'max:30'];
            $rules["data.$list.*.id"] = ['required', 'string', 'max:40'];
            foreach ($fields as $field => $rule) {
                $rules["data.$list.*.$field"] = $rule;
            }
        }

        return $rules;
    }

    private function ensure(User $user): Profile
    {
        return Profile::firstOrCreate(
            ['user_id' => $user->id],
            [
                'slug' => $this->makeSlug($user->name),
                'is_public' => true,
                'data' => ['name' => $user->name],
            ]
        );
    }

    private function makeSlug(string $name): string
    {
        $base = Str::limit(Str::slug($name) ?: 'user', 40, '');
        do {
            $slug = $base . '-' . Str::lower(Str::random(6));
        } while (Profile::where('slug', $slug)->exists());

        return $slug;
    }

    private function present(Profile $p, ?User $user = null): array
    {
        return [
            'slug' => $p->slug,
            'is_public' => $p->is_public,
            'data' => $p->data ?? [],
            'avatar' => SharedPhoto::read($user) ?? $p->avatar,
        ];
    }
}
'''

FILES[BACK / "app/Support/SharedPhoto.php"] = r'''<?php

namespace App\Support;

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * One profile photo for the whole app.
 *
 * The header menu and /account/profile already read a photo column on the `users` table.
 * This class reads and writes that SAME column (same disk, same folder, same value format as
 * the value that is already stored), so a change made on either page shows up on the other.
 * If no such column exists, callers fall back to profiles.avatar.
 */
class SharedPhoto
{
    private const COLUMNS = [
        'avatar_path', 'avatar_url', 'avatar',
        'profile_photo_path', 'profile_photo_url', 'profile_photo',
        'photo_path', 'photo_url', 'photo',
        'profile_image', 'profile_picture', 'image', 'picture',
    ];

    private const MAX_EMBED = 1500000; // bytes; larger files are not inlined as data URLs

    private static ?array $cols = null;

    private static function columns(): array
    {
        return self::$cols ??= array_values(array_intersect(self::COLUMNS, Schema::getColumnListing('users')));
    }

    /** The users column that holds the photo (prefers one that is filled in for this user). */
    public static function column(User $user): ?string
    {
        $cols = self::columns();
        if (!$cols) {
            return null;
        }
        foreach ($cols as $c) {
            if (!empty($user->getAttribute($c))) {
                return $c;
            }
        }

        return $cols[0];
    }

    /** The current photo as a data URL, or null (no photo / not readable / too large). */
    public static function read(?User $user): ?string
    {
        if (!$user) {
            return null;
        }
        try {
            $col = self::column($user);
            if (!$col) {
                return null;
            }
            $value = trim((string) ($user->getAttribute($col) ?? ''));
            if ($value === '') {
                return null;
            }
            if (str_starts_with($value, 'data:image/')) {
                return $value;
            }
            $loc = self::locate($value);
            if (!$loc) {
                return null;
            }
            $disk = Storage::disk($loc[0]);
            if ($disk->size($loc[1]) > self::MAX_EMBED) {
                return null;
            }
            $mime = $disk->mimeType($loc[1]) ?: 'image/jpeg';
            if (!str_starts_with($mime, 'image/')) {
                return null;
            }

            return 'data:' . $mime . ';base64,' . base64_encode($disk->get($loc[1]));
        } catch (\Throwable $e) {
            report($e);

            return null;
        }
    }

    /**
     * Save (or remove, when $raw is null) the photo in the shared column.
     * Returns false when there is no shared column, so the caller can use its own store.
     */
    public static function write(User $user, ?string $raw, ?string $mime): bool
    {
        $col = self::column($user);
        if (!$col) {
            return false;
        }

        $old = trim((string) ($user->getAttribute($col) ?? ''));
        $oldLoc = ($old !== '' && !str_starts_with($old, 'data:')) ? self::locate($old) : null;

        if ($raw === null) {
            if ($oldLoc) {
                self::forget($oldLoc);
            }
            DB::table('users')->where('id', $user->id)->update([$col => null]);

            return true;
        }

        // Copy the style of the value already stored (this user's, else another user's).
        $ref = $old !== '' ? $old : self::sample($col, (int) $user->id);
        $refLoc = ($ref === $old)
            ? $oldLoc
            : (($ref !== '' && !str_starts_with($ref, 'data:')) ? self::locate($ref) : null);

        if (str_starts_with($ref, 'data:')) {
            $value = 'data:' . $mime . ';base64,' . base64_encode($raw);
        } else {
            $disk = $refLoc[0] ?? 'public';
            $dir = $refLoc ? trim(str_replace('\\', '/', dirname($refLoc[1])), './') : 'avatars';
            $ext = ['image/jpeg' => 'jpg', 'image/png' => 'png', 'image/webp' => 'webp'][$mime] ?? 'jpg';
            $path = ($dir !== '' ? $dir . '/' : '') . $user->id . '-' . Str::lower(Str::random(12)) . '.' . $ext;

            Storage::disk($disk)->put($path, $raw);

            $prefix = '';
            if ($refLoc && str_ends_with($ref, $refLoc[1])) {
                $prefix = substr($ref, 0, -strlen($refLoc[1])); // keeps "/storage/", "https://host/storage/", ...
            }
            $value = $prefix . $path;

            if ($oldLoc && $oldLoc[1] !== $path) {
                self::forget($oldLoc);
            }
        }

        DB::table('users')->where('id', $user->id)->update([$col => $value]);

        return true;
    }

    // ------------------------------------------------------------------

    private static function forget(array $loc): void
    {
        try {
            Storage::disk($loc[0])->delete($loc[1]);
        } catch (\Throwable) {
        }
    }

    private static function sample(string $col, int $exceptId): string
    {
        try {
            return (string) (DB::table('users')
                ->where('id', '!=', $exceptId)
                ->whereNotNull($col)
                ->where($col, '!=', '')
                ->orderByDesc('id')
                ->value($col) ?? '');
        } catch (\Throwable) {
            return '';
        }
    }

    private static function disks(): array
    {
        $out = [];
        foreach (array_keys((array) config('filesystems.disks')) as $name) {
            if (config("filesystems.disks.$name.driver") === 'local') {
                $out[] = $name;
            }
        }
        usort($out, fn ($a, $b) => ($b === 'public') <=> ($a === 'public'));

        return $out;
    }

    /** Find which local disk holds a stored value (path, "/storage/..." path or full URL). */
    private static function locate(string $value): ?array
    {
        $path = parse_url($value, PHP_URL_PATH);
        $path = urldecode(ltrim(is_string($path) && $path !== '' ? $path : $value, '/'));

        $variants = array_values(array_unique(array_filter([
            $path,
            preg_replace('#^(storage|public|api)/#', '', $path),
            preg_replace('#^storage/app/(public/)?#', '', $path),
        ])));

        foreach (self::disks() as $disk) {
            foreach ($variants as $p) {
                try {
                    if (Storage::disk($disk)->exists($p)) {
                        return [$disk, $p];
                    }
                } catch (\Throwable) {
                }
            }
        }

        return null;
    }
}
'''

FILES[FRONT / "app/account/profile/layout.js"] = r'''import AccountPhotoBridge from '../../../components/profile/AccountPhotoBridge';

// Wraps the existing /account/profile page; the page itself is not modified.
export default function AccountProfileLayout({ children }) {
  return (
    <>
      {children}
      <AccountPhotoBridge />
    </>
  );
}
'''

FILES[FRONT / "app/profile/page.js"] = r'''import { redirect } from 'next/navigation';
import { Cairo } from 'next/font/google';
import { api, getToken, getUser } from '../../lib/auth';
import ProfileView from '../../components/profile/ProfileView';

const cairo = Cairo({ subsets: ['arabic', 'latin'], variable: '--font-ar', display: 'swap' });

export const metadata = {
  title: 'ملفي الشخصي',
  robots: { index: false, follow: false },
  alternates: { canonical: '/profile' },
};

// Same photo the header menu shows (field name differs between projects, so try the usual ones).
const PHOTO_KEYS = ['avatar_url', 'avatar', 'photo_url', 'photo', 'profile_photo_url', 'profile_photo', 'image', 'picture'];
const userPhoto = (user) => PHOTO_KEYS.map((k) => user?.[k]).find((v) => typeof v === 'string' && v) || null;

export default async function ProfilePage() {
  const user = await getUser();
  if (!user) redirect('/login?next=%2Fprofile');

  const token = await getToken();
  const res = await api('/profile', { token });

  if (res.status === 401) redirect('/login?next=%2Fprofile');

  const profile = res.ok ? { ...res.data.profile, avatar: res.data.profile.avatar || userPhoto(user) } : null;

  return (
    <main id="main" className={`pf-page ${cairo.variable}`} dir="rtl" lang="ar">
      {profile ? (
        <ProfileView initial={profile} editable />
      ) : (
        <div className="pf-card pf-error-card" role="alert">
          تعذر تحميل ملفك الشخصي الآن. تأكد أن الخادم يعمل ثم أعد تحميل الصفحة.
        </div>
      )}
    </main>
  );
}
'''

FILES[FRONT / "components/profile/AccountPhotoBridge.js"] = r'''"use client";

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
'''

FILES[FRONT / "components/profile/ProfileView.js"] = r'''"use client";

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
'''


def backup(path):
    bak = path.with_name(path.name + ".prepatch")
    if path.exists() and not bak.exists():
        shutil.copy2(path, bak)
        print(f"backup  {bak}")


account_dir = FRONT / "app/account/profile"
has_account_page = any((account_dir / f"page.{ext}").exists() for ext in ("js", "jsx", "ts", "tsx"))
account_layout = account_dir / "layout.js"

for path, content in FILES.items():
    if path == account_layout:
        if not has_account_page:
            print("warn    jobs-frontend/app/account/profile/page.* not found: /account/profile hook skipped")
            continue
        if path.exists() and "AccountPhotoBridge" not in path.read_text(encoding="utf-8", errors="ignore"):
            print(f"warn    {path} already exists: not overwritten. Add <AccountPhotoBridge /> to it:")
            print("          import AccountPhotoBridge from '../../../components/profile/AccountPhotoBridge';")
            continue
    path.parent.mkdir(parents=True, exist_ok=True)
    backup(path)
    path.write_text(content, encoding="utf-8")
    print(f"write   {path}")

print("""
Done. Restart both servers:
  cd jobs-backend && php artisan optimize:clear && php artisan serve --host=0.0.0.0
  cd jobs-frontend && npm run dev

Test: change the photo on /profile, open /account/profile (same photo), change it there,
reopen /profile (same photo), and check the header avatar after each change.
""")
