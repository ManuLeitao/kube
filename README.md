# T-CLO-901 Kube

## Presentation

Ce projet a pour objectif de conteneuriser puis de deployer une application web sur Kubernetes.

L'application utilisee est une application exemple developpee avec Laravel, un framework PHP. Le projet sert de support pour decouvrir les differentes etapes necessaires au deploiement d'une application dans un cluster Kubernetes, depuis la creation de l'image jusqu'a l'execution de l'application dans le cluster.

## Contexte

Une application fonctionne generalement avec plusieurs elements : le code source, ses dependances, sa configuration et les services dont elle a besoin. L'objectif de ce projet est de regrouper l'application dans une image Docker, puis de decrire son execution avec les ressources Kubernetes adaptees.

Cette approche permet d'obtenir un environnement reproductible et de mieux comprendre comment Kubernetes planifie, expose et supervise des conteneurs.

## Contenu du projet

- une application web Laravel ;
- un `Dockerfile` pour construire l'image de l'application ;
- un fichier `docker-compose.yaml` fourni avec l'application exemple ;
- les fichiers et ressources necessaires pour preparer le deploiement Kubernetes ;
- le sujet du projet dans le fichier `kube-project.pdf`.

Les fichiers Kubernetes peuvent notamment decrire le deploiement des pods, l'exposition de l'application avec un service, la configuration de l'environnement et les besoins en stockage ou en ressources.

## Fonctionnement general

Le fonctionnement attendu du projet peut etre resume comme suit :

1. preparer l'application Laravel et identifier ses dependances ;
2. construire une image Docker contenant l'application et son environnement d'execution ;
3. verifier localement que le conteneur demarre correctement ;
4. publier ou rendre disponible l'image pour le cluster Kubernetes ;
5. definir les ressources Kubernetes necessaires a l'execution de l'application ;
6. deployer l'application dans le cluster ;
7. verifier son etat, son accessibilite et ses journaux ;
8. mettre a jour ou supprimer le deploiement lorsque cela est necessaire.

## Architecture generale

L'architecture repose sur plusieurs niveaux :

- **Application** : le code Laravel et ses dependances PHP ;
- **Image Docker** : un environnement portable contenant l'application ;
- **Conteneur** : une instance en execution de l'image ;
- **Pod Kubernetes** : l'unite d'execution qui heberge le conteneur ;
- **Deployment** : la ressource qui gere le nombre de pods et leur remplacement ;
- **Service** : le point d'acces permettant de joindre l'application dans le cluster ;
- **Configuration** : les variables et parametres necessaires a l'execution.

Cette separation permet de remplacer un conteneur, d'augmenter le nombre d'instances ou de modifier la configuration sans reconstruire toute l'application.

## Environnement de travail

Les premiers essais peuvent etre realises localement avec Minikube. Cette sandbox Kubernetes permet de tester les manifests, les Deployments, les Services, Helm, Kustomize et les policies d'admission sans modifier le laboratoire AWS.

La validation finale s'effectue sur le laboratoire AWS fourni pour le projet. Il comprend trois machines Linux :

- `kube-1` : control plane et worker ;
- `kube-2` : worker ;
- `kube-3` : worker.

Le passage du local vers AWS permet de verifier le fonctionnement sur plusieurs noeuds, avec les contraintes de ressources et de stockage du laboratoire.

## Fonctionnement avec AWS

L'acces aux machines se fait avec AWS IAM Identity Center et AWS Systems Manager Session Manager. Il ne faut pas supposer qu'un acces SSH public ou une cle SSH sont disponibles.

Depuis la console AWS, l'acces se fait avec `EC2 > instance > Connect > Session Manager`. Depuis l'AWS CLI, un profil Identity Center configure permet notamment d'utiliser :

```bash
aws sso login --profile <profil>
aws ec2 describe-instances --profile <profil> --output table
aws ssm start-session --profile <profil> --target <instance_id>
```

`kube-1` est le point d'entree externe stable du laboratoire. Les workers peuvent changer d'adresse IP publique apres un redemarrage ; les services externes, noms de domaine et certificats ne doivent donc pas pointer vers `kube-2` ou `kube-3`.

Les machines sont arretees automatiquement chaque soir. Il faut simplement les redemarrer depuis la console EC2 lorsque cela est necessaire, sans recreer l'infrastructure fournie.

