# Publier le compteur Laravel sur GHCR

## Exécution

Un push sur `dev` du dépôt `EpitechMscProPromo2027/T-CLO-901-MLH-9-1-kube-5` appelle le workflow réutilisable `publier-app.yml` depuis `miroir.yml`. La synchronisation Git et la publication sont deux jobs indépendants. La construction est déclenchée par un changement dans `app/src/` ou dans `.github/workflows/publier-app.yml`. En l’absence de commit de comparaison disponible, elle est effectuée par précaution.

Le workflow de publication accepte uniquement `workflow_call`. Le dépôt et la référence sont contrôlés avant l’appel et avant l’attribution du runner. Une copie des fichiers sur `ManuLeitao/kube` ne peut donc pas lancer la publication. Le workflow historique de synchronisation peut apparaître comme ignoré dans Actions sur le miroir. Son job est lui aussi limité au dépôt Epitech.

## Configuration sur le dépôt Epitech

1. Prévoir un runner auto-hébergé Linux de confiance avec Bash, Git, Python 3, Docker et Buildx. Il doit être compatible avec `actions/checkout@v6` et capable de construire **et d’exécuter** des conteneurs Linux ARM64, nativement ou par émulation. Si le shell ARM64 échoue avec `exec format error`, le workflow utilise `docker/setup-qemu-action` pour enregistrer ARM64 via un conteneur privilégié sur l’hôte Docker, puis reteste le shell. Cette opération nécessite un runner de confiance autorisant ce mode.
2. Dans **Settings → Secrets and variables → Actions**, configurer le secret de dépôt `GHCR_PUSH_TOKEN` avec un jeton personnel classique du compte `ManuLeitao` autorisé à lire et publier les paquets (`read:packages`, `write:packages`). Garder le jeton du miroir séparé. Pour Kubernetes, prévoir ultérieurement un autre jeton limité à la lecture. Ne déposer aucun de ces jetons sur le miroir.
3. Si le premier push a précédé la configuration, ouvrir **Actions → Synchroniser le miroir personnel** sur Epitech, choisir l’exécution du push sur `dev` ayant ajouté le workflow et relancer les jobs. Sans secret, la publication est ignorée avec une notice. Après un changement applicatif ultérieur, relancer de préférence la dernière exécution correspondant à ce changement.

## Contrôle de la livraison

Le job construit l’image depuis `app/src`, vérifie l’architecture, applique les migrations SQLite et lance PHPUnit hors réseau. Il contrôle ensuite le compte et refuse de publier dans un paquet existant non privé. À la première publication, GitHub crée le paquet privé par défaut. Vérifier la visibilité dans **Packages → kube-app** après le premier envoi.

L’image porte le tag `ghcr.io/manuleitao/kube-app:sha-<SHA Git complet>`. Le label OCI de source pointe vers le miroir public et le label de révision vers le commit source. Consulter le résumé du job pour retrouver le digest publié. Pour une livraison reproductible, épingler ce digest dans les futures valeurs Helm. Cette étape ne déploie rien dans Kubernetes.

[Documentation du registre GitHub](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)
