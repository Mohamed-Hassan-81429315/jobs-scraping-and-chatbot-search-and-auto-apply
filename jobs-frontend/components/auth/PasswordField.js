"use client";

import SecretField from './SecretField';

// Keeps existing imports (LoginForm, RegisterForm, PasswordForm) working unchanged.
export default function PasswordField(props) {
  return <SecretField {...props} />;
}
