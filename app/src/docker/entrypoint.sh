#!/bin/sh
set -eu

# Keep the standard PHP image behaviour for maintenance commands.
case "$1" in
    apache2-foreground|php|vendor/bin/phpunit) ;;
    *) exec docker-php-entrypoint "$@" ;;
esac

export DB_CONNECTION="${DB_CONNECTION:-sqlite}"
if [ -n "${DATABASE_URL:-}" ]; then
    case "$DATABASE_URL" in
        "$DB_CONNECTION":*) ;;
        *) echo "DATABASE_URL conflicts with DB_CONNECTION" >&2; exit 1 ;;
    esac
fi
case "$DB_CONNECTION" in
    sqlite)
        export DB_DATABASE="${DB_DATABASE:-$SQLITE_DATABASE}"
        data=/var/lib/laravel
        install -d -m 750 -o www-data -g www-data "$data"
        if [ -z "${APP_KEY:-}" ]; then
            # Keep the key stable across restarts, including concurrent starts.
            (
                flock -x 9
                if [ ! -e "$data/app.key" ]; then
                    tmp=$(mktemp "$data/.key.XXXXXX")
                    php -r 'echo "base64:", base64_encode(random_bytes(32));' > "$tmp"
                    mv -T "$tmp" "$data/app.key"
                fi
            ) 9< "$data"
            APP_KEY=$(cat "$data/app.key")
            : "${APP_KEY:?Empty SQLite key file}"
            export APP_KEY
        fi
        if [ ! -f "$DB_DATABASE" ]; then
            runuser -u www-data -- touch -- "$DB_DATABASE"
        fi
        if [ "$1" = apache2-foreground ]; then
            runuser -u www-data -- php artisan migrate --force --no-interaction
        fi
        ;;
    mysql)
        : "${APP_KEY:?APP_KEY is required for MySQL}"
        # Migrations run separately, once per release.
        if [ "$1" = apache2-foreground ]; then
            runuser -u www-data -- php docker/check-mysql.php
        fi
        ;;
    *)
        echo "DB_CONNECTION must be sqlite or mysql" >&2
        exit 1
        ;;
esac

exec docker-php-entrypoint "$@"
