#!/usr/bin/env python3
"""
Installs the job-seeker profile (run install_ui_upgrades.py first).

BACKEND   profiles table + model, ProfileController (show / update / avatar / public share link),
          routes/profile_api.php  (and one `require` line appended to routes/api.php)
FRONTEND  /profile  (editable, Arabic RTL)   /p/<slug>  (public share page with SEO + JSON-LD)
          header card, personal info + summary, experience, education, courses, certificates,
          projects, interests, skills, contact links, share menu, photo modal, "My profile" menu link

Run from the project root:  python3 install_profile.py
Existing files are backed up as <name>.prepatch.
"""
import pathlib
import shutil
import sys

ROOT = pathlib.Path(".")
BACK = ROOT / "jobs-backend"
FRONT = ROOT / "jobs-frontend"

if not (BACK / "artisan").exists() or not (FRONT / "app").exists():
    sys.exit("Run this from the project root (the folder that contains jobs-backend and jobs-frontend).")
if not (FRONT / "components" / "ProfileImageModal.js").exists():
    sys.exit("Run install_ui_upgrades.py first (it installs the photo modal and the theme toggle).")
if not (FRONT / "lib" / "auth.js").exists():
    sys.exit("jobs-frontend/lib/auth.js is missing. Run install_auth_brand.py first.")

FILES = {}

FILES[BACK / "app/Http/Controllers/ProfileController.php"] = r'''<?php

namespace App\Http\Controllers;

use App\Models\Profile;
use App\Models\User;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Str;
use Illuminate\Validation\ValidationException;

class ProfileController extends Controller
{
    private const MAX_AVATAR_BYTES = 500000;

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
        return response()->json(['profile' => $this->present($this->ensure($request->user()))]);
    }

    public function update(Request $request): JsonResponse
    {
        $v = $request->validate($this->rules());

        $profile = $this->ensure($request->user());
        $profile->data = $v['data'];
        if (array_key_exists('is_public', $v)) {
            $profile->is_public = (bool) $v['is_public'];
        }
        $profile->save();

        return response()->json(['profile' => $this->present($profile)]);
    }

    public function avatar(Request $request): JsonResponse
    {
        $v = $request->validate(['avatar' => ['nullable', 'string', 'max:700000']]);
        $avatar = $v['avatar'] ?? null;

        if ($avatar !== null) {
            if (!preg_match('#^data:image/(jpeg|png|webp);base64,#', substr($avatar, 0, 40), $m)) {
                throw ValidationException::withMessages(['avatar' => ['Unsupported image type.']]);
            }
            $raw = base64_decode(substr($avatar, strlen($m[0])), true);
            if ($raw === false || strlen($raw) > self::MAX_AVATAR_BYTES || @getimagesizefromstring($raw) === false) {
                throw ValidationException::withMessages(['avatar' => ['Invalid image.']]);
            }
        }

        $profile = $this->ensure($request->user());
        $profile->avatar = $avatar;
        $profile->save();

        return response()->json(['avatar' => $profile->avatar]);
    }

    /** Read-only profile for the share link. Private data is removed. */
    public function publicShow(string $slug): JsonResponse
    {
        $profile = Profile::where('slug', $slug)->where('is_public', true)->first();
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
                'avatar' => $profile->avatar,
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

    private function present(Profile $p): array
    {
        return [
            'slug' => $p->slug,
            'is_public' => $p->is_public,
            'data' => $p->data ?? [],
            'avatar' => $p->avatar,
        ];
    }
}
'''

FILES[BACK / "app/Models/Profile.php"] = r'''<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Profile extends Model
{
    protected $fillable = ['user_id', 'slug', 'is_public', 'data', 'avatar'];

    protected function casts(): array
    {
        return [
            'data' => 'array',
            'is_public' => 'boolean',
        ];
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }
}
'''

FILES[BACK / "database/migrations/2026_11_28_120000_create_profiles_table.php"] = r'''<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('profiles', function (Blueprint $table) {
            $table->id();
            $table->foreignId('user_id')->unique()->constrained()->cascadeOnDelete();
            $table->string('slug')->unique();
            $table->boolean('is_public')->default(true);
            $table->json('data')->nullable();
            $table->longText('avatar')->nullable(); // 512x512 JPEG/PNG/WEBP as a data URL
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('profiles');
    }
};
'''

FILES[BACK / "routes/profile_api.php"] = r'''<?php

use App\Http\Controllers\ProfileController;
use Illuminate\Support\Facades\Route;

// Loaded from routes/api.php (so every URL here starts with /api).
Route::prefix('profile')->group(function () {
    Route::get('/public/{slug}', [ProfileController::class, 'publicShow'])->middleware('throttle:60,1');

    Route::middleware('auth:sanctum')->group(function () {
        Route::get('/', [ProfileController::class, 'show']);
        Route::put('/', [ProfileController::class, 'update'])->middleware('throttle:60,1');
        Route::put('/avatar', [ProfileController::class, 'avatar'])->middleware('throttle:20,1');
    });
});
'''

