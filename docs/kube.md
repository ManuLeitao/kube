# KUBE - Sailing Through the Clouds

## Introduction

Bienvenue dans un projet d'exploration du cloud computing et de la conteneurisation.

Vous integrez une equipe chargee d'exploiter les capacites de Kubernetes. Votre mission est de faire evoluer l'infrastructure de conteneurisation de l'entreprise, en mettant en pratique vos competences en developpement logiciel et en administration systeme.

Certains outils sont imposes par le sujet :

- le provisionnement du cluster avec Ansible ;
- une policy d'admission native ;
- l'authentification OIDC ;
- HTTPS ;
- un registre prive authentifie.

Pour le reste, les outils proposes sont des suggestions. Vous devez choisir votre stack et etre capable de justifier vos choix.

## Objectifs

La mission principale consiste a concevoir et deployer un cluster Kubernetes complet. Le cluster ne doit pas uniquement heberger et exposer une application : il doit egalement integrer ses outils de gestion et ses composants d'administration.

L'infrastructure doit inclure :

- l'exposition des applications et des services avec Ingress ou Gateway API ;
- un dashboard convivial pour acceder aux conteneurs et les administrer ;
- une stack de monitoring pour collecter, visualiser et exploiter les metriques systeme et applicatives ;
- une stack de logs pour collecter et visualiser les journaux ;
- un depot GitOps contenant les manifests reutilisables des composants, synchronise par un operateur GitOps.

Les choix possibles sont notamment :

- Nginx ou Traefik pour Ingress ;
- Traefik ou Envoy Gateway pour Gateway API ;
- Kubernetes Dashboard ou Headlamp pour le dashboard ;
- kube-prometheus ou VictoriaMetrics pour le monitoring ;
- Loki pour les logs ;
- ArgoCD ou FluxCD pour le GitOps.

Les outils choisis doivent etre justifies.

L'application fournie, initialement deployee avec Docker Compose, doit ensuite etre convertie et deployee :

- creer un chart Helm pour l'application ;
- utiliser le chart Helm officiel pour la base de donnees ;
- creer un depot GitOps pour deployer l'application avec Kustomize ;
- automatiser le deploiement avec l'operateur GitOps ;
- verifier la synchronisation et l'etat de sante de l'application.

L'application fournie est disponible dans le module du projet.

## Bonnes pratiques

L'environnement Kubernetes doit respecter les pratiques suivantes :

- definir des demandes et des limites de ressources CPU et memoire ;
- utiliser des Secrets pour les donnees sensibles, sans commiter de secret en clair dans Git ;
- utiliser Sealed Secrets ou External Secrets et justifier ce choix ;
- stocker les autres configurations dans des ConfigMaps ;
- ajouter des labels a toutes les ressources, conformement aux recommandations Kubernetes ;
- ajouter de la redondance avec plusieurs replicas et des regles d'affinite ;
- executer les replicas d'une application sur des nodes differents ;
- ajouter un stockage persistant pour la base de donnees ;
- utiliser un PersistentVolume adosse au systeme de fichiers EFS partage fourni au groupe ;
- planifier un CronJob repondant a un besoin operationnel reel, comme une sauvegarde, une tache de maintenance ou un rapport planifie ;
- exposer tous les endpoints publics en HTTPS avec TLS, cert-manager et Let's Encrypt ;
- publier l'image de l'application dans un registre prive authentifie ;
- recuperer les images de l'application depuis ce registre prive.

Les donnees de la base doivent rester disponibles apres le redemarrage du pod de base de donnees. La conservation des donnees apres la suppression complete du cluster n'est pas demandee.

## Securite et controle

Le projet doit egalement integrer les mecanismes de securite suivants :

- une policy d'admission native utilisant `ValidatingAdmissionPolicy` et CEL ;
- la validation et le controle des requetes, par exemple avec des limites de ressources obligatoires, des labels obligatoires ou un registre d'images autorise ;
- une authentification OIDC avec Dex ;
- une authentification couvrant tous les outils deployes, notamment Grafana, le dashboard ou Headlamp, ArgoCD, `kubectl` et l'API Kubernetes ;
- un fournisseur d'identite deploye par l'equipe dans le cluster, comme Keycloak, avec un choix justifie.

Le laboratoire ne fournit pas d'annuaire d'entreprise. Le fournisseur d'identite doit etre deploye par l'equipe comme les autres composants. Les instances disposent d'un acces Internet, aucune infrastructure externe n'est donc necessaire.

La federation OIDC avec Dex et la couverture de tous les outils ainsi que de l'API Kubernetes doivent etre planifiees suffisamment tot, car elles seront evaluees.

