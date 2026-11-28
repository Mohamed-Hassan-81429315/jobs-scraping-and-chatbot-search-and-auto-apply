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