FILES[FRONT / "app/auth/profile-actions.js"] = r'''"use server";

import { api, getToken } from '../../lib/auth';

function failure(res) {
  if (res.status === 0) return 'تعذر الاتصال بالخادم. حاول مرة أخرى.';
  if (res.status === 401) return 'انتهت الجلسة. سجّل الدخول مرة أخرى.';
  if (res.status === 429) return 'محاولات كثيرة. انتظر قليلاً ثم أعد المحاولة.';
  return 'تعذر الحفظ. تحقق من البيانات وحاول مرة أخرى.';
}

export async function saveProfileAction(data, isPublic) {
  const token = await getToken();
  if (!token) return { ok: false, error: failure({ status: 401 }) };

  const res = await api('/profile', { method: 'PUT', token, body: { data, is_public: !!isPublic } });
  if (!res.ok) return { ok: false, error: failure(res) };

  const { avatar, ...profile } = res.data.profile; // avatar is large and unchanged here
  return { ok: true, profile };
}

export async function saveAvatarAction(avatar) {
  const token = await getToken();
  if (!token) return { ok: false, error: failure({ status: 401 }) };

  const res = await api('/profile/avatar', { method: 'PUT', token, body: { avatar: avatar || null } });
  if (!res.ok) return { ok: false, error: failure(res) };

  return { ok: true, avatar: res.data.avatar ?? null };
}
'''

FILES[FRONT / "app/p/[slug]/page.js"] = r'''import { cache } from 'react';
import { notFound } from 'next/navigation';
import { Cairo } from 'next/font/google';
import { api } from '../../../lib/auth';
import { linkHref } from '../../../lib/profile';
import ProfileView from '../../../components/profile/ProfileView';

const cairo = Cairo({ subsets: ['arabic', 'latin'], variable: '--font-ar', display: 'swap' });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000';

const load = cache((slug) => api(`/profile/public/${encodeURIComponent(slug)}`));

export async function generateMetadata({ params }) {
  const { slug } = await params;
  const res = await load(slug);
  if (!res.ok) return { title: 'الملف الشخصي غير متاح', robots: { index: false, follow: false } };

  const d = res.data.profile.data || {};
  const title = [d.name, d.headline].filter(Boolean).join(' | ');
  const description = (d.summary || '').slice(0, 160) || `الملف الشخصي لـ ${d.name}`;

  return {
    title,
    description,
    robots: { index: false, follow: false },
    alternates: { canonical: `/p/${slug}` },
    openGraph: { type: 'profile', title, description, url: `/p/${slug}` },
    twitter: { card: 'summary', title, description },
  };
}

export default async function PublicProfilePage({ params }) {
  const { slug } = await params;
  const res = await load(slug);
  if (!res.ok) notFound();

  const profile = res.data.profile;
  const d = profile.data || {};

  const person = {
    '@context': 'https://schema.org',
    '@type': 'Person',
    name: d.name,
    jobTitle: d.headline || undefined,
    address: d.location || undefined,
    url: `${SITE_URL}/p/${slug}`,
    sameAs: (d.links || [])
      .map((l) => linkHref(l.type, l.value))
      .filter((h) => h && h.startsWith('http')),
  };

  return (
    <main id="main" className={`pf-page ${cairo.variable}`} dir="rtl" lang="ar">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(person).replace(/</g, '\\u003c') }}
      />
      <ProfileView initial={profile} editable={false} />
    </main>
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

export default async function ProfilePage() {
  const user = await getUser();
  if (!user) redirect('/login?next=%2Fprofile');

  const token = await getToken();
  const res = await api('/profile', { token });

  if (res.status === 401) redirect('/login?next=%2Fprofile');

  return (
    <main id="main" className={`pf-page ${cairo.variable}`} dir="rtl" lang="ar">
      {res.ok ? (
        <ProfileView initial={res.data.profile} editable />
      ) : (
        <div className="pf-card pf-error-card" role="alert">
          تعذر تحميل ملفك الشخصي الآن. تأكد أن الخادم يعمل ثم أعد تحميل الصفحة.
        </div>
      )}
    </main>
  );
}
'''

FILES[FRONT / "components/UserMenu.js"] = r'''import Link from 'next/link';
import { getUser } from '../lib/auth';
import { logoutAction } from '../app/auth/actions';

export default async function UserMenu() {
  const user = await getUser();

  if (!user) {
    return (
      <div className="header-right">
        <Link href="/login" className="btn-ghost" prefetch={false}>Log in</Link>
        <Link href="/register" className="btn-solid" prefetch={false}>Sign up</Link>
      </div>
    );
  }

  const initial = (user.name || user.email || '?').trim().charAt(0).toUpperCase();

  return (
    <details className="usermenu">
      <summary aria-label="Account menu">
        <span className="avatar" aria-hidden="true">{initial}</span>
        <span className="uname">{user.name}</span>
      </summary>
      <div className="usermenu-panel">
        <p className="who">{user.email}</p>
        <Link href="/profile" prefetch={false}>My profile</Link>
        <Link href="/account/password" prefetch={false}>Change password</Link>
        <form action={logoutAction}>
          <button type="submit">Log out</button>
        </form>
      </div>
    </details>
  );
}
'''

