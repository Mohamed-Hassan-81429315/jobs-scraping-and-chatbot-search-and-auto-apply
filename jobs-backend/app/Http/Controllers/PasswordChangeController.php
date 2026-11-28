<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Contracts\Cache\LockTimeoutException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Mail;
use Illuminate\Validation\Rules\Password;
use Illuminate\Validation\ValidationException;

/**
 * Changing a password needs two steps: the correct current password (request) and a
 * 6-digit code that was emailed to the account (verify). Three wrong codes cancel the request.
 */
class PasswordChangeController extends Controller
{
    private const MAX_ATTEMPTS = 3;
    private const TTL = 600;      // seconds the code stays valid
    private const COOLDOWN = 60;  // seconds between two code requests

    public function request(Request $request): JsonResponse
    {
        /** @var User $user */
        $user = $request->user();

        $v = $request->validate([
            'current_password' => ['required', 'string'],
            'password' => ['required', 'string', Password::min(8)->letters()->numbers(), 'confirmed', 'different:current_password'],
        ]);

        if (!Hash::check($v['current_password'], $user->password)) {
            throw ValidationException::withMessages(['current_password' => ['The current password is incorrect.']]);
        }

        $coolKey = "pwchange:cool:{$user->id}";
        if (!Cache::add($coolKey, 1, self::COOLDOWN)) {
            return response()->json(['message' => 'Please wait a minute before requesting another code.'], 429);
        }

        $code = str_pad((string) random_int(0, 999999), 6, '0', STR_PAD_LEFT);
        $key = $this->key($user->id);

        Cache::put($key, [
            'code' => $this->digest($code),
            'password' => Hash::make($v['password']),
            'attempts' => 0,
            'expires_at' => time() + self::TTL,
        ], self::TTL);

        try {
            $app = config('app.name', 'Applyra');
            Mail::raw(
                "Your password change code is {$code}\n\n"
                . "It expires in 10 minutes. If you did not ask to change your password, ignore this email "
                . "and consider changing your password.",
                fn ($m) => $m->to($user->email)->subject("{$app}: your password change code")
            );
        } catch (\Throwable $e) {
            Log::error('Password change email failed: ' . $e->getMessage());
            Cache::forget($key);
            Cache::forget($coolKey);
            return response()->json(['message' => 'We could not send the code. Please try again.'], 502);
        }

        return response()->json([
            'message' => 'Code sent.',
            'expires_in' => self::TTL,
            'attempts' => self::MAX_ATTEMPTS,
        ]);
    }

    public function verify(Request $request): JsonResponse
    {
        /** @var User $user */
        $user = $request->user();
        $request->validate(['code' => ['required', 'digits:6']]);

        $key = $this->key($user->id);
        $lock = Cache::lock($key . ':lock', 10);

        try {
            $lock->block(5);
        } catch (LockTimeoutException) {
            return response()->json(['message' => 'Please try again.'], 429);
        }

        try {
            $data = Cache::get($key);
            if (!$data || ($data['expires_at'] ?? 0) < time()) {
                Cache::forget($key);
                return response()->json(['message' => 'The code expired. Your password was not changed.', 'status' => 'expired'], 410);
            }

            if (!hash_equals($data['code'], $this->digest((string) $request->input('code')))) {
                $data['attempts'] = (int) $data['attempts'] + 1;
                $left = self::MAX_ATTEMPTS - $data['attempts'];

                if ($left <= 0) {
                    Cache::forget($key);
                    return response()->json([
                        'message' => 'Too many wrong codes. Your password was not changed.',
                        'status' => 'locked',
                        'attempts_left' => 0,
                    ], 422);
                }

                Cache::put($key, $data, max(1, $data['expires_at'] - time()));
                return response()->json([
                    'message' => 'That code is not correct.',
                    'status' => 'wrong',
                    'attempts_left' => $left,
                ], 422);
            }

            // correct: apply the stored hash, remove the pending request, sign out other devices
            User::whereKey($user->id)->update(['password' => $data['password']]);
            Cache::forget($key);

            $tokens = $user->tokens();
            $current = $user->currentAccessToken();
            if ($current && isset($current->id)) {
                $tokens->where('id', '!=', $current->id);
            }
            $tokens->delete();

            return response()->json(['message' => 'Password updated.', 'status' => 'done']);
        } finally {
            $lock->release();
        }
    }

    private function key(int|string $userId): string
    {
        return "pwchange:{$userId}";
    }

    private function digest(string $code): string
    {
        return hash_hmac('sha256', $code, (string) config('app.key'));
    }
}
