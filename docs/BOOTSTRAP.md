# Kube Bootstrap

Ce document accompagne le fichier `kube-bootstrap.pdf`. Il sert de guide de travail pour decouvrir l'environnement Kubernetes, preparer le laboratoire et avancer vers les contraintes du projet principal.

L'objectif n'est pas seulement d'executer des commandes, mais de comprendre ce que Kubernetes cree, planifie, expose et surveille.

## Vocabulaire Kubernetes essentiel

Kubernetes, souvent abrege en **K8s**, est un orchestrateur de conteneurs : il lance les conteneurs, les repartit sur les machines disponibles, les redemarre en cas de probleme et leur permet de communiquer.

- **Cluster** : ensemble de machines gerees par Kubernetes.
- **Node** : machine du cluster. Un node peut executer des applications.
- **Control plane** : partie qui prend les decisions du cluster, par exemple la planification des pods.
- **Worker** : node qui execute effectivement les pods.
- **Pod** : plus petite unite executee par Kubernetes. Il contient un ou plusieurs conteneurs qui partagent le meme reseau et certains volumes. Dans la plupart des cas, un pod contient un seul conteneur applicatif. Un pod peut etre supprime et recree ; il ne faut donc pas y stocker directement des donnees importantes.
- **Manifest** : fichier YAML qui decrit l'etat souhaite, par exemple une image, un port ou un nombre de replicas.
- **Namespace** : espace logique qui permet de separer des ressources dans un meme cluster.
- **Label** : etiquette cle-valeur ajoutee a une ressource. Les Services et d'autres objets s'en servent pour retrouver les bons pods.
- **Workload** : ressource qui gere une application, comme un Deployment, un StatefulSet ou un CronJob.

Le principe central est declaratif : on ecrit l'etat souhaite dans un manifest, puis Kubernetes essaie de maintenir le cluster dans cet etat.

## Environnement de test : local puis AWS

Les etapes 4 a 11 de ce guide sont d'abord des exercices de decouverte et peuvent etre realisees localement avec Minikube. Cela permet de tester rapidement les manifests, les commandes Kubernetes, Helm, Kustomize, les Secrets et les policies d'admission sans modifier le laboratoire AWS.

Une fois les exercices compris et fonctionnels en local, les elements utiles au projet doivent etre reproduits et valides sur le laboratoire AWS. La validation AWS est importante pour prendre en compte l'architecture multi-noeuds, les ressources limitees, l'Ingress et le stockage partage Amazon EFS.

En pratique :

- **Minikube** : developpement, premiers tests et experiments jetables ;
- **Laboratoire AWS** : validation finale, tests multi-noeuds, acces externe, EFS et demonstration du projet.

Certaines fonctions peuvent dependre de l'environnement. Par exemple, EFS concerne le laboratoire AWS et ne sera pas reproduit a l'identique dans Minikube. De meme, un Ingress ou une policy d'admission doit etre verifie avec les composants disponibles dans le cluster cible.

## 1. Outils necessaires

Installez et verifiez les outils suivants selon votre environnement :

- Docker ;
- Kubernetes et `kubectl` ;
- Minikube pour les tests locaux ;
- Helm ;
- Kustomize, inclus dans les versions recentes de `kubectl` ;
- AWS CLI ;
- AWS Systems Manager Session Manager Plugin ;
- Ansible si le provisionnement des machines est utilise.

Commandes de verification :

```bash
docker --version
kubectl version --client
minikube version
helm version
aws --version
ansible --version
```

Les versions utilisees doivent etre notees dans la documentation du projet afin de rendre l'environnement reproductible.

## 2. Sandbox Kubernetes locale avec Minikube

Minikube fournit un cluster Kubernetes local a un seul noeud. Il sert de sandbox pour tester les manifests et les commandes avant de travailler sur le laboratoire AWS.

Demarrage et verification :

```bash
minikube start --vm-driver=virtualbox
minikube status
kubectl config current-context
kubectl config use-context minikube
```