FILES[FRONT / "components/profile/Editors.js"] = r'''"use client";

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
'''

FILES[FRONT / "components/profile/Icon.js"] = r'''const ICONS = {
  pencil: (<><path d="M4 20h4L19.5 8.5a2.1 2.1 0 0 0-3-3L5 17v3z" /><path d="M14.5 7.5l3 3" /></>),
  plus: <path d="M12 5v14M5 12h14" />,
  share: (<><circle cx="18" cy="5" r="2.6" /><circle cx="6" cy="12" r="2.6" /><circle cx="18" cy="19" r="2.6" /><path d="M8.3 10.7l7.4-4.2M8.3 13.3l7.4 4.2" /></>),
  trash: (<><path d="M4 7h16M10 11v6M14 11v6" /><path d="M6 7l1 13h10l1-13M9 7V4h6v3" /></>),
  building: (<><path d="M5 21V4h9v17M14 9h5v12M3 21h18" /><path d="M8.5 8h2M8.5 12h2M8.5 16h2" /></>),
  cap: (<><path d="M2 9l10-5 10 5-10 5-10-5z" /><path d="M6 11.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-4.5" /></>),
  book: <path d="M4 5.5C4 4.7 4.7 4 5.5 4H11v16H5.5C4.7 20 4 19.3 4 18.5v-13zM20 5.5c0-.8-.7-1.5-1.5-1.5H13v16h5.5c.8 0 1.5-.7 1.5-1.5v-13z" />,
  award: (<><circle cx="12" cy="9" r="5.5" /><path d="M8.5 13.5L7 21l5-2.5 5 2.5-1.5-7.5" /></>),
  folder: <path d="M3 6.5C3 5.7 3.7 5 4.5 5H10l2 2.5h7.5c.8 0 1.5.7 1.5 1.5v9.5c0 .8-.7 1.5-1.5 1.5h-15C3.7 20 3 19.3 3 18.5v-12z" />,
  link: (<><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1" /><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" /></>),
  globe: (<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.8 3 2.8 15 0 18M12 3c-2.8 3-2.8 15 0 18" /></>),
  mail: (<><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M3.5 7l8.5 6 8.5-6" /></>),
  phone: <path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a1.5 1.5 0 0 1-1.6 1.5C10.9 20 4 13.1 3.5 5.6A1.5 1.5 0 0 1 5 4z" />,
  check: <path d="M5 12.5l4.5 4.5L19 7.5" />,
  checkCircle: (<><circle cx="12" cy="12" r="9" /><path d="M8 12.5l3 3 5-6" /></>),
  camera: (<><path d="M4 8h3l1.5-2.5h7L17 8h3v11H4z" /><circle cx="12" cy="13" r="3.5" /></>),
  copy: (<><rect x="8" y="8" width="12" height="12" rx="2" /><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" /></>),
  x: <path d="M6 6l12 12M18 6L6 18" />,
  external: <path d="M14 4h6v6M20 4l-9 9M18 14v5H5V6h5" />,
};

export default function Icon({ name, size = 18, className }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {ICONS[name]}
    </svg>
  );
}
'''

FILES[FRONT / "components/profile/Modal.js"] = r'''"use client";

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
'''

FILES[FRONT / "components/profile/ProfileView.js"] = r'''"use client";

import { useEffect, useRef, useState } from 'react';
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

FILES[FRONT / "components/profile/ShareMenu.js"] = r'''"use client";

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
'''

FILES[FRONT / "components/profile/profile.css"] = r'''/* Job-seeker profile. Works with the site's light/dark theme (see app/theme.css). */

.pf-page {
  --pf-surface: #ffffff;
  --pf-soft: #f4f6fb;
  --pf-link: #2432d6;
  --pf-primary: #0a37a6;
  --pf-primary-hover: #0c43c9;
  --pf-danger: #e11d48;
  --pf-ok: #059669;

  max-width: 920px;
  margin: 0 auto;
  padding: 28px 16px 90px;
  display: grid;
  gap: 14px;
  align-content: start;
  color: var(--text);
  font-family: var(--font-ar), var(--font-body), system-ui, sans-serif;
  line-height: 1.6;
}
:root:not([data-theme="light"]) .pf-page {
  --pf-surface: #0e1328;
  --pf-soft: rgba(255, 255, 255, .05);
  --pf-link: #93a5ff;
  --pf-primary: #3b6cf6;
  --pf-primary-hover: #5b84f8;
  --pf-danger: #fb7185;
  --pf-ok: #34d399;
}

.pf-card {
  position: relative;
  background: var(--pf-surface);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 18px 20px;
}
.pf-card h2, .pf-card h3, .pf-card h1 { margin: 0; }
.pf-error-card { color: var(--pf-danger); text-align: center; }
.pf-muted { color: var(--muted); font-size: .9rem; margin: 0; }

