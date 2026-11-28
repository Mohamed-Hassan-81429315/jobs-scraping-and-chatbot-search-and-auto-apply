import Link from 'next/link';
import { api, getToken, getUser } from '../lib/auth';
import { logoutAction } from '../app/auth/actions';
import { getT } from '../lib/i18n/server';

export default async function UserMenu() {
  const user = await getUser();
  const t = await getT();

  if (!user) {
    return (
      <div className="header-right">
        <Link href="/login" className="btn-ghost" prefetch={false}>{t('Log in')}</Link>
        <Link href="/register" className="btn-solid" prefetch={false}>{t('Sign up')}</Link>
      </div>
    );
  }

  const initial = (user.name || user.email || '?').trim().charAt(0).toUpperCase();

  // Photo uploaded on /account/profile wins; otherwise the photo saved on /profile.
  let photoSrc = null;
  try {
    const token = await getToken();
    if (token) {
      const [acc, shared] = await Promise.all([
        api('/account-profile', { token }),
        api('/profile', { token }),
      ]);
      const a = acc.ok ? acc.data?.profile : null;
      const sp = shared.ok ? shared.data?.profile : null;
      if (a?.has_photo) photoSrc = `/profile-api/account-profile/photo?v=${a.photo_version ?? 0}`;
      else if (sp?.avatar) photoSrc = `/profile-avatar?v=${sp.avatar.length}`;
    }
  } catch {
    photoSrc = null;
  }

  return (
    <details className="usermenu">
      <summary aria-label={t('Account menu')}>
        {photoSrc ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img className="avatar" src={photoSrc} alt="" style={{ objectFit: 'cover', borderRadius: '50%' }} />
        ) : (
          <span className="avatar" aria-hidden="true">{initial}</span>
        )}
        <span className="uname">{user.name}</span>
      </summary>
      <div className="usermenu-panel">
        <p className="who">{user.email}</p>
        <Link href="/profile" prefetch={false}>{t('My profile')}</Link>
        <Link href="/account/profile" prefetch={false}>{t('Photo, CV & ID')}</Link>
        <Link href="/account/password" prefetch={false}>{t('Change password')}</Link>
        <form action={logoutAction}>
          <button type="submit">{t('Log out')}</button>
        </form>
      </div>
    </details>
  );
}