Lorsque le contexte `minikube` est actif, les commandes `kubectl` ciblent le cluster local. Pour supprimer le cluster de test :

```bash
minikube delete
```

Signification des commandes :

- `minikube start` cree et demarre le cluster local ;
- `minikube status` affiche l'etat de Minikube ;
- `kubectl config current-context` indique le cluster actuellement cible ;
- `kubectl config use-context minikube` selectionne le cluster Minikube ;
- `minikube delete` supprime le cluster local et ses ressources.

Utilisez Minikube pour les ressources jetables et les premiers essais. Les manipulations sur le laboratoire AWS doivent rester reservees au travail necessaire au projet.

## 3. Acces au laboratoire AWS

Le laboratoire fourni par l'ecole comprend trois machines Linux :

- `kube-1` : control plane et worker ;
- `kube-2` : worker ;
- `kube-3` : worker.

L'acces se fait avec le portail AWS IAM Identity Center et l'adresse e-mail de l'ecole. Il ne faut pas creer ou utiliser une cle d'acces permanente personnelle.

### Connexion aux machines

L'acces shell passe par AWS Systems Manager Session Manager et non par un endpoint SSH public.

Depuis la console AWS :

1. ouvrir EC2 ;
2. selectionner l'instance ;
3. choisir `Connect` ;
4. ouvrir `Session Manager`.

Depuis l'AWS CLI, apres avoir configure le profil Identity Center :

```bash
aws sso login --profile <profil>
aws ec2 describe-instances --profile <profil> --query "Reservations[].Instances[].[InstanceId,Tags[?Key=='Name'].Value|[0],State.Name]" --output table
aws ssm start-session --profile <profil> --target <instance_id>
```

Le plugin Session Manager doit etre installe localement pour utiliser `aws ssm start-session`.

### Contraintes du laboratoire AWS

- les machines sont arretees automatiquement chaque soir ;
- il suffit de redemarrer les instances depuis EC2, sans recreer l'infrastructure ;
- seul `kube-1` conserve une adresse IP publique stable ;
- les workers peuvent recevoir une nouvelle IP publique apres redemarrage ;
- les adresses privees du VPC restent utilisees pour les communications internes ;
- les noms de domaine et certificats externes doivent pointer vers `kube-1` ;
- il ne faut pas supposer qu'un acces SSH public est disponible.

Pour Ansible, documentez la methode choisie : plugin de connexion `aws_ssm`, tunnel SSM vers SSH ou cles deployees apres connexion. Le choix doit etre justifie et ne doit pas dependre d'un port SSH public non garanti.

## 4. Premiers objets Kubernetes

Cette etape peut etre realisee localement avec Minikube. Elle sert a prendre en main les pods et les commandes `kubectl` avant de deployer sur AWS.

Commencez par creer un pod simple a partir d'un manifest YAML :

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hello-world
spec:
  containers:
    - name: hello-world
      image: k8s.gcr.io/echoserver:1.4
      ports:
        - containerPort: 8080