/* ---------- header ---------- */
.pf-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.pf-head-main { display: flex; align-items: center; gap: 18px; min-width: 0; }
.pf-id { min-width: 0; display: grid; gap: 2px; }
.pf-id h1 { font-size: 1.45rem; font-weight: 700; letter-spacing: -.01em; overflow-wrap: anywhere; }
.pf-headline { margin: 4px 0 0; font-weight: 600; }
.pf-loc { margin: 2px 0 0; color: var(--muted); font-size: .95rem; }

.pf-avatar {
  position: relative;
  flex: none;
  width: 92px;
  height: 92px;
  padding: 0;
  border: 0;
  border-radius: 50%;
  overflow: hidden;
  display: grid;
  place-items: center;
  font-size: 2.2rem;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
}
.pf-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.pf-avatar-btn { cursor: pointer; transition: transform .2s ease; }
.pf-avatar-btn:hover { transform: scale(1.03); }
.pf-avatar-btn:focus-visible { outline: 3px solid var(--pf-primary); outline-offset: 3px; }
.pf-avatar-cam {
  position: absolute; inset: 0; display: grid; place-items: center;
  background: rgba(8, 12, 26, .55); color: #fff; opacity: 0; transition: opacity .2s ease;
}
.pf-avatar-btn:hover .pf-avatar-cam, .pf-avatar-btn:focus-visible .pf-avatar-cam { opacity: 1; }
@media (hover: none) { .pf-avatar-cam { opacity: 0; } }

