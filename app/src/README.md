# Compteur Laravel

La même image sert la page Blade et l’API du compteur sur le port 80. Elle utilise SQLite sans configuration. Pour MySQL, fournir les variables au lancement et exécuter les migrations séparément. Les commandes ci-dessous partent de la racine du dépôt.

## Construire l’image

```sh
docker build --platform linux/arm64 -t kube-laravel:sqlite-mysql app/src
```

La cible ARM64 correspond aux nœuds AWS. Sur un poste x86 sans émulation, omettre `--platform linux/arm64` pour une construction locale native. Le build vérifie les pilotes PDO des deux moteurs. Le contexte exclut les fichiers `.env`, Compose, les bases locales et les dépendances du poste. Composer installe les versions du fichier de verrouillage, y compris PHPUnit pour les tests.

## Démarrer avec SQLite

```sh
docker volume create kube-counter-data
docker run -d --name kube-counter -p 127.0.0.1:8080:80 -v kube-counter-data:/var/lib/laravel kube-laravel:sqlite-mysql
docker logs kube-counter
```

Ouvrir [le compteur](http://127.0.0.1:8080/) après la fin des migrations. Sur un volume neuf, ces appels renvoient successivement 0, 1 et 1 dans le champ `value`.

```sh
curl -fsS http://127.0.0.1:8080/api/counter/count
curl -fsS http://127.0.0.1:8080/api/counter/add
curl -fsS http://127.0.0.1:8080/api/counter/count
```

Au démarrage, le conteneur crée `/var/lib/laravel/database.sqlite` et génère une clé dans `/var/lib/laravel/app.key` si nécessaire. Il applique les migrations avant de lancer Apache. Sauvegarder le volume entier et protéger la clé. Un chemin absolu fourni dans `DB_DATABASE` doit avoir un répertoire parent existant et accessible en écriture à `www-data`. Une `APP_KEY` explicite reste prioritaire et doit être fournie à chaque lancement.

Pour vérifier la persistance, recréer le conteneur avec le même volume, attendre Apache puis relire le compteur. La valeur doit rester à 1.

```sh
docker rm -f kube-counter
docker run -d --name kube-counter -p 127.0.0.1:8080:80 -v kube-counter-data:/var/lib/laravel kube-laravel:sqlite-mysql
docker logs kube-counter
curl -fsS http://127.0.0.1:8080/api/counter/count
```

## Démarrer avec MySQL

Utiliser un serveur MySQL accessible depuis le réseau Docker de l’application. La base et le compte doivent déjà exister. Pour un essai local, créer un fichier privé `laravel-mysql.env` **hors du dépôt** avec ces champs, puis adapter le réseau et le chemin des commandes. Remplacer les deux valeurs entre chevrons. Pour générer une clé, exécuter `docker run --rm --entrypoint php kube-laravel:sqlite-mysql artisan key:generate --show --no-interaction` dans un terminal privé.

```dotenv
DB_CONNECTION=mysql
DB_HOST=mysql
DB_PORT=3306
DB_DATABASE=laravel
DB_USERNAME=laravel
DB_PASSWORD=<mot de passe du compte>
APP_KEY=<clé Laravel stable>
```

```sh
docker run --rm --network kube-test --env-file ../laravel-mysql.env kube-laravel:sqlite-mysql php artisan migrate --force --no-interaction
docker run -d --name kube-counter-mysql --network kube-test --env-file ../laravel-mysql.env -p 127.0.0.1:8081:80 kube-laravel:sqlite-mysql
docker logs kube-counter-mysql
```

Reprendre les appels HTTP sur le port 8081. Si MySQL est inaccessible au démarrage, le conteneur signale l’erreur et s’arrête sans créer de base SQLite. Après rétablissement du serveur, redémarrer le conteneur.

Sur Kubernetes, prévoir un Job de migrations par livraison avant les réplicas. Le Job existant `mysql-init-laravel` prépare seulement la base et le compte. Injecter `DB_PASSWORD` depuis le Secret `mysql-laravel` et partager la même `APP_KEY` entre le Job et les réplicas via un Secret géré par Sealed Secrets.

## Tester sur des données isolées

Après les migrations, lancer PHPUnit sur chaque moteur avec la même image. Réserver ces commandes aux volumes et serveurs de test.

```sh
docker run --rm -v kube-counter-data:/var/lib/laravel kube-laravel:sqlite-mysql vendor/bin/phpunit
docker run --rm --network kube-test --env-file ../laravel-mysql.env kube-laravel:sqlite-mysql vendor/bin/phpunit
```

Pour charger volontairement des données d’exemple, utiliser `php artisan db:seed` avec la configuration de test choisie. Cette opération ajoute dix enregistrements et modifie le compteur.
