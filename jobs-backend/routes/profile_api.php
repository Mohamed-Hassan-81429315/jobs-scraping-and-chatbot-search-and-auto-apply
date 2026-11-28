<?php

use App\Http\Controllers\ProfileController;
use Illuminate\Support\Facades\Route;

// Loaded from routes/api.php (so every URL here starts with /api).
Route::prefix('profile')->group(function () {
    Route::get('/public/{slug}', [ProfileController::class, 'publicShow'])->middleware('throttle:60,1');

    Route::middleware('auth:sanctum')->group(function () {
        Route::get('/', [ProfileController::class, 'show']);
        Route::put('/', [ProfileController::class, 'update'])->middleware('throttle:60,1');
        Route::put('/avatar', [ProfileController::class, 'avatar'])->middleware('throttle:20,1');
    });
});
