<?php

use Illuminate\Contracts\Console\Kernel;

require __DIR__.'/../vendor/autoload.php';
$app = require __DIR__.'/../bootstrap/app.php';
$app->make(Kernel::class)->bootstrap();

try {
    $app->make('encrypter');
} catch (Throwable $e) {
    fwrite(STDERR, "Invalid APP_KEY for Laravel.\n");
    exit(1);
}

try {
    $connection = $app->make('db')->connection();
    if ($connection->getDriverName() !== 'mysql') {
        throw new RuntimeException();
    }
    $connection->getPdo();
} catch (Throwable $e) {
    fwrite(STDERR, "MySQL connection failed. Check database availability and DB_* settings.\n");
    exit(1);
}
