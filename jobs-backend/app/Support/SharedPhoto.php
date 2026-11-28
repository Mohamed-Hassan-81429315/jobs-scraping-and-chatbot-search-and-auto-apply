<?php

namespace App\Support;

use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/**
 * One profile photo for the whole app.
 *
 * The header menu and /account/profile already read a photo column on the `users` table.
 * This class reads and writes that SAME column (same disk, same folder, same value format as
 * the value that is already stored), so a change made on either page shows up on the other.
 * If no such column exists, callers fall back to profiles.avatar.
 */
class SharedPhoto
{
    private const COLUMNS = [
        'avatar_path', 'avatar_url', 'avatar',
        'profile_photo_path', 'profile_photo_url', 'profile_photo',
        'photo_path', 'photo_url', 'photo',
        'profile_image', 'profile_picture', 'image', 'picture',
    ];

    private const MAX_EMBED = 1500000; // bytes; larger files are not inlined as data URLs

    private static ?array $cols = null;

    private static function columns(): array
    {
        return self::$cols ??= array_values(array_intersect(self::COLUMNS, Schema::getColumnListing('users')));
    }

    /** The users column that holds the photo (prefers one that is filled in for this user). */
    public static function column(User $user): ?string
    {
        $cols = self::columns();
        if (!$cols) {
            return null;
        }
        foreach ($cols as $c) {
            if (!empty($user->getAttribute($c))) {
                return $c;
            }
        }

        return $cols[0];
    }

    /** The current photo as a data URL, or null (no photo / not readable / too large). */
    public static function read(?User $user): ?string
    {
        if (!$user) {
            return null;
        }
        try {
            $col = self::column($user);
            if (!$col) {
                return null;
            }
            $value = trim((string) ($user->getAttribute($col) ?? ''));
            if ($value === '') {
                return null;
            }
            if (str_starts_with($value, 'data:image/')) {
                return $value;
            }
            $loc = self::locate($value);
            if (!$loc) {
                return null;
            }
            $disk = Storage::disk($loc[0]);
            if ($disk->size($loc[1]) > self::MAX_EMBED) {
                return null;
            }
            $mime = $disk->mimeType($loc[1]) ?: 'image/jpeg';
            if (!str_starts_with($mime, 'image/')) {
                return null;
            }

            return 'data:' . $mime . ';base64,' . base64_encode($disk->get($loc[1]));
        } catch (\Throwable $e) {
            report($e);

            return null;
        }
    }

    /**
     * Save (or remove, when $raw is null) the photo in the shared column.
     * Returns false when there is no shared column, so the caller can use its own store.
     */
    public static function write(User $user, ?string $raw, ?string $mime): bool
    {
        $col = self::column($user);
        if (!$col) {
            return false;
        }

        $old = trim((string) ($user->getAttribute($col) ?? ''));
        $oldLoc = ($old !== '' && !str_starts_with($old, 'data:')) ? self::locate($old) : null;

        if ($raw === null) {
            if ($oldLoc) {
                self::forget($oldLoc);
            }
            DB::table('users')->where('id', $user->id)->update([$col => null]);

            return true;
        }

        // Copy the style of the value already stored (this user's, else another user's).
        $ref = $old !== '' ? $old : self::sample($col, (int) $user->id);
        $refLoc = ($ref === $old)
            ? $oldLoc
            : (($ref !== '' && !str_starts_with($ref, 'data:')) ? self::locate($ref) : null);

        if (str_starts_with($ref, 'data:')) {
            $value = 'data:' . $mime . ';base64,' . base64_encode($raw);
        } else {
            $disk = $refLoc[0] ?? 'public';
            $dir = $refLoc ? trim(str_replace('\\', '/', dirname($refLoc[1])), './') : 'avatars';
            $ext = ['image/jpeg' => 'jpg', 'image/png' => 'png', 'image/webp' => 'webp'][$mime] ?? 'jpg';
            $path = ($dir !== '' ? $dir . '/' : '') . $user->id . '-' . Str::lower(Str::random(12)) . '.' . $ext;

            Storage::disk($disk)->put($path, $raw);

            $prefix = '';
            if ($refLoc && str_ends_with($ref, $refLoc[1])) {
                $prefix = substr($ref, 0, -strlen($refLoc[1])); // keeps "/storage/", "https://host/storage/", ...
            }
            $value = $prefix . $path;

            if ($oldLoc && $oldLoc[1] !== $path) {
                self::forget($oldLoc);
            }
        }

        DB::table('users')->where('id', $user->id)->update([$col => $value]);

        return true;
    }

    // ------------------------------------------------------------------

    private static function forget(array $loc): void
    {
        try {
            Storage::disk($loc[0])->delete($loc[1]);
        } catch (\Throwable) {
        }
    }

    private static function sample(string $col, int $exceptId): string
    {
        try {
            return (string) (DB::table('users')
                ->where('id', '!=', $exceptId)
                ->whereNotNull($col)
                ->where($col, '!=', '')
                ->orderByDesc('id')
                ->value($col) ?? '');
        } catch (\Throwable) {
            return '';
        }
    }

    private static function disks(): array
    {
        $out = [];
        foreach (array_keys((array) config('filesystems.disks')) as $name) {
            if (config("filesystems.disks.$name.driver") === 'local') {
                $out[] = $name;
            }
        }
        usort($out, fn ($a, $b) => ($b === 'public') <=> ($a === 'public'));

        return $out;
    }

    /** Find which local disk holds a stored value (path, "/storage/..." path or full URL). */
    private static function locate(string $value): ?array
    {
        $path = parse_url($value, PHP_URL_PATH);
        $path = urldecode(ltrim(is_string($path) && $path !== '' ? $path : $value, '/'));

        $variants = array_values(array_unique(array_filter([
            $path,
            preg_replace('#^(storage|public|api)/#', '', $path),
            preg_replace('#^storage/app/(public/)?#', '', $path),
        ])));

        foreach (self::disks() as $disk) {
            foreach ($variants as $p) {
                try {
                    if (Storage::disk($disk)->exists($p)) {
                        return [$disk, $p];
                    }
                } catch (\Throwable) {
                }
            }
        }

        return null;
    }
}