Le stockage partage Amazon EFS est utilise pour les donnees qui doivent rester disponibles lorsqu'un pod est deplace d'un noeud a un autre. Il doit etre expose au cluster avec un PersistentVolume adapte ou avec le driver EFS CSI.

## Objectifs

Le projet permet notamment de travailler sur :

- la creation d'une image Docker ;
- la gestion des dependances et de la configuration d'une application ;
- le fonctionnement des conteneurs ;
- le deploiement d'une application sur Kubernetes ;
- la gestion des differents composants d'une application dans un cluster ;
- l'observation d'une application avec ses logs et son etat ;
- la reproductibilite et la mise a jour d'un deploiement.

Le tutoriel associe a ce projet est disponible dans [BOOTSTRAP.md](BOOTSTRAP.md). Il explique les notions Kubernetes et propose un parcours progressif avant la validation AWS.

Les choix de technologies et les regles de l'equipe sont a renseigner dans le [referentiel technique du projet](docs/REFERENTIEL_TECHNIQUE.md).

## Prerequis

Pour travailler sur le projet, il est recommande de disposer de :

- Docker et Docker Compose ;
- un cluster Kubernetes local ou distant ;
- `kubectl` configure pour acceder au cluster ;
- PHP et Composer si l'application doit etre executee directement en local ;
- Node.js et npm si la construction des ressources frontend Laravel est necessaire.

Les versions exactes doivent etre adaptees aux contraintes du sujet et indiquees dans la documentation finale du projet.

## Verification du deploiement

Une fois l'application deployee, il faut notamment verifier :

- que les pods sont demarres et restent disponibles ;
- que le service expose correctement l'application ;
- que l'application repond aux requetes ;
- que les logs ne contiennent pas d'erreur bloquante ;
- que les ressources peuvent etre redemarrees ou mises a jour proprement.

Les commandes et la procedure de verification seront documentees en fonction du cluster utilise.

## Contraintes importantes

- utiliser Minikube pour les premiers tests et AWS pour la validation finale ;
- ne pas recreer l'infrastructure AWS fournie ;
- utiliser Session Manager plutot que de compter sur un SSH public ;
- utiliser `kube-1` comme point d'entree externe stable ;
- declarer des `requests` et `limits` CPU/memoire pour les workloads ;
- ajouter des probes de readiness et de liveness ;
- proteger les secrets et ne jamais commiter de mot de passe en clair ;
- utiliser un stockage persistant pour les donnees importantes ;
- ajouter un CronJob repondant a un besoin operationnel ;
- fournir un chart Helm configurable ;
- prevoir des configurations Kustomize pour les environnements si necessaire ;
- tester une policy d'admission sans bloquer les composants systeme ;
- documenter les choix techniques, les limites et les resultats observes.

## Auto-evaluation

Une checklist ou un script doit etre execute regulierement pendant le projet. Il doit verifier au minimum :

- que les pods sont disponibles et que les replicas attendus sont presents ;
- que chaque workload definit ses ressources CPU et memoire ;
- que les labels et les probes sont presents ;
- que l'Ingress est accessible depuis le point d'entree prevu ;
- que les volumes et les PersistentVolumeClaims sont correctement montes ;
- que les donnees persistent apres la suppression d'un pod ;
- qu'aucun secret n'est present en clair dans Git ;
- que les regles d'affinite ou d'anti-affinite sont appliquees ;
- que la policy d'admission est active et testee ;
- que les logs et les evenements ne contiennent pas d'erreur bloquante.

Commandes utiles pour cette verification :

```bash
kubectl get all -A
kubectl get ingress -A
kubectl get pvc,pv -A
kubectl get events --sort-by=.lastTimestamp
kubectl get validatingadmissionpolicy,validatingadmissionpolicybinding
```

La commande `kubectl get all -A` donne une vue generale des ressources applicatives. Les autres commandes permettent de controler l'acces externe, le stockage, les erreurs recentes et le controle d'admission.

## Livrables attendus

Le projet doit aboutir a une application conteneurisee et deployable sur Kubernetes, accompagnee d'une documentation claire. Celle-ci doit permettre de comprendre l'architecture choisie, de reproduire le deploiement et de verifier que l'application fonctionne correctement.

## Technologies

- PHP / Laravel ;
- Composer ;
- Docker ;
- Docker Compose ;
- Kubernetes ;
- `kubectl`.

## Sujet

Le sujet et les consignes completes du projet sont disponibles dans le fichier `kube-project.pdf`.
