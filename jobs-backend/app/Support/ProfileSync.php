<?php

namespace App\Support;

use App\Models\Profile;
use App\Models\User;

/**
 * Keeps the account page (users columns) and the shareable profile (profiles.data) saying the same thing.
 * Long text is compared after cutting it to the account page's limit, so nothing longer is ever lost.
 */
class ProfileSync
{
    private const CAPS = ['name' => 80, 'headline' => 120, 'location' => 120, 'summary' => 2000];

    private static function str(mixed $v, int $cap): ?string
    {
        if (!is_string($v)) {
            return null;
        }
        $v = trim($v);

        return $v === '' ? null : mb_substr($v, 0, $cap);
    }

    /** @return string[] */
    private static function skills(mixed $v, int $cap): array
    {
        return collect(is_array($v) ? $v : [])
            ->filter(fn ($s) => is_string($s))
            ->map(fn ($s) => mb_substr(trim($s), 0, 40))
            ->filter()
            ->unique(fn ($s) => mb_strtolower($s))
            ->values()
            ->take($cap)
            ->all();
    }

    private static function birth(?User $user): ?string
    {
        try {
            return $user?->birth_date?->format('Y-m-d');
        } catch (\Throwable) {
            return null;
        }
    }

    /** Owner view of /profile: fields still empty there are filled from the account page. */
    public static function fillFromUser(array $data, ?User $user): array
    {
        if (!$user) {
            return $data;
        }
        foreach (self::CAPS as $key => $cap) {
            if (self::str($data[$key] ?? null, 100000) === null) {
                $u = self::str($user->{$key}, $cap);
                if ($u !== null) {
                    $data[$key] = $u;
                }
            }
        }
        if (!self::skills($data['skills'] ?? [], 60)) {
            $u = self::skills($user->skills, 60);
            if ($u) {
                $data['skills'] = $u;
            }
        }
        $personal = is_array($data['personal'] ?? null) ? $data['personal'] : [];
        if (empty($personal['birth_date']) && ($b = self::birth($user))) {
            $personal['birth_date'] = $b;
            $data['personal'] = $personal;
        }

        return $data;
    }

    /** After /profile is saved: copy the shared fields to the account page. */
    public static function toUser(array $data, User $user): void
    {
        $fill = [];
        $name = self::str($data['name'] ?? null, self::CAPS['name']);
        if ($name !== null && mb_strlen($name) >= 2) {
            $fill['name'] = $name;
        }
        foreach (['headline', 'location', 'summary'] as $k) {
            $fill[$k] = self::str($data[$k] ?? null, self::CAPS[$k]);
        }
        $skills = self::skills($data['skills'] ?? [], 50);
        $fill['skills'] = $skills ?: null;

        // Birth date is tied to the national number on the account page, so it is only copied when none is saved.
        $birth = $data['personal']['birth_date'] ?? null;
        if (is_string($birth) && empty($user->national_number) && preg_match('/^(\d{4})-(\d{2})-(\d{2})$/', $birth, $m)
            && checkdate((int) $m[2], (int) $m[3], (int) $m[1]) && (int) $m[1] >= 1900 && $birth < date('Y-m-d')) {
            $fill['birth_date'] = $birth;
        }

        $user->forceFill($fill)->save();
    }

    /** After the account page is saved: copy what it holds to the shareable profile (never clears a field there). */
    public static function toProfile(User $user): void
    {
        $profile = Profile::where('user_id', $user->id)->first();
        if (!$profile) {
            return; // created on the first visit to /profile, which then fills itself from the account page
        }
        $data = is_array($profile->data) ? $profile->data : [];
        $changed = false;

        foreach (self::CAPS as $k => $cap) {
            $u = self::str($user->{$k}, $cap);
            if ($u === null) {
                continue;
            }
            $raw = self::str($data[$k] ?? null, 100000);
            $current = $raw === null ? null : mb_substr($raw, 0, $cap);
            if ($u !== $current) {
                $data[$k] = $u;
                $changed = true;
            }
        }

        $u = self::skills($user->skills, 50);
        if ($u && $u !== self::skills($data['skills'] ?? [], 50)) {
            $data['skills'] = $u;
            $changed = true;
        }

        $b = self::birth($user);
        $personal = is_array($data['personal'] ?? null) ? $data['personal'] : [];
        if ($b && ($personal['birth_date'] ?? null) !== $b) {
            $personal['birth_date'] = $b;
            $data['personal'] = $personal;
            $changed = true;
        }

        if ($changed) {
            $profile->data = $data;
            $profile->save();
        }
    }
}
