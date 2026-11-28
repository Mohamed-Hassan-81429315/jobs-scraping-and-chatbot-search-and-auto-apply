<?php

namespace App\Http\Controllers;

use App\Models\Profile;
use App\Models\User;
use App\Support\SharedPhoto;
use App\Support\ProfileSync;
use Carbon\Carbon;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Str;
use Illuminate\Validation\ValidationException;

class ProfileController extends Controller
{
    private const MAX_AVATAR_BYTES = 3000000;

    /** Repeatable sections and the rules for each item's fields. */
    private const LISTS = [
        'experience' => [
            'title' => 'required|string|max:120',
            'company' => 'required|string|max:120',
            'location' => 'nullable|string|max:120',
            'from' => 'nullable|date_format:Y-m',
            'to' => 'nullable|date_format:Y-m',
            'current' => 'nullable|boolean',
            'description' => 'nullable|string|max:2000',
        ],
        'education' => [
            'degree' => 'nullable|string|max:60',
            'school' => 'required|string|max:160',
            'field' => 'nullable|string|max:160',
            'from' => 'nullable|digits:4',
            'to' => 'nullable|digits:4',
            'grade' => 'nullable|string|max:60',
        ],
        'courses' => [
            'title' => 'required|string|max:160',
            'provider' => 'nullable|string|max:160',
            'date' => 'nullable|date_format:Y-m',
        ],
        'certificates' => [
            'title' => 'required|string|max:160',
            'issuer' => 'nullable|string|max:160',
            'date' => 'nullable|date_format:Y-m',
            'url' => 'nullable|url:http,https|max:300',
        ],
        'projects' => [
            'title' => 'required|string|max:160',
            'url' => 'nullable|url:http,https|max:300',
            'date' => 'nullable|date_format:Y-m',
            'description' => 'nullable|string|max:2000',
        ],
    ];

    public function show(Request $request): JsonResponse
    {
        $user = $request->user();

        return response()->json(['profile' => $this->present($this->ensure($user), $user)]);
    }

    public function update(Request $request): JsonResponse
    {
        $v = $request->validate($this->rules());
        $user = $request->user();

        $profile = $this->ensure($user);
        $profile->data = $v['data'];
        if (array_key_exists('is_public', $v)) {
            $profile->is_public = (bool) $v['is_public'];
        }
        $profile->save();

        ProfileSync::toUser($profile->data ?? [], $user);

        return response()->json(['profile' => $this->present($profile, $user)]);
    }

    /** Save or remove the ONE photo shared by the header, /account/profile and /profile. */
    public function avatar(Request $request): JsonResponse
    {
        $v = $request->validate(['avatar' => ['nullable', 'string', 'max:4500000']]);
        $avatar = $v['avatar'] ?? null;
        $user = $request->user();

        $raw = null;
        $mime = null;
        if ($avatar !== null) {
            if (!preg_match('#^data:(image/(?:jpeg|png|webp));base64,#', substr($avatar, 0, 40), $m)) {
                throw ValidationException::withMessages(['avatar' => ['Unsupported image type.']]);
            }
            $mime = $m[1];
            $raw = base64_decode(substr($avatar, strlen($m[0])), true);
            if ($raw === false || strlen($raw) > self::MAX_AVATAR_BYTES || @getimagesizefromstring($raw) === false) {
                throw ValidationException::withMessages(['avatar' => ['Invalid image.']]);
            }
        }

        $profile = $this->ensure($user);

        $shared = false;
        try {
            $shared = SharedPhoto::write($user, $raw, $mime);
        } catch (\Throwable $e) {
            report($e);
        }

        // With a shared column, profiles.avatar is only a fallback and is cleared to avoid a stale copy.
        $profile->avatar = $shared ? null : $avatar;
        $profile->save();

        $user->refresh();

        return response()->json(['avatar' => SharedPhoto::read($user) ?? $profile->avatar]);
    }

    /** Read-only profile for the share link. Private data is removed. */
    public function publicShow(string $slug): JsonResponse
    {
        $profile = Profile::with('user')->where('slug', $slug)->where('is_public', true)->first();
        abort_if(!$profile, 404);

        $data = $profile->data ?? [];
        $personal = $data['personal'] ?? [];

        if (!empty($personal['birth_date'])) {
            try {
                $personal['age'] = Carbon::parse($personal['birth_date'])->age;
            } catch (\Throwable) {
            }
        }
        unset($personal['birth_date'], $personal['expected_salary'], $personal['salary_currency']);
        $data['personal'] = $personal;

        return response()->json([
            'profile' => [
                'slug' => $profile->slug,
                'is_public' => true,
                'data' => $data,
                'avatar' => SharedPhoto::read($profile->user) ?? $profile->avatar,
            ],
        ]);
    }

    // ---------------------------------------------------------------

    private function rules(): array
    {
        $rules = [
            'is_public' => ['sometimes', 'boolean'],
            'data' => ['required', 'array'],
            'data.name' => ['required', 'string', 'min:2', 'max:100'],
            'data.headline' => ['nullable', 'string', 'max:120'],
            'data.location' => ['nullable', 'string', 'max:120'],
            'data.summary' => ['nullable', 'string', 'max:3000'],

            'data.personal' => ['nullable', 'array'],
            'data.personal.birth_date' => ['nullable', 'date', 'before:today'],
            'data.personal.nationality' => ['nullable', 'string', 'max:60'],
            'data.personal.gender' => ['nullable', 'in:male,female'],
            'data.personal.marital_status' => ['nullable', 'in:single,married,divorced,widowed'],
            'data.personal.expected_salary' => ['nullable', 'integer', 'min:0', 'max:100000000'],
            'data.personal.salary_currency' => ['nullable', 'in:EGP,USD,SAR,AED,EUR'],

            'data.links' => ['nullable', 'array', 'max:8'],
            'data.links.*.type' => ['required', 'in:linkedin,github,website,twitter,facebook,behance,email,phone'],
            'data.links.*.value' => ['required', 'string', 'max:200'],

            'data.skills' => ['nullable', 'array', 'max:60'],
            'data.skills.*' => ['string', 'max:40'],
            'data.interests' => ['nullable', 'array', 'max:20'],
            'data.interests.*' => ['string', 'max:40'],
        ];

        foreach (self::LISTS as $list => $fields) {
            $rules["data.$list"] = ['nullable', 'array', 'max:30'];
            $rules["data.$list.*.id"] = ['required', 'string', 'max:40'];
            foreach ($fields as $field => $rule) {
                $rules["data.$list.*.$field"] = $rule;
            }
        }

        return $rules;
    }

    private function ensure(User $user): Profile
    {
        return Profile::firstOrCreate(
            ['user_id' => $user->id],
            [
                'slug' => $this->makeSlug($user->name),
                'is_public' => true,
                'data' => ['name' => $user->name],
            ]
        );
    }

    private function makeSlug(string $name): string
    {
        $base = Str::limit(Str::slug($name) ?: 'user', 40, '');
        do {
            $slug = $base . '-' . Str::lower(Str::random(6));
        } while (Profile::where('slug', $slug)->exists());

        return $slug;
    }

    private function present(Profile $p, ?User $user = null): array
    {
        return [
            'slug' => $p->slug,
            'is_public' => $p->is_public,
            'data' => ProfileSync::fillFromUser($p->data ?? [], $user),
            'avatar' => SharedPhoto::read($user) ?? $p->avatar,
        ];
    }
}
