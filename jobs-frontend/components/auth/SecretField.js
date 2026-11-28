"use client";

import { useState } from 'react';
import './secret-field.css';

// Layout lives here (inline) so no stylesheet can push the eye out of the middle:
// input and button share ONE grid cell; the button is centred in it.
const WRAP = { position: 'relative', display: 'grid', alignItems: 'center' };
const INPUT = { gridArea: '1 / 1', width: '100%', boxSizing: 'border-box', margin: 0, paddingInlineEnd: 52 };
const EYE = {
  gridArea: '1 / 1',
  justifySelf: 'end',
  alignSelf: 'center',
  position: 'static',
  inset: 'auto',
  transform: 'none',
  margin: '0 8px',
  width: 36,
  height: 36,
  padding: 0,
  lineHeight: 0,
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  zIndex: 1,
};

/**
 * Masked input with an animated eye toggle (no "Show"/"Hide" text).
 * Use for passwords and for the National ID number.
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
      <div className="pw" style={WRAP}>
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
          style={INPUT}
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
          style={EYE}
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