```

Dans cet exemple, `kind: Pod` indique le type de ressource, `metadata.name` donne son nom, et `spec.containers` decrit le conteneur a lancer. `containerPort` documente le port utilise par le conteneur ; il ne rend pas encore l'application accessible depuis l'exterieur.

Enregistrez ce contenu dans un fichier comme `hello-world-pod.yaml`, puis appliquez-le :

```bash
kubectl apply -f hello-world-pod.yaml
kubectl get pods
kubectl get pod hello-world -o yaml
kubectl logs --tail=50 hello-world
kubectl exec -it hello-world -- /bin/sh
```

Un pod seul est ephemere. Supprimez-le apres l'exercice :

```bash
kubectl delete pod hello-world
```

Explication des commandes :

- `kubectl apply -f fichier.yaml` lit le YAML et cree ou met a jour la ressource ;
- `kubectl get pods` liste les pods et leur etat (`Running`, `Pending`, etc.) ;
- `kubectl get pod ... -o yaml` affiche la description complete de la ressource ;
- `kubectl logs` affiche les sorties produites par le conteneur ;
- `kubectl exec -it ... -- /bin/sh` ouvre un shell dans le conteneur ;
- `kubectl delete pod ...` demande la suppression du pod.

`-f` signifie que la commande utilise un fichier, `-o yaml` choisit le format YAML, et `-it` permet une session interactive dans le terminal.

## 5. Deployment, replicas et Service

Commencez par tester le Deployment et le Service en local. Reproduisez ensuite le deploiement sur AWS pour verifier le comportement avec plusieurs noeuds et l'exposition prevue par le projet.

Pour une application durable, utilisez un `Deployment` plutot qu'un pod seul. Un **Deployment** est une ressource qui decrit comment maintenir une application en fonctionnement. Il cree et surveille des pods, remplace ceux qui disparaissent et permet de changer progressivement leur image.

Une **replica** est une copie identique d'un pod. Avec trois replicas, Kubernetes essaie de maintenir trois pods disponibles. Cela ameliore la disponibilite et permet de repartir les requetes, mais consomme davantage de ressources.

Un **Service** fournit une adresse stable a un groupe de pods. Les pods peuvent changer d'adresse IP lorsqu'ils sont recrees ; le Service les retrouve grace aux labels et offre un point d'acces constant. Un Service peut etre interne au cluster ou expose vers l'exterieur selon son type.

Commandes utiles :

```bash
kubectl get deployments
kubectl get pods --show-labels
kubectl scale deployment/<deployment_name> --replicas=3
kubectl rollout status deployment/<deployment_name>
kubectl rollout restart deployment/<deployment_name>
kubectl rollout history deployment/<deployment_name>
kubectl edit deployment <deployment_name>
```

Explication des commandes :

- `kubectl get deployments` liste les Deployments et leur nombre de replicas disponibles ;
- `kubectl get pods --show-labels` liste les pods et affiche leurs labels ;
- `kubectl scale ... --replicas=3` demande trois copies du pod ;
- `kubectl rollout status` attend et affiche la progression d'une mise a jour ;
- `kubectl rollout restart` redemarre progressivement les pods ;
- `kubectl rollout history` affiche l'historique des versions deployees ;
- `kubectl edit` ouvre la ressource pour la modifier directement.

Pour un acces externe en environnement de production, le sujet demande d'etudier un **Ingress** associe a un **Ingress Controller**. L'Ingress est une regle qui indique quel nom de domaine et quel chemin doivent etre envoyes vers quel Service. L'Ingress Controller est le composant qui lit ces regles et recoit reellement les requetes HTTP/HTTPS. Sans controller installe, un objet Ingress ne suffit pas a exposer une application.

A chaque test, verifiez :

- les labels du Service et ceux des pods ;
- le nombre de replicas disponibles ;
- l'adresse et le port exposes ;
- les logs et les evenements Kubernetes.

## 6. Ressources et etat de sante

Les premiers essais de `Pending`, `OOMKilled` et des probes peuvent etre faits sur Minikube. Les valeurs finales doivent toutefois etre adaptees aux petites machines du laboratoire AWS et validees sur celui-ci.

Chaque workload doit declarer des ressources raisonnables :

- `requests` : ressources reservees pour la planification ;
- `limits` : ressources maximales autorisees ;
- `readinessProbe` : indique si le pod peut recevoir du trafic ;
- `livenessProbe` : indique si le conteneur doit etre redemarre.

Les `requests` servent au planificateur pour choisir un node qui a assez de CPU et de memoire. Les `limits` empechent un conteneur de depasser une certaine consommation. Une **readiness probe** repond a la question « le pod peut-il recevoir du trafic ? ». Une **liveness probe** repond a la question « le processus est-il encore sain, faut-il le redemarrer ? ».

Commandes d'observation :

```bash
kubectl describe pod <pod_name>
kubectl get events --sort-by=.lastTimestamp
kubectl top pods
kubectl top nodes
```

Explication des commandes :

- `kubectl describe pod` affiche les details du pod, ses evenements et les erreurs de planification ;
- `kubectl get events` affiche les evenements recents du cluster ;
- `kubectl top pods` montre la consommation CPU et memoire des pods ;
- `kubectl top nodes` montre la consommation des nodes. Les commandes `top` necessitent generalement Metrics Server.

Le tutoriel demande d'observer deux erreurs differentes :

- `Pending` : le pod ne peut pas etre planifie, souvent par manque de ressources disponibles ;
- `OOMKilled` : le conteneur a depasse sa limite memoire.

Ces erreurs ne doivent pas etre confondues. Notez pour chacune la cause, les evenements visibles et la correction appliquee.

### Affinite et anti-affinite

Les regles d'**affinite** donnent une preference ou une contrainte pour placer un pod sur certains nodes. Par exemple, une application peut demander a etre placee sur un node possedant le label `disktype: ssd`.

Les regles d'**anti-affinite** demandent au contraire d'eviter un emplacement. Par exemple, on peut eviter de placer deux replicas identiques sur le meme node. Si un node tombe en panne, les autres replicas ont alors davantage de chances de rester disponibles.

Ces regles s'appuient sur les labels des nodes et des pods. Elles ne creent pas de nouvelles machines et ne garantissent pas toujours un placement si les ressources disponibles ne permettent pas de respecter la contrainte. Sur un petit cluster, une regle trop stricte peut laisser un pod en `Pending`.

Pour les observer, utilisez notamment :

```bash
kubectl get nodes --show-labels
kubectl describe node <node_name>
kubectl describe pod <pod_name>
```

La premiere commande affiche les labels des nodes. La deuxieme affiche les capacites et les pods places sur un node. La troisieme permet de consulter les evenements et les raisons d'un placement ou d'un refus.

## 7. Helm et PostgreSQL

Testez d'abord le chart PostgreSQL en local. La validation AWS devra tenir compte des ressources disponibles et du stockage utilise par le laboratoire.

**Helm** est un gestionnaire de paquets pour Kubernetes. Au lieu d'ecrire et de maintenir de nombreux manifests YAML a la main, on installe un ensemble de templates prets a etre configures.

Un **chart Helm** est un paquet de templates Kubernetes, accompagne d'un fichier `values.yaml` contenant les valeurs configurables. Un chart PostgreSQL est donc un paquet qui decrit les ressources necessaires pour executer PostgreSQL, par exemple un StatefulSet, un Service, un stockage et des Secrets. Le chart ne remplace pas la comprehension de Kubernetes : il automatise la generation et l'installation de ces ressources.

Le parcours demande notamment de :

1. installer Helm et son autocompletion ;
2. choisir un chart PostgreSQL ;
3. deployer PostgreSQL dans un namespace de test ;
4. lister les pods et les releases ;
5. executer une requete SQL ;
6. tester `upgrade`, `rollback`, l'historique et la desinstallation ;
7. surcharger la configuration du chart ;
8. configurer les identifiants, les replicas, le nombre maximal de connexions et le timeout SQL.

Commandes generales :

```bash
helm repo add <nom> <url>
helm repo update
helm search repo postgres
helm install <release> <chart> --namespace <namespace> --create-namespace -f values.yaml
helm list --all-namespaces
helm upgrade <release> <chart> -f values.yaml
helm history <release>
helm rollback <release> <revision>
helm uninstall <release> --namespace <namespace>
```

Explication des commandes Helm :

- `helm repo add` ajoute un depot qui contient des charts ;
- `helm repo update` actualise la liste des charts disponibles ;
- `helm search repo` recherche un chart dans les depots connus ;
- `helm install` installe un chart et lui donne un nom de release ;
- `helm list` liste les releases installees ;
- `helm upgrade` applique une nouvelle configuration a une release ;
- `helm history` affiche les revisions d'une release ;
- `helm rollback` revient a une revision precedente ;
- `helm uninstall` supprime les ressources gerees par la release.

Ne placez jamais un mot de passe reel dans le depot Git ou dans une commande conservee dans un historique public.

## 8. Premier chart Helm

Le chart peut etre developpe et rendu localement avec `helm template`, puis teste sur Minikube. Il devra ensuite etre utilise dans le cluster AWS pour la validation du projet.

`helm template` est une commande de simulation : elle remplit les templates avec les valeurs fournies et affiche les manifests YAML generes, sans les envoyer au cluster. Elle permet donc de verifier le resultat avant une installation.

Creez ensuite un chart pour l'application hello-world. Il doit au minimum prendre en charge :

- un Deployment ;
- un Service ;
- la configuration du port expose ;
- le nombre de replicas ;
- l'image Docker et son tag ;
- les ressources CPU et memoire ;
- les probes de sante ;
- le stockage persistant si l'application en a besoin.

Le chart doit etre generique. Les valeurs modifiables doivent etre placees dans `values.yaml` ou dans des fichiers de valeurs dedies, plutot que d'etre dupliquees dans les templates.

Exemple de parametres a rendre configurables :

```yaml
replicaCount: 2