## Infrastructure

Chaque equipe dispose de ressources de calcul dediees hebergees sur Amazon Web Services :

- `kube-1` : node Kubernetes executant le control plane et un worker ;
- `kube-2` : node worker Kubernetes ;
- `kube-3` : node worker Kubernetes.

`kube-1` joue le role de control plane et les workers fournissent la capacite de calcul. La presence d'au moins deux workers permet de demontrer la haute disponibilite et les regles d'affinite.

### Exposition reseau

L'exposition externe repose sur un Ingress Controller accessible avec un NodePort. Les noms de domaine utilisent `sslip.io` ou `nip.io`, sans load balancer dedie ni enregistrement DNS wildcard.

L'instance `kube-1` possede une adresse IP publique stable qui reste valable apres les arrets nocturnes. Elle constitue le point d'entree utilise pour les noms de domaine et les certificats TLS.

Les workers ne possedent pas d'adresse IP publique fixe. Les services externes ne doivent donc pas pointer vers eux. Leurs adresses privees dans le VPC restent stables et permettent aux nodes de continuer a communiquer.

### Acces et stockage

Un systeme de fichiers Amazon EFS partage est fourni au groupe et peut etre monte sur les instances. Il doit servir de support au stockage persistant.

L'acces aux machines virtuelles se fait avec AWS Systems Manager Session Manager, depuis la console AWS ou l'AWS CLI, et non avec un VPN ou un SSH public. L'authentification passe par le portail IAM Identity Center avec l'adresse e-mail de l'ecole.

Aucune cle SSH n'est necessaire par defaut. L'equipe peut toutefois deployer ses propres cles apres la connexion si cela facilite le provisionnement.

### Provisionnement et organisation des depots

Le cluster doit etre provisionne et deploye avec Ansible afin de pouvoir etre detruit et reconstruit de maniere reproductible.

Les deux perimetres suivants doivent rester clairement separes :

- **infrastructure** : cluster, composants, observabilite et securite ;
- **application** : application convertie depuis Docker Compose.

Chaque perimetre doit disposer de son propre depot GitOps. Deux repertoires distincts dans un meme depot peuvent remplacer deux depots separes.

Les machines virtuelles sont arretees automatiquement chaque soir pour limiter les couts. Elles peuvent etre redemarrees lorsque cela est necessaire.

## Livraison

Les configurations doivent etre poussees dans deux depots, ou dans deux repertoires distincts :

- un depot pour les composants d'infrastructure ;
- un depot pour l'application.

Les playbooks Ansible doivent etre inclus. La documentation est obligatoire, notamment pour :

- le provisionnement du cluster ;
- l'installation et la configuration des conteneurs ;
- les commandes de deploiement ;
- l'architecture et le role des composants ;
- la synchronisation GitOps et les controles de sante.

## Soutenance

La presentation doit expliquer :

1. la creation et la configuration du cluster ;
2. le role de chaque composant et le deploiement de chaque bloc ;
3. l'architecture de l'infrastructure ;
4. le processus de deploiement de l'application avec GitOps.

La demonstration en direct doit inclure :

- le provisionnement d'un cluster vierge avec Ansible ;
- le deploiement d'une nouvelle version de l'application avec l'operateur GitOps ;
- la reconciliation d'un commit Git ou l'utilisation de commandes de deploiement ;
- la preuve qu'il ne s'agit pas uniquement d'une installation manuelle initiale ;
- un deploiement progressif pendant lequel l'application reste disponible ;
- la preuve qu'une version defectueuse ne remplace pas la version precedente ;
- des readiness probes et une strategie de rollout conservant l'ancienne version ;
- eventuellement, un outil de canary deployment ou de rollback ;
- des preuves que l'authentification OIDC, HTTPS et la policy d'admission sont effectivement appliquees.

La nouvelle version doit contenir un defaut volontaire, par exemple une readiness probe qui echoue, afin de demontrer que le trafic n'est pas dirige vers une version non fonctionnelle.

## Bonus

Des fonctionnalites supplementaires peuvent etre ajoutees :

- multi-tenancy et authentification de Prometheus et Loki avec `kube-rbac-proxy` ;
- evaluation de la securite des artefacts Helm ;
- permissions fines sur l'orchestrateur avec RBAC ;
- renforcement des acces reseau, dans les limites de l'infrastructure existante ;
- images Docker legeres ;
- deploiement sans interruption avec des requetes HTTP reussies pendant le deploiement ;
- documentation de la mise a jour du cluster, du drain des nodes et de la mise a jour des composants.
