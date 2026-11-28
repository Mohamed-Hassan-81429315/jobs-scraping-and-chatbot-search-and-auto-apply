import { redirect } from 'next/navigation';
import { getUser } from '../../../lib/auth';
import { getProfile } from '../../../lib/account-profile';
import { getT } from '../../../lib/i18n/server';
import ProfileEditor from '../../../components/profile/ProfileEditor';

export const metadata = { title: 'Edit profile', robots: { index: false, follow: false } };

export default async function EditProfilePage() {
  const user = await getUser();
  if (!user) redirect('/login?next=%2Faccount%2Fprofile');
  const profile = await getProfile();
  if (!profile) redirect('/account');
  const t = await getT();

  return (
    <div className="pf-page">
      <h1>{t('Edit profile')}</h1>
      <ProfileEditor initial={profile} />
    </div>
  );
}
