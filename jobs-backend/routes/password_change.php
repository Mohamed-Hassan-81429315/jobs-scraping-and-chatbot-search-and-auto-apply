<?php

use App\Http\Controllers\PasswordChangeController;
use Illuminate\Support\Facades\Route;

// Loaded from routes/api.php (every URL starts with /api).
Route::prefix('auth/password/change')->middleware('auth:sanctum')->group(function () {
    Route::post('/request', [PasswordChangeController::class, 'request'])->middleware('throttle:5,1');
    Route::post('/verify', [PasswordChangeController::class, 'verify'])->middleware('throttle:12,1');
});