image:
  repository: example/hello-world
  tag: "latest"

service:
  port: 8080
```

`values.yaml` est un fichier YAML de configuration. Il n'a pas une structure universelle imposee : la structure depend du chart. Les templates doivent definir les cles attendues. Une organisation courante est la suivante :

```yaml
replicaCount: 2

image:
  repository: mon-registre/mon-application
  tag: "1.0.0"
  pullPolicy: IfNotPresent

service:
  type: ClusterIP
  port: 8080

resources:
  requests:
    cpu: "100m"
    memory: "128Mi"
  limits:
    cpu: "500m"
    memory: "512Mi"

ingress:
  enabled: false
  host: example.local
```

Les noms comme `replicaCount`, `image` ou `service` sont des choix du chart. Ils doivent correspondre aux expressions utilisees dans les fichiers du dossier `templates/`.

Avant d'installer un chart, rendez son contenu lisible et verifiez le rendu :

```bash
helm lint ./chart
helm template <release> ./chart -f values.yaml
```

## 9. Kustomize et environnements

Les bases et overlays peuvent etre construits localement. Testez chaque rendu avant de l'appliquer sur AWS, ou utilisez Minikube pour verifier les overlays de developpement et de staging.

Helm est adapte aux templates generiques. **Kustomize** est un outil integre a l'ecosysteme Kubernetes qui permet de modifier des manifests YAML existants sans les copier. On cree une `base` commune, puis des `overlays` qui ajoutent ou remplacent des valeurs pour le staging et la production.

Organisation possible :

```text
k8s/
  base/
    kustomization.yaml
    deployment.yaml
    service.yaml
  overlays/
    staging/
      kustomization.yaml
      replicas-patch.yaml
    production/
      kustomization.yaml
      replicas-patch.yaml
