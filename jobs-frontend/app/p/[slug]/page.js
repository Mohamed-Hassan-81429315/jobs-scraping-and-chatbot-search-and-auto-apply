import { cache } from 'react';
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
