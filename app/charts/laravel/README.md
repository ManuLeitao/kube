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

Le rendu doit contenir un Deployment, un Service ClusterIP, une ConfigMap et un Ingress. Le chart ne crée ni base de données ni Secret en clair. Cette étape ne lance aucune migration et ne crée aucune Application Argo CD.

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

Avant toute livraison, vérifier la disponibilité de MySQL et la synchronisation des trois Secrets. Le Job existant `mysql-init-laravel` crée le compte et la base. Il faut encore exécuter les migrations Laravel dans un Job dédié, avant les réplicas. Le Job devra reprendre la même image par digest, la ConfigMap et les références aux clés du Deployment. La future Application Argo CD devra inclure les manifests chiffrés et le chart.

## Exploitation

- **Image.** Modifier `image.digest` pour changer la version de Laravel sans toucher à MySQL. Le schéma impose une empreinte SHA-256. La ConfigMap fournit les paramètres non sensibles. Son empreinte déclenche un remplacement progressif des pods lorsqu’elle change. Après rotation d’un Secret injecté par variable, prévoir un renouvellement des pods.
- **Répartition.** Deux workers Linux ARM64 distincts sont nécessaires. Le control plane est exclu. L’anti-affinité par nom d’hôte s’applique aux pods de même révision grâce à `matchLabelKeys: [pod-template-hash]` (Kubernetes 1.31 avec `MatchLabelKeysInPodAffinity`). Chaque révision exige au moins autant de workers que de réplicas. Le déploiement autorise un pod supplémentaire et conserve les pods disponibles tant que leurs remplaçants ne sont pas prêts. Prévoir la capacité pour ce pod supplémentaire.
- **Sondes.** Le démarrage et la vie vérifient le fichier statique `/robots.txt` servi par Apache. La disponibilité vérifie `/`, qui lit la table `counters` sans l’incrémenter. Une panne MySQL après le démarrage doit couper le trafic vers les pods sans déclencher de redémarrages en boucle. Si MySQL est inaccessible dès le lancement, le script de l’image quitte avant Apache.
- **Données.** Le compteur est stocké dans MySQL sur le volume EFS existant. Aucun fichier applicatif persistant n’est nécessaire. Les cookies de session sont chiffrés par Laravel avec la clé commune et réservés à HTTPS. Le cache fichier est local et jetable, y compris les compteurs de limitation des requêtes API. Les quotas de requêtes ne sont donc pas globaux. Les logs Laravel sont envoyés sur stderr.
- **Admission.** Les labels et les demandes et limites CPU et mémoire sont présents. Au commit `33c06c5` de `p4-admission-argocd`, le préfixe autorisé est `ghcr.io/epitechmscpropromo2027/`. Il ne couvre ni l’image APP de `ghcr.io/manuleitao/` ni les images Oracle de MySQL. Le namespace `projet-kube` est prévu en mode `deny`. Faire valider les registres nécessaires avant activation de ces règles. Le chart ne contourne pas cette politique.
