import './globals.css';
import './theme.css';
import './i18n.css';
import Link from 'next/link';
import { Inter, Space_Grotesk, Cairo } from 'next/font/google';
import { BRAND } from '../lib/brand';
import { LogoMark } from '../components/Logo';
import UserMenu from '../components/UserMenu';
import ThemeToggle from '../components/ThemeToggle';
import LanguageToggle from '../components/LanguageToggle';
import { I18nProvider } from '../lib/i18n/client';
import { getLocale, getT, dirOf } from '../lib/i18n/server';
import ar from '../lib/i18n/ar';

const body = Inter({ subsets: ['latin'], variable: '--font-body', display: 'swap' });
const display = Space_Grotesk({ subsets: ['latin'], variable: '--font-display', display: 'swap' });
const arabic = Cairo({ subsets: ['arabic', 'latin'], variable: '--font-ar', display: 'swap' });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || 'http://localhost:3000';
const DEFAULT_TITLE = `${BRAND.name}: ${BRAND.tagline} Search jobs from every platform`;

export const metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: DEFAULT_TITLE, template: `%s | ${BRAND.name}` },
  description: BRAND.description,
  applicationName: BRAND.name,
  openGraph: {
    type: 'website',
    siteName: BRAND.name,
    title: DEFAULT_TITLE,
    description: BRAND.description,
    url: '/',
  },
  twitter: { card: 'summary_large_image' },
  robots: { index: true, follow: true },
};

export const viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: dark)', color: '#080c1a' },
    { media: '(prefers-color-scheme: light)', color: '#f6f7fb' },
  ],
  colorScheme: 'dark light',
};

const organization = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: BRAND.name,
  url: SITE_URL,
  logo: `${SITE_URL}/icon.svg`,
  description: BRAND.description,
};

// Runs before first paint so there is no flash of the wrong theme.
// Saved choice wins; otherwise follow the operating system.
const THEME_INIT = `(function(){try{var t=localStorage.getItem('theme');if(t!=='light'&&t!=='dark'){t=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'}var r=document.documentElement;r.dataset.theme=t;r.style.colorScheme=t}catch(e){document.documentElement.dataset.theme='dark'}})();`;

export default async function RootLayout({ children }) {
  const locale = await getLocale();
  const t = await getT();

  return (
    <html lang={locale} dir={dirOf(locale)} data-scroll-behavior="smooth" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body className={`${body.variable} ${display.variable} ${arabic.variable}`}>
        <I18nProvider locale={locale} messages={ar}>
          <script
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: JSON.stringify(organization).replace(/</g, '\\u003c') }}
          />
          <a className="skip" href="#main">{t('Skip to content')}</a>
          <header className="site-header">
            <div className="wrap">
              <Link href="/" className="brand" aria-label={t('{name} home', { name: BRAND.name })}>
                <span className="brand-mark"><LogoMark /></span>
                <span>{BRAND.parts[0]}<b>{BRAND.parts[1]}</b></span>
              </Link>
              <nav className="nav" aria-label={t('Main')}>
                <Link href="/?remote=1" prefetch={false}>{t('Remote jobs')}</Link>
                <Link href="/?posted=24h" prefetch={false}>{t('New today')}</Link>
              </nav>
              <div className="header-actions">
                <LanguageToggle />
                <ThemeToggle />
                <UserMenu />
              </div>
            </div>
          </header>
          {children}
          <footer className="site-footer">
            <div className="wrap">
              <p>
                © {new Date().getFullYear()} {BRAND.name}. {t('Listings are collected from public sources and licensed data providers; you apply on the original site.')}
              </p>
            </div>
          </footer>
        </I18nProvider>
      </body>
    </html>
  );
}