.pf-links { list-style: none; margin: 8px 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.pf-links a {
  display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 999px;
  border: 1px solid var(--line); color: var(--pf-link); font-size: .82rem; text-decoration: none;
  transition: background-color .2s ease;
}
.pf-links a:hover { background: var(--pf-soft); }
.pf-linkbtn {
  justify-self: start; margin-top: 6px; padding: 0; border: 0; background: none;
  color: var(--pf-link); font: inherit; font-size: .88rem; cursor: pointer;
}
.pf-linkbtn:hover { text-decoration: underline; text-underline-offset: 3px; }

.pf-actions { display: flex; align-items: center; gap: 4px; flex: none; }

.pf-icon-btn {
  width: 38px; height: 38px; padding: 0; display: grid; place-items: center;
  border: 0; border-radius: 10px; background: transparent; color: var(--text); cursor: pointer;
  transition: background-color .2s ease, color .2s ease, transform .15s ease;
}
.pf-icon-btn:hover { background: var(--pf-soft); }
.pf-icon-btn:active { transform: scale(.92); }
.pf-icon-btn:disabled { opacity: .5; cursor: not-allowed; }
.pf-icon-btn:focus-visible, .pf-btn:focus-visible, .pf-more:focus-visible, .pf-linkbtn:focus-visible {
  outline: 2px solid var(--pf-primary); outline-offset: 2px;
}
.pf-add { color: var(--pf-link); }

/* ---------- section cards ---------- */
.pf-card-head {
  display: flex; align-items: center; justify-content: space-between;
  margin: -4px 0 12px; padding-bottom: 10px; border-bottom: 1px solid var(--line);
}
.pf-card-head h2 { font-size: .95rem; font-weight: 700; }

.pf-facts {
  margin: 0 0 14px; display: grid; gap: 14px 18px;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
}
.pf-facts dt { font-size: .78rem; color: var(--muted); display: flex; gap: 6px; align-items: baseline; }
.pf-facts dt small { font-size: .68rem; padding: 0 6px; border-radius: 999px; border: 1px solid var(--line); }
.pf-facts dd { margin: 2px 0 0; font-weight: 600; font-size: .92rem; }
.pf-summary h3 { font-size: .85rem; margin-bottom: 4px; }

.pf-text { margin: 4px 0 0; white-space: pre-line; overflow-wrap: anywhere; font-size: .92rem; }
.pf-text.is-clamped {
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: var(--lines, 3); overflow: hidden;
}
.pf-more { margin-top: 4px; padding: 0; border: 0; background: none; color: var(--pf-link); font: inherit; font-size: .84rem; cursor: pointer; }
.pf-more:hover { text-decoration: underline; text-underline-offset: 3px; }

.pf-items { list-style: none; margin: 0; padding: 0; display: grid; }
.pf-item { display: flex; align-items: flex-start; gap: 14px; padding: 14px 0; border-bottom: 1px solid var(--line); }
.pf-item:first-child { padding-top: 2px; }
.pf-item:last-child { border-bottom: 0; padding-bottom: 2px; }
.pf-item-ico {
  flex: none; width: 42px; height: 42px; display: grid; place-items: center; border-radius: 10px;
  background: var(--pf-soft); color: var(--muted);
}
.pf-item-body { flex: 1; min-width: 0; }
.pf-item-body h3 { font-size: .98rem; font-weight: 700; overflow-wrap: anywhere; }
.pf-sub { margin: 1px 0 0; font-size: .9rem; }
.pf-meta { margin: 1px 0 0; font-size: .82rem; color: var(--muted); }
.pf-ext { display: inline-flex; align-items: center; gap: 4px; margin-top: 6px; font-size: .84rem; color: var(--pf-link); text-decoration: none; }
.pf-ext:hover { text-decoration: underline; text-underline-offset: 3px; }
.pf-item-edit { opacity: .7; }
.pf-item:hover .pf-item-edit, .pf-item-edit:focus-visible { opacity: 1; }

.pf-empty { display: grid; justify-items: start; gap: 10px; }
.pf-empty p { margin: 0; color: var(--muted); font-size: .9rem; }

.pf-chips { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
.pf-chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px 4px 10px;
  border: 1px solid var(--line); border-radius: 999px; font-size: .82rem; background: transparent;
}
.pf-chip svg { color: var(--muted); }
.pf-chip.is-edit { background: var(--pf-soft); padding-inline-end: 6px; }
.pf-chip.is-edit button { display: grid; place-items: center; width: 18px; height: 18px; padding: 0; border: 0; border-radius: 50%; background: none; color: var(--muted); cursor: pointer; }
.pf-chip.is-edit button:hover { background: var(--line); color: var(--text); }

/* ---------- buttons ---------- */
.pf-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 9px 18px; border-radius: 10px; border: 1px solid var(--line); background: transparent;
  color: var(--text); font: inherit; font-size: .9rem; font-weight: 600; cursor: pointer;
  transition: background-color .2s ease, transform .15s ease, border-color .2s ease;
}
.pf-btn:hover:not(:disabled) { background: var(--pf-soft); }
.pf-btn:active:not(:disabled) { transform: scale(.98); }
.pf-btn:disabled { opacity: .65; cursor: progress; }
.pf-btn-primary { background: var(--pf-primary); border-color: var(--pf-primary); color: #fff; }
.pf-btn-primary:hover:not(:disabled) { background: var(--pf-primary-hover); }
.pf-btn-outline { border-color: var(--pf-primary); color: var(--pf-link); padding: 6px 14px; font-size: .85rem; }
.pf-btn-danger { border-color: var(--pf-danger); color: var(--pf-danger); }
.pf-btn-danger:hover:not(:disabled) { background: color-mix(in srgb, var(--pf-danger) 10%, transparent); }
.pf-btn-ghost { border-style: dashed; justify-self: start; }
.pf-push { margin-inline-start: auto; }

/* ---------- share popover ---------- */
.pf-share { position: relative; }
.pf-pop {
  position: absolute; z-index: 40; top: calc(100% + 8px); inset-inline-end: 0; width: min(340px, calc(100vw - 32px));
  padding: 16px; border-radius: 16px; background: var(--pf-surface); border: 1px solid var(--line);
  box-shadow: 0 24px 60px -18px rgba(8, 12, 26, .45); animation: pf-pop .18s cubic-bezier(.2, .8, .2, 1);
}
.pf-pop-title { margin: 0 0 12px; font-weight: 700; font-size: .95rem; }
.pf-copy { display: flex; gap: 6px; }
.pf-copy input {
  flex: 1; min-width: 0; padding: 9px 10px; border-radius: 10px; border: 1px solid var(--line);
  background: var(--pf-soft); color: var(--text); font: inherit; font-size: .8rem; text-align: left;
}
.pf-copy-btn {
  display: inline-flex; align-items: center; gap: 6px; padding: 0 12px; border-radius: 10px; border: 0;
  background: var(--pf-primary); color: #fff; font: inherit; font-size: .84rem; font-weight: 600; cursor: pointer;
  transition: background-color .2s ease;
}
.pf-copy-btn:hover { background: var(--pf-primary-hover); }
.pf-copy-btn.is-done { background: var(--pf-ok); }
.pf-targets { list-style: none; margin: 14px 0 0; padding: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.pf-targets a {
  display: grid; justify-items: center; gap: 6px; padding: 10px 4px; border-radius: 12px;
  color: var(--text); text-decoration: none; font-size: .78rem; transition: background-color .2s ease;
}
.pf-targets a:hover { background: var(--pf-soft); }
.pf-target-dot {
  width: 38px; height: 38px; display: grid; place-items: center; border-radius: 50%;
  color: #fff; font-weight: 700; font-size: .9rem; font-family: system-ui, sans-serif;
}
.pf-pop-native {
  width: 100%; margin-top: 10px; padding: 9px; border-radius: 10px; border: 1px solid var(--line);
  background: transparent; color: var(--text); font: inherit; font-size: .85rem; cursor: pointer;
}
.pf-pop-native:hover { background: var(--pf-soft); }
.pf-pop-note, .pf-pop-hint { margin: 0; font-size: .82rem; color: var(--muted); }
.pf-pop-hint { margin-top: 8px; font-size: .74rem; }
.pf-switch-row {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--line); font-size: .86rem; font-weight: 600;
}
.pf-switch {
  position: relative; width: 44px; height: 26px; padding: 0; border: 0; border-radius: 999px;
  background: var(--line); cursor: pointer; transition: background-color .25s ease; flex: none;
}
.pf-switch span {
  position: absolute; top: 3px; inset-inline-start: 3px; width: 20px; height: 20px; border-radius: 50%;
  background: #fff; box-shadow: 0 1px 4px rgba(0, 0, 0, .3); transition: inset-inline-start .25s cubic-bezier(.2, .8, .2, 1);
}
.pf-switch.is-on { background: var(--pf-primary); }
.pf-switch.is-on span { inset-inline-start: 21px; }
.pf-switch:disabled { opacity: .6; cursor: progress; }
.pf-switch:focus-visible { outline: 2px solid var(--pf-primary); outline-offset: 2px; }

/* ---------- modal ---------- */
.pf-backdrop {
  position: fixed; inset: 0; z-index: 90; display: grid; place-items: center; padding: 16px;
  background: rgba(8, 12, 26, .55); backdrop-filter: blur(3px); animation: pf-fade .2s ease;
}
.pf-modal {
  width: 100%; max-width: 560px; max-height: calc(100vh - 32px); display: flex; flex-direction: column;
  border-radius: 18px; background: var(--pf-surface); color: var(--text); border: 1px solid var(--line);
  box-shadow: 0 40px 100px -30px rgba(0, 0, 0, .55); animation: pf-pop .26s cubic-bezier(.2, .8, .2, 1);
}
.pf-modal > form { display: flex; flex-direction: column; min-height: 0; }
.pf-modal-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 20px; border-bottom: 1px solid var(--line); }
.pf-modal-head h2 { margin: 0; font-size: 1.02rem; }
.pf-modal-body { padding: 18px 20px; overflow-y: auto; }
.pf-modal-foot { display: flex; gap: 8px; padding: 14px 20px 18px; border-top: 1px solid var(--line); }

