<?php

namespace App\Mail;

use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Mail\Mailables\Envelope;

/** Same look as the password-reset verification email, for the "change password" flow. */
class PasswordChangeCodeMail extends Mailable
{
    public function __construct(
        public string $userName,
        public string $code,
        public int $minutes = 10,
    ) {
    }

    public function envelope(): Envelope
    {
        $app = config('app.name', 'Applyra');

        return new Envelope(subject: "[{$app}] Your password change verification code");
    }

    public function content(): Content
    {
        return new Content(
            view: 'emails.password-change-code',
            text: 'emails.password-change-code-text',
            with: ['appName' => config('app.name', 'Applyra')],
        );
    }
}
