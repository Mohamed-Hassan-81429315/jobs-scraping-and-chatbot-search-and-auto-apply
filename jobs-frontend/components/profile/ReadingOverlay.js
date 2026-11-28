"use client";

import { useT } from '../../lib/i18n/client';

const STEPS = [
  'Opening your document',
  'Reading text and layout',
  'Finding contact details',
  'Detecting experience and education',
  'Collecting your skills',
  'Filling your profile',
];

const CSS = `
.ax-ov{position:fixed;inset:0;z-index:9999;background:rgba(18,12,52,.72);backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:18px;animation:ax-in .25s ease}
.ax-modal{--c:#fff;--ink:#17142e;--mute:#6a6784;--line:#e2e0f0;--bg:#f3f2fa;--brand:#3b2a8c;--brand2:#5b45d6;--sun:#ffb547;--ok:#12a594;background:var(--c);color:var(--ink);border-radius:20px;padding:26px;width:min(440px,100%);box-shadow:0 30px 80px rgba(0,0,0,.4)}
@media (prefers-color-scheme:dark){.ax-modal{--c:#1a1736;--ink:#efedff;--mute:#a4a0c8;--line:#2e2a57;--bg:#110f24;--brand:#8f7dff;--brand2:#a99bff}}
.ax-doc{position:relative;width:132px;height:170px;margin:0 auto 20px;background:var(--bg);border:2px solid var(--line);border-radius:10px;padding:18px 14px;overflow:hidden}
.ax-doc i{display:block;height:7px;border-radius:4px;background:var(--line);margin-bottom:9px}
.ax-doc i:nth-child(1){width:60%;background:var(--brand2);opacity:.55}.ax-doc i:nth-child(4),.ax-doc i:nth-child(8){width:80%}.ax-doc i:nth-child(6){width:45%}
.ax-beam{position:absolute;left:0;right:0;height:46px;top:-46px;background:linear-gradient(transparent,#ffb54788,transparent);border-bottom:2px solid var(--sun);animation:ax-scan 1.5s ease-in-out infinite}
.ax-modal h3{font-size:20px;font-weight:700;text-align:center;margin:0 0 4px;color:var(--ink)}
.ax-modal p{text-align:center;color:var(--mute);margin:0 0 18px;font-size:14px;word-break:break-all}
.ax-bar{height:6px;background:var(--line);border-radius:9px;overflow:hidden;margin-bottom:16px}
.ax-bar div{height:100%;background:linear-gradient(90deg,var(--brand),var(--sun));transition:width .5s ease}
.ax-steps{list-style:none;margin:0;padding:0;display:grid;gap:9px}
.ax-steps li{display:flex;gap:10px;align-items:center;font-size:14px;color:var(--mute);transition:color .3s}
.ax-steps li::before{content:"";width:18px;height:18px;border-radius:50%;border:2px solid var(--line);flex:none;box-sizing:border-box;display:grid;place-items:center;color:#fff;font-size:11px}
.ax-steps li.run{color:var(--ink);font-weight:600}
.ax-steps li.run::before{border-color:var(--brand2);border-top-color:transparent;animation:ax-spin .7s linear infinite}
.ax-steps li.done{color:var(--ink)}
.ax-steps li.done::before{content:"\\2713";background:var(--ok);border-color:var(--ok)}
.fld--landed input,.fld--landed textarea{animation:ax-land 1.6s ease backwards;animation-delay:var(--d,0ms)}
.ax-found h4{margin:14px 0 6px;font-size:13px;opacity:.7}
.ax-found ul{margin:0;padding-left:18px;display:grid;gap:3px;font-size:14px}
@keyframes ax-in{from{opacity:0}}
@keyframes ax-scan{to{top:170px}}
@keyframes ax-spin{to{transform:rotate(360deg)}}
@keyframes ax-land{from{box-shadow:0 0 0 3px #ffb547,0 0 0 9px #ffb54744}to{box-shadow:0 0 0 0 transparent}}
@media (prefers-reduced-motion:reduce){.ax-beam,.ax-steps li.run::before,.fld--landed input,.fld--landed textarea{animation-duration:.01ms!important}}
`;

export default function ReadingOverlay({ open, step, file, phase }) {
  const t = useT();
  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: CSS }} />
      {open && (
        <div className="ax-ov" role="dialog" aria-modal="true" aria-labelledby="ax-title">
          <div className="ax-modal">
            <div className="ax-doc">
              {Array.from({ length: 8 }, (_, i) => <i key={i} />)}
              <div className="ax-beam" />
            </div>
            <h3 id="ax-title">{phase === 'done' ? t('Your CV has been read') : t('Reading your CV')}</h3>
            <p>{file}</p>
            <div className="ax-bar"><div style={{ width: `${Math.min(100, (step / STEPS.length) * 100)}%` }} /></div>
            <ul className="ax-steps" aria-live="polite">
              {STEPS.map((label, i) => (
                <li key={label} className={i < step ? 'done' : i === step ? 'run' : ''}>{t(label)}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}

/** Extra things found in the CV that the profile form has no field for yet. */
export function FoundCard({ found }) {
  const t = useT();
  const rows = [
    ['Email', found.email ? [found.email] : []],
    ['Experience', found.experience],
    ['Education', found.education],
    ['Languages', found.languages],
    ['Certifications', found.certifications],
  ].filter(([, v]) => Array.isArray(v) && v.length);
  if (!rows.length) return null;
  return (
    <section className="pf-card ax-found" aria-labelledby="ax-found-h">
      <h2 id="ax-found-h">{t('Also found in your CV')}</h2>
      <p className="hint">{t('These are not saved to your profile yet. Copy what you need.')}</p>
      {rows.map(([title, items]) => (
        <div key={title}>
          <h4>{t(title)}</h4>
          <ul>{items.map((x, i) => <li key={i}>{x}</li>)}</ul>
        </div>
      ))}
    </section>
  );
}
