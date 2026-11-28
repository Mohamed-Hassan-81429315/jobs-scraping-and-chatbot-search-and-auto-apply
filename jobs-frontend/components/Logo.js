export function LogoMark({ size = 36 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect width="40" height="40" rx="9" fill="#112a46" />
      <rect x=".5" y=".5" width="39" height="39" rx="8.5" stroke="#ffffff" strokeOpacity=".1" />
      <path d="M12 30L20 11.5L28 30" stroke="#ffffff" strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="20" cy="24" r="3.4" fill="#1fe0a0" />
    </svg>
  );
}

export default LogoMark;
