import AccountPhotoBridge from '../../../components/profile/AccountPhotoBridge';

// Wraps the existing /account/profile page; the page itself is not modified.
export default function AccountProfileLayout({ children }) {
  return (
    <>
      {children}
      <AccountPhotoBridge />
    </>
  );
}