.pf-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.pf-field { grid-column: 1 / -1; display: grid; gap: 6px; font-size: .84rem; font-weight: 600; }
.pf-field.is-half { grid-column: auto; }
.pf-field input, .pf-field select, .pf-field textarea, .pf-link-row input, .pf-link-row select, .pf-tag-input input {
  width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--pf-soft);
  color: var(--text); font: inherit; font-size: .92rem; font-weight: 400; outline: none; transition: border-color .2s, box-shadow .2s;
}
.pf-field textarea { resize: vertical; min-height: 96px; }
.pf-field input:focus, .pf-field select:focus, .pf-field textarea:focus, .pf-link-row input:focus, .pf-link-row select:focus, .pf-tag-input input:focus {
  border-color: var(--pf-primary); box-shadow: 0 0 0 3px color-mix(in srgb, var(--pf-primary) 22%, transparent);
}
.pf-check { grid-column: 1 / -1; display: flex; align-items: center; gap: 8px; font-size: .88rem; cursor: pointer; }
.pf-check input { width: 18px; height: 18px; accent-color: var(--pf-primary); }
.pf-form-error { margin: 12px 0 0; padding: 10px 12px; border-radius: 10px; font-size: .86rem; color: var(--pf-danger); background: color-mix(in srgb, var(--pf-danger) 10%, transparent); }
.pf-form-note { margin: 12px 0 0; font-size: .78rem; color: var(--muted); }

.pf-links-edit { display: grid; gap: 10px; }
.pf-link-row { display: grid; grid-template-columns: 150px 1fr auto; gap: 8px; align-items: center; }
.pf-tags-edit { display: grid; gap: 12px; }
.pf-tag-input { display: flex; gap: 8px; }
.pf-suggest { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: .8rem; color: var(--muted); }
.pf-suggest button {
  padding: 3px 10px; border-radius: 999px; border: 1px dashed var(--line); background: none; color: var(--text);
  font: inherit; font-size: .8rem; cursor: pointer;
}
.pf-suggest button:hover { background: var(--pf-soft); }

/* ---------- toast ---------- */
.pf-toast {
  position: fixed; z-index: 120; bottom: 24px; inset-inline-start: 50%; translate: -50% 0;
  padding: 10px 18px; border-radius: 999px; background: #0f172a; color: #fff; font-size: .88rem; font-weight: 600;
  box-shadow: 0 16px 40px -12px rgba(0, 0, 0, .5); animation: pf-toast .3s cubic-bezier(.2, .8, .2, 1);
}
:root:not([data-theme="light"]) .pf-toast { background: #e8ecfb; color: #0f172a; }
[dir="rtl"] .pf-toast { translate: 50% 0; }

@keyframes pf-fade { from { opacity: 0; } }
@keyframes pf-pop { from { opacity: 0; transform: translateY(8px) scale(.98); } }
@keyframes pf-toast { from { opacity: 0; transform: translateY(10px); } }

@media (max-width: 560px) {
  .pf-page { padding: 16px 10px 80px; }
  .pf-card { padding: 16px 14px; }
  .pf-head-main { gap: 12px; }
  .pf-avatar { width: 72px; height: 72px; font-size: 1.7rem; }
  .pf-id h1 { font-size: 1.15rem; }
  .pf-grid { grid-template-columns: 1fr; }
  .pf-field.is-half { grid-column: 1 / -1; }
  .pf-link-row { grid-template-columns: 1fr auto; }
  .pf-link-row select { grid-column: 1 / -1; }
}

@media (prefers-reduced-motion: reduce) {
  .pf-pop, .pf-backdrop, .pf-modal, .pf-toast { animation: none; }
  .pf-switch span, .pf-avatar-btn, .pf-icon-btn, .pf-btn { transition: none; }
}
'''

FILES[FRONT / "lib/profile.js"] = r'''// Shared helpers + section schemas for the job-seeker profile (safe on server and client).

export const uid = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);