```

La base contient la description generique de l'application. Chaque overlay adapte uniquement les differences necessaires : replicas, image, ressources, hostname ou configuration.

Verification :

```bash
kubectl kustomize k8s/overlays/staging
kubectl apply -k k8s/overlays/staging
```

`kubectl kustomize` affiche le YAML final genere par Kustomize sans l'appliquer. `kubectl apply -k` genere ce YAML puis l'applique au cluster. L'option `-k` signifie que le chemin contient un fichier `kustomization.yaml`.

## 10. Secrets et stockage persistant

Les Secrets et un stockage local peuvent etre testes sur Minikube. La validation du stockage persistant du projet doit etre faite sur AWS avec Amazon EFS, afin de verifier que les donnees survivent au redeploiement et au changement de noeud.

Les identifiants et autres valeurs sensibles doivent etre places dans un objet `Secret` plutot que directement dans un manifest d'application.

Attention : une valeur encodee en base64 n'est pas chiffree. Un Secret Kubernetes ne doit donc pas etre considere comme une solution complete de chiffrement, et aucun secret reel ne doit etre commite dans Git.

Pour les donnees persistantes :

1. creer un `PersistentVolume` ou utiliser le driver EFS ;
2. creer un `PersistentVolumeClaim` ;
3. monter le claim dans le pod concerne ;
4. ecrire une donnee de test ;
5. supprimer le pod ;
6. verifier que la donnee est toujours presente apres le redeploiement.

Le laboratoire fournit un systeme de fichiers Amazon EFS partage entre les noeuds. Il doit etre monte sur les instances puis expose au cluster avec un `PersistentVolume` ou le driver EFS CSI.

Ajoutez aussi un `CronJob` repondant a un besoin operationnel concret, par exemple :

- rapport de sante quotidien ;
- rotation ou nettoyage des logs ;
- nettoyage d'un volume ;
- sauvegarde et restauration de la base de donnees.

Un **PersistentVolume** represente un espace de stockage disponible dans le cluster. Un **PersistentVolumeClaim** est la demande faite par une application pour obtenir cet espace. Le pod monte ensuite le claim comme un dossier. Cette separation permet de conserver les donnees meme si le pod est supprime.

Un **CronJob** lance automatiquement un Job selon une planification, par exemple chaque jour a 2 heures. Il est adapte aux sauvegardes, rapports et nettoyages periodiques.

## 11. Admission control

Commencez par tester la policy d'admission sur des ressources jetables en local si la version de Minikube la prend en charge. Elle doit ensuite etre verifiee avec prudence sur le cluster AWS, sans bloquer les composants systeme.

L'**admission control** est une etape de verification qui se produit lorsqu'un utilisateur demande de creer ou de modifier une ressource Kubernetes. Une policy peut accepter, refuser ou parfois avertir lorsqu'un manifest ne respecte pas les regles du cluster.

Le sujet demande d'experimenter le controle d'admission natif de Kubernetes avec `ValidatingAdmissionPolicy`, base sur CEL, sans webhook externe. La policy contient la regle ; la `ValidatingAdmissionPolicyBinding` indique a quelles ressources et dans quelles conditions cette regle s'applique.

Commencez par une ressource jetable et testez une regle simple, par exemple :

- obliger la presence de limites CPU et memoire ;
- exiger un ensemble de labels ;
- refuser un namespace ou une image non conforme.

Procedure recommandee :

1. creer la policy ;
2. l'associer a une binding ;
3. appliquer un manifest volontairement non conforme ;
4. verifier son rejet ;
5. corriger le manifest ;
6. verifier son acceptation.

Une policy mal configuree peut bloquer les composants systeme du cluster. Testez donc d'abord sur des ressources temporaires et documentez une methode de retour arriere.

Exemple de regle simple : refuser un pod qui ne declare aucune limite CPU ou memoire. L'objectif est de faire respecter une bonne pratique avant que la ressource soit acceptee par le cluster.

## 12. Auto-evaluation

L'evaluation du projet se fait en partie en direct. Preparez un script ou une checklist executable regulierement, et pas seulement avant la soutenance.

La verification doit notamment controler :

- les `requests` et `limits` de chaque workload ;
- la presence des labels obligatoires ;
- l'absence de secrets en clair dans Git ;
- l'accessibilite de l'Ingress ;
- le nombre de replicas ;
- les regles d'affinite ou d'anti-affinite ;
- la presence et l'etat de la policy d'admission ;
- la persistance des donnees apres suppression d'un pod ;
- l'etat des probes et des services ;
- la presence de logs exploitables.

Commandes de base pour la revue :

```bash
kubectl get all -A
kubectl get ingress -A
kubectl get pvc,pv -A
kubectl get secrets -A
kubectl get validatingadmissionpolicy,validatingadmissionpolicybinding
kubectl get events --sort-by=.lastTimestamp
```

Ces commandes servent a faire un etat general du cluster : `kubectl get all -A` liste les ressources applicatives de tous les namespaces, `kubectl get ingress -A` liste les regles d'acces externe, `kubectl get pvc,pv -A` verifie les demandes et volumes de stockage, `kubectl get secrets -A` liste les Secrets sans afficher leur contenu, et la derniere commande affiche les evenements recents.

## 13. Contraintes a respecter pour le projet

- ne pas recreer l'infrastructure AWS fournie ;
- utiliser Session Manager au lieu de supposer un acces SSH public ;
- utiliser `kube-1` comme point d'entree externe stable ;
- ne jamais pointer un service externe vers l'IP publique changeante d'un worker ;
- declarer les ressources CPU et memoire ;
- ajouter des probes de readiness et de liveness ;
- proteger les secrets et ne pas les commiter en clair ;
- utiliser un stockage persistant pour les donnees qui doivent survivre aux pods ;
- ajouter un CronJob utile ;
- produire au moins un chart Helm configurable ;
- prevoir une base et des overlays Kustomize si cette partie est retenue ;
- tester une policy d'admission sans bloquer le cluster ;
- fournir une checklist ou un script d'auto-evaluation ;
- documenter les choix, les limites et les resultats observes.

## 14. Checklist de progression

- [ ] Docker fonctionne localement.
- [ ] Minikube demarre et `kubectl` utilise le bon contexte.
- [ ] Un pod simple a ete cree, observe puis supprime.
- [ ] Un Deployment et un Service fonctionnent.
- [ ] Les replicas peuvent etre augmentes et reduits.
- [ ] Les ressources CPU/memoire sont definies.
- [ ] Les probes de sante fonctionnent.
- [ ] Les cas `Pending` et `OOMKilled` sont compris.
- [ ] Helm est installe et un chart PostgreSQL a ete teste.
- [ ] Un chart Helm generique a ete cree.
- [ ] Kustomize distingue au moins deux environnements.
- [ ] Les secrets ne sont pas en clair dans Git.
- [ ] Le stockage persistant survit a la suppression d'un pod.
- [ ] Un CronJob repond a un besoin concret.
- [ ] Une policy d'admission a ete testee sur des ressources jetables.
- [ ] La checklist d'auto-evaluation est executable.

## 15. Connexion OIDC d'Argo CD avec Dex

Le playbook `infra/ansible/argocd-auth.yaml`, appele apres `gitops.yaml` par `site.yaml`, configure OIDC et le RBAC d'Argo CD une fois l'application `identity` synchronisee.

Le client OAuth d'Argo CD utilise un secret dedie. Depuis un poste avec un contexte kubectl vers le cluster Sealed Secrets, recuperer le certificat public du controleur et generer les deux SealedSecrets :

```bash
kubeseal --fetch-cert --controller-name sealed-secrets-controller --controller-namespace kube-system > sealed-secrets-cert.pem
python scripts/seal-argocd-oidc-secret.py --cert sealed-secrets-cert.pem
```

Le script refuse d'ecraser ses sorties. Il genere un secret pour Dex dans `identity` et ajoute la meme cle au Secret `argocd-secret` dans `argocd`, sans remplacer les autres cles. Seuls les manifests scelles sont a versionner ; ne pas conserver ni commiter le secret en clair. Le certificat public peut etre reutilise pour preparer les manifests avant une reconstruction, a condition de restaurer les anciennes cles privees Sealed Secrets.

Publier les changements dans `dev` et attendre leur synchronisation dans le depot miroir lu par Argo CD avant de lancer le playbook. Pour reconstruire le cluster, executer `site.yaml` avec la sauvegarde des cles privees Sealed Secrets, comme decrit dans la section de reprise.

Apres le deploiement, tester un utilisateur du realm `kube` dans chacun des groupes `kube-admins` et `kube-readers`. Le premier doit disposer des droits administrateur Argo CD et le second de droits en lecture seule. Garder le compte local de secours actif jusqu'a validation des deux connexions.

## Ressources

- `kube-bootstrap.pdf` : tutoriel et environnement de demarrage ;
- `kube-project.pdf` : sujet principal et contraintes du projet ;
- documentation officielle Kubernetes ;
- documentation officielle Docker ;
- documentation officielle Helm ;
- documentation officielle AWS Systems Manager, EFS et EC2.
