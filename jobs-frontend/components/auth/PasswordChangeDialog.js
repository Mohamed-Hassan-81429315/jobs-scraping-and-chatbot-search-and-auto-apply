"use client";

import { useActionState, useEffect, useRef } from 'react';
import { verifyPasswordChangeAction } from '../../app/auth/password-change-actions';
import Field from './Field';
import SubmitButton from './SubmitButton';
import './password-change.css';

const INITIAL = { status: 'idle', error: '', attemptsLeft: 3 };
const FINAL = new Set(['done', 'locked', 'expired']);

export default function PasswordChangeDialog({ onFinish, onCancel }) {
  const [state, action] = useActionState(verifyPasswordChangeAction, INITIAL);
  const ref = useRef(null);
  const isFinal = FINAL.has(state.status);

  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
    return () => { if (dialog?.open) dialog.close(); };
  }, []);

  const close = () => (isFinal ? onFinish(state.status) : onCancel());
  const left = state.attemptsLeft;

  return (
    <dialog ref={ref} className="pc-dialog" aria-labelledby="pc-title" onClose={close}>
      <div className="pc-card">
        {state.status === 'done' ? (
          <>
            <h2 id="pc-title">Password updated</h2>
            <p className="alert ok" role="status">Your password was changed. Other devices were signed out.</p>
            <button type="button" className="auth-submit" onClick={close}>Done</button>
          </>
        ) : isFinal ? (
          <>
            <h2 id="pc-title">Password not changed</h2>
            <p className="alert" role="alert">{state.error}</p>
            <button type="button" className="auth-submit" onClick={close}>Close</button>
          </>
        ) : (
          <>
            <h2 id="pc-title">Enter the code</h2>
            <p className="pc-lead">
              We emailed you a 6-digit code. You have{' '}
              <span className={`pc-tries${left <= 1 ? ' is-low' : ''}`}>{left} {left === 1 ? 'try' : 'tries'}</span> left.
            </p>
            <form action={action} className="auth-form">
              {state.error && <p className="alert" role="alert">{state.error}</p>}
              <Field
                id="pc-code"
                name="code"
                label="Code"
                autoComplete="one-time-code"
                inputMode="numeric"
                pattern="[0-9]{6}"
                maxLength={6}
                autoFocus
              />
              <SubmitButton pendingLabel="Checking...">Confirm</SubmitButton>
              <button type="button" className="btn-ghost" onClick={onCancel}>Cancel</button>
            </form>
          </>
        )}
      </div>
    </dialog>
  );
}