const nfPlain = new Intl.NumberFormat('ar-EG', { useGrouping: false });
const nfGroup = new Intl.NumberFormat('ar-EG');
export const ar = (n) => (n === null || n === undefined || n === '' ? '' : nfPlain.format(Number(n)));
export const arGroup = (n) => nfGroup.format(Number(n));

export const LIST_KEYS = ['experience', 'education', 'courses', 'certificates', 'projects'];

export const EMPTY = {
  name: '', headline: '', location: '', summary: '',
  personal: {}, links: [],
  experience: [], education: [], courses: [], certificates: [], projects: [],
  interests: [], skills: [],
};

export function normalize(data) {
  const d = data || {};
  const out = { ...EMPTY, ...d, personal: { ...(d.personal || {}) } };
  for (const k of [...LIST_KEYS, 'links', 'skills', 'interests']) out[k] = Array.isArray(out[k]) ? out[k] : [];
  return out;
}

/** Trim strings, turn '' into null, recursively. */
export function clean(v) {
  if (typeof v === 'string') { const t = v.trim(); return t === '' ? null : t; }
  if (Array.isArray(v)) return v.map(clean);
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, clean(x)]));
  return v;
}

export function calcAge(iso) {
  if (!iso) return null;
  const b = new Date(iso);
  if (isNaN(b)) return null;
  const n = new Date();
  let a = n.getFullYear() - b.getFullYear();
  const m = n.getMonth() - b.getMonth();
  if (m < 0 || (m === 0 && n.getDate() < b.getDate())) a--;
  return a >= 0 && a < 120 ? a : null;
}

export function fmtMonth(ym) {
  if (!ym) return '';
  const [y, m] = String(ym).split('-').map(Number);
  if (!y || !m) return '';
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString('ar-EG', { month: 'long', year: 'numeric', timeZone: 'UTC' });
}

const range = (from, to, current) => {
  const f = fmtMonth(from);
  const t = current ? 'حتى الآن' : fmtMonth(to);
  return [f, t].filter(Boolean).join(' - ');
};

/** Add https:// when missing; returns '' for empty. */
export function normalizeUrl(v) {
  const s = String(v || '').trim();
  if (!s) return '';
  return /^https?:\/\//i.test(s) ? s : 'https://' + s.replace(/^\/+/, '');
}

