# Compteur Laravel sur Kubernetes

Le chart sert le front Blade et l’API du compteur avec la même image Linux ARM64. La release prévue est `laravel` dans le namespace `projet-kube`. Le domaine cible est `https://app.34.251.243.113.sslip.io`. L’Ingress utilise la classe Traefik, le point d’entrée `websecure` et le ClusterIssuer `letsencrypt-prod`. Cert-manager doit créer le Secret TLS `app-public-tls`.

## Vérifier sans déployer

Depuis la racine du dépôt avec Helm et Python 3 muni de PyYAML, exécuter les commandes suivantes.

```sh
helm lint app/charts/laravel --strict --namespace projet-kube --kube-version 1.31.0
helm template laravel app/charts/laravel -n projet-kube --kube-version 1.31.0
python scripts/test-laravel-chart.py -v
helm template laravel app/charts/laravel -n projet-kube --kube-version 1.31.0 | docker run --rm -i ghcr.io/yannh/kubeconform:v0.6.7 -strict -summary -kubernetes-version 1.31.0
```

Le rendu contient une ConfigMap, un Job de migrations, un Deployment, un Service ClusterIP et un Ingress. Ces contrôles ne contactent pas le cluster. Le chart ne crée ni base de données ni Secret en clair.

Pour tester le Job avec l’image privée du chart, utiliser un moteur Docker local compatible ARM64 et authentifié sur GHCR.

```sh
python scripts/test-laravel-migrations.py
```

Le script démarre MySQL 8.0.46 sur un réseau Docker interne avec des identifiants éphémères, sans exposer de port. Il utilise les arguments, l’image, la ConfigMap et l’identité Unix du Job rendu. Il vérifie la première migration, la seconde exécution sans modification du compteur, les mauvais identifiants, une panne prolongée, le retour de MySQL et un conflit de table simulé dans la base jetable. Les conteneurs et le réseau sont nettoyés en fin de test.

## Préparer les dépendances

| Secret dans projet-kube | Champ | Origine |
| --- | --- | --- |
| `mysql-laravel` | `DB_PASSWORD` | Application DB existante |
| `laravel-app` | `APP_KEY` | SealedSecret de l’application, clé commune aux réplicas |
| `ghcr-pull-secret` | `.dockerconfigjson` | SealedSecret de type `kubernetes.io/dockerconfigjson` avec un jeton GHCR limité à la lecture |

Le contrôleur Sealed Secrets est déjà installé sur le cluster. Il permet de conserver dans le miroir public uniquement les données chiffrées. Le scellement strict lie chaque valeur au nom du Secret et au namespace. Un changement de nom ou de namespace exige un nouveau scellement. Conserver la sauvegarde des clés du contrôleur pour une reconstruction du cluster.

Les deux SealedSecrets applicatifs sont déjà versionnés. Le job temporaire de scellement sur le dépôt Epitech a utilisé le secret Actions `GHCR_PULL_TOKEN` puis a été retiré. Modifier ce secret dans GitHub ne renouvelle pas automatiquement le manifeste. Pour une rotation, sceller le nouveau jeton pour le même nom et le même namespace, vérifier le téléchargement sur le cluster, puis révoquer l’ancien jeton.

Les manifests chiffrés résident dans `app/gitops/app/manifests/`, hors du chart. Le script `scripts/seal-laravel-credentials.py` utilise Python 3, PyYAML et `kubeseal`. Il refuse d’écraser un manifeste existant. Ne pas régénérer `APP_KEY` à chaque livraison. Pour la première création uniquement, utiliser le certificat public authentifié du contrôleur du cluster cible.

```sh
python scripts/seal-laravel-credentials.py --cert /chemin/cluster.crt --app-key
python scripts/seal-laravel-credentials.py --cert /chemin/cluster.crt --ghcr-user ManuLeitao
```

La deuxième commande demande le jeton en saisie masquée. Utiliser uniquement un jeton `read:packages` qui peut lire `ghcr.io/manuleitao/kube-app`. Ne jamais fournir le jeton de publication, ni placer un jeton dans les valeurs Helm, les arguments de commande ou les logs.

## Ordonner les migrations avec Argo CD

La future Application APP doit réunir le chart et les deux SealedSecrets de `app/gitops/app/manifests/`. Les vagues ci-dessous s’appliquent à une synchronisation complète de cette Application. Elles ne coordonnent pas deux Applications distinctes. Avant la première livraison APP, vérifier que l’Application DB a terminé le Job `mysql-init-laravel`, qui prépare le compte et la base, et que le Secret `mysql-laravel` existe.

| Vague | Ressources APP | Fonction |
| ---: | --- | --- |
| -2 | SealedSecrets `laravel-app` et `ghcr-pull-secret` | Fournir la clé et l’accès au registre |
| -1 | ConfigMap `laravel-config` | Configurer le Job et les pods web |
| 0 | Job `laravel-migrations`, hook `Sync` | Vérifier la connexion, puis appliquer le schéma |
| 1 | Deployment et Service | Lancer le remplacement progressif après le succès du Job |
| 2 | Ingress | Exposer la version prête sur le domaine public |

