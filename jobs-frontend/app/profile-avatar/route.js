import { api, getToken } from '../../lib/auth';

export const dynamic = 'force-dynamic';

// Streams the signed-in user's saved avatar (a data URL in the database) as a real image,
// so the header does not have to inline up to 700 KB of base64 on every page.
export async function GET() {
  const token = await getToken();
  if (!token) return new Response(null, { status: 401 });

  const res = await api('/profile', { token });
  const m = res.ok ? /^data:(image\/(?:jpeg|png|webp));base64,(.+)$/s.exec(res.data?.profile?.avatar || '') : null;
  if (!m) return new Response(null, { status: 404 });

  return new Response(Buffer.from(m[2], 'base64'), {
    headers: {
      'Content-Type': m[1],
      'Cache-Control': 'private, max-age=300',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}