/** Only http(s), mailto and tel links are ever rendered. */
export function linkHref(type, value) {
  const v = String(value || '').trim();
  if (!v) return null;
  if (type === 'email') return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? `mailto:${v}` : null;
  if (type === 'phone') {
    const d = v.replace(/[^\d+]/g, '');
    return d.length >= 6 ? `tel:${d}` : null;
  }
  if (!/^https?:\/\//i.test(v) && /^[a-z][a-z0-9+.-]*:/i.test(v) && !/^[a-z0-9.-]+:\d+/i.test(v)) return null;
  try {
    const url = new URL(normalizeUrl(v));
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.toString() : null;
  } catch {
    return null;
  }
}

export const LINK_TYPES = [
  { id: 'linkedin', label: 'LinkedIn', icon: 'link', placeholder: 'linkedin.com/in/username' },
  { id: 'github', label: 'GitHub', icon: 'link', placeholder: 'github.com/username' },
  { id: 'website', label: 'موقع شخصي', icon: 'globe', placeholder: 'example.com' },
  { id: 'twitter', label: 'X (Twitter)', icon: 'link', placeholder: 'x.com/username' },
  { id: 'facebook', label: 'Facebook', icon: 'link', placeholder: 'facebook.com/username' },
  { id: 'behance', label: 'Behance', icon: 'link', placeholder: 'behance.net/username' },
  { id: 'email', label: 'البريد الإلكتروني', icon: 'mail', placeholder: 'name@example.com' },
  { id: 'phone', label: 'رقم الهاتف', icon: 'phone', placeholder: '+20 10 0000 0000' },
];

export const GENDERS = { male: 'ذكر', female: 'أنثى' };
export const MARITAL = { single: 'أعزب', married: 'متزوج', divorced: 'مطلق', widowed: 'أرمل' };
export const CURRENCIES = { EGP: 'جنيه مصري', USD: 'دولار', SAR: 'ريال سعودي', AED: 'درهم إماراتي', EUR: 'يورو' };

const DEGREES = ['ثانوية عامة', 'دبلوم', 'بكالوريوس / ليسانس', 'ماجستير', 'دكتوراه'].map((v) => ({ value: v, label: v }));

/** Field types: text | area | month | year | select | check | url */
export const SECTIONS = {
  experience: {
    title: 'الخبرة', singular: 'خبرة', icon: 'building',
    empty: 'أضف خبراتك العملية لتزيد فرصتك أمام أصحاب العمل.',
    fields: [
      { k: 'title', l: 'المسمى الوظيفي', req: true, max: 120 },
      { k: 'company', l: 'الشركة', req: true, max: 120 },
      { k: 'location', l: 'المكان', max: 120 },
      { k: 'from', l: 'من', t: 'month', half: true },
      { k: 'to', l: 'إلى', t: 'month', half: true, hideIf: 'current' },
      { k: 'current', l: 'ما زلت أعمل هنا', t: 'check' },
      { k: 'description', l: 'الوصف', t: 'area', max: 2000 },
    ],
    view: (i) => ({
      title: i.title,
      sub: [i.company, i.location].filter(Boolean).join('، '),
      meta: range(i.from, i.to, i.current),
      desc: i.description,
    }),
  },
  education: {
    title: 'التعليم', singular: 'مؤهل', icon: 'cap',
    empty: 'أضف مؤهلاتك الدراسية.',
    fields: [
      { k: 'degree', l: 'الدرجة العلمية', t: 'select', options: DEGREES },
      { k: 'school', l: 'الجامعة / المعهد', req: true, max: 160 },
      { k: 'field', l: 'الكلية / التخصص', max: 160 },
      { k: 'from', l: 'سنة البداية', t: 'year', half: true },
      { k: 'to', l: 'سنة التخرج', t: 'year', half: true },
      { k: 'grade', l: 'التقدير', max: 60 },
    ],
    view: (i) => ({
      title: i.school,
      sub: [i.degree, i.field].filter(Boolean).join(' - '),
      meta: [i.from, i.to].filter(Boolean).map(ar).join(' - '),
      extra: i.grade ? `التقدير: ${i.grade}` : '',
    }),
  },
  courses: {
    title: 'الدورات التعليمية', singular: 'دورة', icon: 'book',
    empty: 'لم تُضف أي دورات بعد. أضف الدورات التي أتممتها.',
    fields: [
      { k: 'title', l: 'اسم الدورة', req: true, max: 160 },
      { k: 'provider', l: 'الجهة المقدمة', max: 160 },
      { k: 'date', l: 'تاريخ الإتمام', t: 'month' },
    ],
    view: (i) => ({ title: i.title, sub: i.provider, meta: fmtMonth(i.date) }),
  },
  certificates: {
    title: 'الشهادات', singular: 'شهادة', icon: 'award',
    empty: 'لم تُضف أي شهادات بعد. أضف شهاداتك واعتماداتك المهنية.',
    fields: [
      { k: 'title', l: 'اسم الشهادة', req: true, max: 160 },
      { k: 'issuer', l: 'الجهة المانحة', max: 160 },
      { k: 'date', l: 'تاريخ الإصدار', t: 'month' },
      { k: 'url', l: 'رابط الشهادة', t: 'url', max: 300 },
    ],
    view: (i) => ({ title: i.title, sub: i.issuer, meta: fmtMonth(i.date), url: i.url }),
  },
  projects: {
    title: 'المشاريع', singular: 'مشروع', icon: 'folder',
    empty: 'لم تُضف أي مشاريع بعد. اعرض أعمالك ومشاريعك.',
    fields: [
      { k: 'title', l: 'اسم المشروع', req: true, max: 160 },
      { k: 'date', l: 'التاريخ', t: 'month', half: true },
      { k: 'url', l: 'رابط المشروع', t: 'url', max: 300, half: true },
      { k: 'description', l: 'الوصف', t: 'area', max: 2000 },
    ],
    view: (i) => ({ title: i.title, meta: fmtMonth(i.date), desc: i.description, url: i.url }),
  },
};

export function blank(section) {
  return { id: uid(), ...(section === 'experience' ? { current: false } : {}) };
}
'''


for path, content in FILES.items():
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".prepatch"))
        print(f"backup  {path}.prepatch")
    path.write_text(content, encoding="utf-8")
    print(f"write   {path}")

# Hook the profile routes into routes/api.php without replacing it.
api = BACK / "routes" / "api.php"
line = "require __DIR__ . '/profile_api.php';"
text = api.read_text(encoding="utf-8")
if "profile_api.php" not in text:
    shutil.copy2(api, api.with_name(api.name + ".prepatch"))
    api.write_text(text.rstrip() + "\n\n" + line + "\n", encoding="utf-8")
    print("patch   jobs-backend/routes/api.php (+ profile routes)")

print("""
Done. Now run:

  cd jobs-backend && php artisan migrate && php artisan route:list --path=profile
  cd ../jobs-frontend && npm run dev

Then log in and open  http://localhost:3000/profile
""")