Le hook utilise la même image par digest, le même compte MySQL, les mêmes Secrets et les mêmes ressources que le conteneur web. Un seul pod de migration est demandé. Son label `app.kubernetes.io/name` est `laravel-migrations` pour l’exclure des sélecteurs web. Il s’exécute sous l’UID 33 sans jeton de compte de service et sans privilège Linux supplémentaire.

Par défaut, le Job effectue au plus 12 contrôles avec `php docker/check-mysql.php`, limités à 5 secondes chacun et espacés de 5 secondes en cas d’échec. La section `migrations` de `values.yaml` permet d’ajuster ces délais. Le délai global de 300 secondes inclut l’attente et les migrations. Après validation de la clé Laravel et de la connexion, le Job lance une seule commande.

```sh
php artisan migrate --force --no-interaction
```

Une nouvelle synchronisation complète peut relancer le hook. Laravel consulte la table `migrations` pour ignorer les migrations déjà terminées. Les réplicas web n’exécutent pas cette commande. Éviter les synchronisations sélectives qui ignorent les hooks et les installations directes avec Helm, qui n’appliquent pas cet ordre Argo CD.

### Diagnostiquer un échec

Le Job ne redémarre pas après une erreur SQL (`restartPolicy: Never`, `backoffLimit: 0`). L’échec du hook bloque les vagues suivantes pour cette synchronisation. Les réplicas existants restent en place, mais la disponibilité dépend aussi de la compatibilité du schéma avec l’ancienne version. Prévoir des migrations rétrocompatibles, car MySQL peut avoir appliqué une partie des changements avant une erreur. Aucun rollback de la base n’est automatique.

La politique `BeforeHookCreation` remplace le Job au prochain lancement. Relever les événements et les logs avant de relancer une synchronisation complète. Sur le cluster cible, une fois APP installée, utiliser les commandes suivantes.

```sh
kubectl -n projet-kube describe job laravel-migrations
kubectl -n projet-kube logs job/laravel-migrations -c migrate
kubectl -n projet-kube get pods -l app.kubernetes.io/component=migrations
```

En cas d’erreur de connexion, contrôler le Service MySQL, la disponibilité des Secrets et les droits du compte Laravel. En cas d’erreur SQL, examiner le schéma et la table `migrations` avant toute nouvelle tentative. Voir les [phases et vagues de synchronisation Argo CD](https://argo-cd.readthedocs.io/en/stable/user-guide/sync-waves/).

## Exploitation

- **Image.** Modifier `image.digest` pour changer la version de Laravel sans toucher à MySQL. Le schéma impose une empreinte SHA-256. La ConfigMap fournit les paramètres non sensibles. Son empreinte déclenche un remplacement progressif des pods lorsqu’elle change. Après rotation d’un Secret injecté par variable, prévoir un renouvellement des pods.
- **Répartition.** Deux workers Linux ARM64 distincts sont nécessaires. Le control plane est exclu. L’anti-affinité par nom d’hôte s’applique aux pods de même révision grâce à `matchLabelKeys: [pod-template-hash]` (Kubernetes 1.31 avec `MatchLabelKeysInPodAffinity`). Chaque révision exige au moins autant de workers que de réplicas. Le déploiement autorise un pod supplémentaire et conserve les pods disponibles tant que leurs remplaçants ne sont pas prêts. Prévoir la capacité pour ce pod supplémentaire.
- **Sondes.** Le démarrage et la vie vérifient le fichier statique `/robots.txt` servi par Apache. La disponibilité vérifie `/`, qui lit la table `counters` sans l’incrémenter. Une panne MySQL après le démarrage doit couper le trafic vers les pods sans déclencher de redémarrages en boucle. Si MySQL est inaccessible dès le lancement, le script de l’image quitte avant Apache.
- **Données.** Le compteur est stocké dans MySQL sur le volume EFS existant. Aucun fichier applicatif persistant n’est nécessaire. Les cookies de session sont chiffrés par Laravel avec la clé commune et réservés à HTTPS. Le cache fichier est local et jetable, y compris les compteurs de limitation des requêtes API. Les quotas de requêtes ne sont donc pas globaux. Les logs Laravel sont envoyés sur stderr.
- **Admission.** Les labels et les demandes et limites CPU et mémoire sont présents. Au commit `33c06c5` de `p4-admission-argocd`, le préfixe autorisé est `ghcr.io/epitechmscpropromo2027/`. Il ne couvre ni l’image APP de `ghcr.io/manuleitao/` ni les images Oracle de MySQL. Le namespace `projet-kube` est prévu en mode `deny`. Faire valider les registres nécessaires avant activation de ces règles. Le chart ne contourne pas cette politique.
