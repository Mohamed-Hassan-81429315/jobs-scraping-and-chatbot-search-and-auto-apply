<?php

use App\Http\Controllers\AuthController;
use App\Http\Controllers\ChatController;
use App\Http\Controllers\JobController;
use Illuminate\Support\Facades\Route;
use App\Http\Controllers\PasswordResetController;



Route::get('/stats', [JobController::class, 'stats']);
Route::get('/jobs', [JobController::class, 'index']);
Route::get('/suggest', [JobController::class, 'suggest']);
Route::post('/chat', [ChatController::class, 'message'])->middleware('throttle:600,1');
Route::post('/chat/stream', [ChatController::class, 'stream'])->middleware('throttle:600,1');

Route::prefix('auth')->group(function () {
    Route::post('/register', [AuthController::class, 'register'])->middleware('throttle:10,1');
    Route::post('/login', [AuthController::class, 'login'])->middleware('throttle:20,1');

    Route::middleware('auth:sanctum')->group(function () {
        Route::get('/me', [AuthController::class, 'me']);
        Route::post('/logout', [AuthController::class, 'logout']);
        // disabled: password changes now need an email code (routes/password_change.php)
        // Route::put('/password', [AuthController::class, 'updatePassword']);
    });
});

Route::prefix('auth')->middleware('throttle:5,1')->group(function () {
    Route::post('/forgot-password', [PasswordResetController::class, 'forgot']);
    Route::post('/reset-password', [PasswordResetController::class, 'reset']);
});

Route::post('/forgot-password', [\App\Http\Controllers\AuthController::class, 'forgotPassword'])->middleware('throttle:10,1');
Route::post('/reset-password', [\App\Http\Controllers\AuthController::class, 'resetPassword'])->middleware('throttle:10,1');
// disabled: password changes now need an email code (routes/password_change.php)
// Route::post('/update-password', [\App\Http\Controllers\AuthController::class, 'updatePassword'])->middleware('auth:sanctum');

require __DIR__ . '/chat.php';

// --- account profile: photo, CV, CV auto-fill, national number (moved off /profile) ---
Route::prefix('account-profile')->middleware('auth:sanctum')->group(function () {
    $c = \App\Http\Controllers\AccountProfileController::class;
    Route::get('/', [$c, 'show']);
    Route::put('/', [$c, 'update'])->middleware('throttle:30,1');
    Route::get('/national-number', [$c, 'nationalNumber'])->middleware('throttle:10,1');
    Route::get('/photo', [$c, 'photo']);
    Route::post('/photo', [$c, 'uploadPhoto'])->middleware('throttle:20,1');
    Route::delete('/photo', [$c, 'deletePhoto']);
    Route::get('/cv', [$c, 'downloadCv']);
    Route::post('/cv', [$c, 'uploadCv'])->middleware('throttle:10,1');
    Route::post('/cv/autofill', [$c, 'autofill'])->middleware('throttle:20,1');
    Route::delete('/cv', [$c, 'deleteCv']);
});

require __DIR__ . '/profile_api.php';

// --- password change with emailed code (fix7) ---
Route::prefix('auth/password/change')->middleware('auth:sanctum')->group(function () {
    Route::post('/request', [\App\Http\Controllers\PasswordChangeController::class, 'request'])->middleware('throttle:5,1');
    Route::post('/verify', [\App\Http\Controllers\PasswordChangeController::class, 'verify'])->middleware('throttle:12,1');
});
