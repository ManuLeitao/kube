FROM php:8.2-apache

RUN docker-php-ext-install pdo_mysql opcache \
    && php -r 'exit(array_diff(["sqlite", "mysql"], PDO::getAvailableDrivers()) ? 1 : 0);' \
    && apt-get update && apt-get install -y --no-install-recommends git unzip \
    && rm -rf /var/lib/apt/lists/*

COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
WORKDIR /var/www/html
COPY composer.json composer.lock ./
RUN composer install --no-interaction --prefer-dist --no-scripts --no-autoloader --no-progress

COPY . .
RUN composer dump-autoload --optimize --no-interaction \
    && chown -R www-data:www-data storage bootstrap/cache \
    && install -d -o www-data -g www-data -m 750 /var/lib/laravel

ENV APACHE_DOCUMENT_ROOT=/var/www/html/public \
    SQLITE_DATABASE=/var/lib/laravel/database.sqlite
RUN sed -ri 's!/var/www/html!${APACHE_DOCUMENT_ROOT}!g' /etc/apache2/sites-available/*.conf \
    && a2enmod rewrite

COPY docker/php/opcache.ini /usr/local/etc/php/conf.d/opcache.ini
COPY --chmod=755 docker/entrypoint.sh /usr/local/bin/laravel-entrypoint
ENTRYPOINT ["laravel-entrypoint"]
CMD ["apache2-foreground"]
