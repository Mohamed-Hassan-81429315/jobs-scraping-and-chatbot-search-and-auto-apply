import Link from 'next/link';
import { redirect } from 'next/navigation';
import { getUser } from '../../lib/auth';
import { getProfile, formatDate } from '../../lib/account-profile';
import { getT } from '../../lib/i18n/server';
import LogoutButton from '../../components/LogoutButton';
import Avatar from '../../components/profile/Avatar';
import RevealNumber from '../../components/profile/RevealNumber';

export const metadata = { title: 'Your profile', robots: { index: false, follow: false } };

export default async function AccountPage() {
  const user = await getUser();
  if (!user) redirect('/login?next=%2Faccount');
  const t = await getT();
  const p = (await getProfile()) ?? { ...user, skills: [] };

  const Row = ({ label, children }) => (
    <div className="pf-row">
      <dt>{label}</dt>
      <dd>{children || <span className="pf-empty">{t('Not added')}</span>}</dd>
    </div>
  );

  return (
    <div className="pf-page">
      <header className="pf-head">
        <Avatar profile={p} size={96} />
        <div className="pf-head__text">
          <h1>{p.name}</h1>
          {p.headline && <p className="pf-headline">{p.headline}</p>}
          <p className="pf-sub">{p.email}</p>
        </div>
      </header>

      <div className="pf-actions">
        <Link href="/account/profile" className="btn btn--primary">{t('Edit profile')}</Link>
        <Link href="/account/password" className="btn btn--ghost">{t('Change password')}</Link>
        <LogoutButton />
      </div>

      <section className="pf-card" aria-labelledby="pf-details">
        <h2 id="pf-details">{t('Personal details')}</h2>
        <dl className="pf-list">
          <Row label={t('Phone')}><span dir="ltr">{p.phone}</span></Row>
          <Row label={t('Location')}>{p.location}</Row>
          <Row label={t('Birth date')}>{formatDate(p.birth_date)}</Row>
          <Row label={t('National number')}>
            {p.has_national_number ? <RevealNumber masked={p.national_number_masked} /> : null}
          </Row>
        </dl>
      </section>

      {p.summary && (
        <section className="pf-card" aria-labelledby="pf-about">
          <h2 id="pf-about">{t('About')}</h2>
          <p className="pf-summary">{p.summary}</p>
        </section>
      )}

      <section className="pf-card" aria-labelledby="pf-skills">
        <h2 id="pf-skills">{t('Skills')}</h2>
        {p.skills?.length ? (
          <ul className="pf-chips">{p.skills.map((s) => <li key={s}>{s}</li>)}</ul>
        ) : (
          <p className="pf-empty">{t('No skills yet. Upload your CV to add them automatically.')}</p>
        )}
      </section>

      <section className="pf-card" aria-labelledby="pf-cv">
        <h2 id="pf-cv">{t('CV')}</h2>
        {p.has_cv ? (
          <div className="pf-cv">
            <span className="pf-cv__name">{p.cv_name}</span>
            <a className="btn btn--ghost" href="/profile-api/profile/cv" download>{t('Download')}</a>
          </div>
        ) : (
          <p className="pf-empty">{t('No CV uploaded.')} <Link href="/account/profile" className="pf-link">{t('Upload one')}</Link></p>
        )}
      </section>
    </div>
  );
}
