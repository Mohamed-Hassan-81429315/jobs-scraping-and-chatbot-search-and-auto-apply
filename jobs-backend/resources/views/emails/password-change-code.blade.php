<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<title>{{ $appName }}: your password change verification code</title>
</head>
<body style="margin:0;padding:0;background:#ffffff;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;">
  <tr>
    <td align="center" style="padding:32px 16px;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:400px;font-family:Arial,Helvetica,sans-serif;color:#202124;">

        <!-- logo -->
        <tr>
          <td align="center" style="padding-bottom:18px;">
            <table role="presentation" cellpadding="0" cellspacing="0" border="0">
              <tr>
                <td width="32" height="32" align="center" valign="middle" bgcolor="#0f1b2d"
                    style="background:#0f1b2d;border-radius:8px;color:#ffffff;font-size:19px;font-weight:700;line-height:32px;font-family:Arial,Helvetica,sans-serif;">A</td>
                <td style="padding-left:10px;font-size:17px;font-weight:700;color:#202124;font-family:Arial,Helvetica,sans-serif;">{{ $appName }}</td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- heading -->
        <tr>
          <td align="center" style="padding:0 0 22px;font-size:19px;line-height:26px;color:#202124;">
            Please verify your identity, <strong>{{ $userName }}</strong>
          </td>
        </tr>

        <!-- card -->
        <tr>
          <td style="border:1px solid #d0d7de;border-radius:8px;padding:14px 14px 10px;font-size:12px;line-height:16px;color:#202124;">
            <p style="margin:0 0 18px;font-size:12px;line-height:16px;">Here is your {{ $appName }} password change verification code:</p>

            <p style="margin:0 0 20px;text-align:center;font-size:24px;line-height:28px;font-weight:700;letter-spacing:8px;color:#202124;">
              {{ $code }}
            </p>

            <p style="margin:0 0 12px;">This code is valid for <strong>{{ $minutes }} minutes</strong> and can only be used once.</p>

            <p style="margin:0 0 12px;"><strong>Please don&rsquo;t share this code with anyone:</strong> we&rsquo;ll never ask for it on the phone or via email.</p>

            <p style="margin:0 0 4px;">Thanks,<br>The {{ $appName }} Team</p>
          </td>
        </tr>

        <!-- footer note -->
        <tr>
          <td style="padding:16px 0 14px;font-size:10px;line-height:14px;color:#5f6368;border-bottom:1px solid #dadce0;">
            You&rsquo;re receiving this email because a password change was requested for your {{ $appName }} account.
            If this wasn&rsquo;t you, please ignore this email and your password will stay unchanged.
          </td>
        </tr>
        <tr>
          <td align="center" style="padding-top:14px;font-size:9px;line-height:12px;color:#80868b;">
            {{ $appName }} &middot; Automated message, please do not reply.
          </td>
        </tr>

      </table>
    </td>
  </tr>
</table>
</body>
</html>
