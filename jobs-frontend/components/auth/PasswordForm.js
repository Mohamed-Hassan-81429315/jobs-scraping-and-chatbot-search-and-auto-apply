"use client";

import { useActionState, useState } from 'react';
import { requestPasswordChangeAction } from '../../app/auth/password-change-actions';
import PasswordField from './PasswordField';
import SubmitButton from './SubmitButton';
import PasswordChangeDialog from './PasswordChangeDialog';

const INITIAL = { errors: {}, error: '', success: '', values: {} };

const RESULTS = {
  done: { ok: true, text: 'Your password was updated. Other devices were signed out.' },
  locked: { ok: false, text: 'Too many wrong codes. Your password was not changed.' },
  expired: { ok: false, text: 'The code expired. Your password was not changed.' },
  cancel: { ok: false, text: 'Cancelled. Your password was not changed.' },
};

export default function PasswordForm() {
  const [state, action] = useActionState(requestPasswordChangeAction, INITIAL);
  const [dismissed, setDismissed] = useState(0);
  const [result, setResult] = useState(null); // { at, ok, text }

  const open = state.success === 'code-sent' && state.sentAt && dismissed !== state.sentAt;
  // a result only belongs to the request it was produced for; a new request hides it
  const shown = result && result.at === state.sentAt ? result : null;

  const finish = (kind) => {
    setDismissed(state.sentAt);
    setResult({ at: state.sentAt, ...(RESULTS[kind] || RESULTS.cancel) });
  };

  return (
    <>
      <form action={action} className="auth-form">
        {state.error && <p className="alert" role="alert">{state.error}</p>}
        {shown && <p className={`alert${shown.ok ? ' ok' : ''}`} role={shown.ok ? 'status' : 'alert'}>{shown.text}</p>}

        <PasswordField
          id="current_password"
          name="current_password"
          label="Current password"
          autoComplete="current-password"
          error={state.errors.current_password}
        />
        <PasswordField
          id="password"
          name="password"
          label="New password"
          autoComplete="new-password"
          minLength={8}
          hint="At least 8 characters, with letters and numbers."
          error={state.errors.password}
        />
        <PasswordField
          id="password_confirmation"
          name="password_confirmation"
          label="Confirm new password"
          autoComplete="new-password"
          minLength={8}
          error={state.errors.password_confirmation}
        />

        <SubmitButton pendingLabel="Sending code...">Update password</SubmitButton>
      </form>

      {open ? <PasswordChangeDialog key={state.sentAt} onFinish={finish} onCancel={() => finish('cancel')} /> : null}
    </>
  );
}
