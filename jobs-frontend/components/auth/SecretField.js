"use client";

import { useState } from 'react';
import './secret-field.css';

/**
 * Masked input with an animated eye toggle (no "Show"/"Hide" text).
 * Use for passwords and for the National ID number.
 *
 *   <SecretField id="national_id" name="national_id" label="الرقم القومي"
 *                inputMode="numeric" digitsOnly maxLength={14} />
 */
export default function SecretField({
  id,
  name,
  label,
  autoComplete,
  error,
  hint,
  minLength,
  maxLength,
  inputMode,
  pattern,
  digitsOnly = false,
  required = true,
  defaultValue,
  showLabel = 'Show',
  hideLabel = 'Hide',
}) {
  const [shown, setShown] = useState(false);
  const describedBy = error ? `${id}-err` : hint ? `${id}-hint` : undefined;

  return (
    <div className="fld">
      <label htmlFor={id}>{label}</label>
      <div className="pw">
        <input
          id={id}
          name={name}
          type={shown ? 'text' : 'password'}
          autoComplete={autoComplete}
          required={required}
          minLength={minLength}
          maxLength={maxLength}
          inputMode={inputMode}
          pattern={pattern}
          defaultValue={defaultValue}
          onInput={
            digitsOnly
              ? (e) => {
                  e.currentTarget.value = e.currentTarget.value.replace(/\D/g, '');
                }
              : undefined
          }
          aria-invalid={error ? 'true' : undefined}
          aria-describedby={describedBy}
        />
        <button
          type="button"
          className={`eye${shown ? ' is-open' : ''}`}
          onClick={() => setShown((v) => !v)}
          aria-pressed={shown}
          aria-label={shown ? hideLabel : showLabel}
          title={shown ? hideLabel : showLabel}
        >
          <svg className="eye-ico" viewBox="0 0 24 24" aria-hidden="true">
            <path className="eye-lid" d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z" />
            <circle className="eye-pupil" cx="12" cy="12" r="3" />
            <path className="eye-slash" d="M4 4l16 16" pathLength="1" />
          </svg>
        </button>
      </div>
      {error ? (
        <p className="err" id={`${id}-err`}>{error}</p>
      ) : hint ? (
        <p className="hint" id={`${id}-hint`}>{hint}</p>
      ) : null}
    </div>
  );
}
