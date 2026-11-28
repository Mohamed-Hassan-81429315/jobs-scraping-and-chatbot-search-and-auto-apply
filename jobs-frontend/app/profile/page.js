import { redirect } from 'next/navigation';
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
