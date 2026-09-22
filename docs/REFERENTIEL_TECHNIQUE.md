# Choix techniques et règles du projet KUBE

À remplir en équipe. Les propositions et conseils ne sont pas des choix validés. Source : [sujet du projet](kube-project.pdf).

## 1. Choix techniques

| Besoin | Imposé ou proposé par le sujet | Notre choix / version |
| --- | --- | --- |
| Orchestration | Kubernetes imposé | K8s |
| Provisionnement | Ansible imposé | Ansible |
| Installation de Kubernetes | Méthode ou distribution non précisée | Via Ansible |
| Runtime de conteneurs | Non précisé | ??? |
| Réseau des pods / CNI | Non précisé | ??? |
| Exposition des services | Ingress : Nginx ou Traefik proposés. Respecter l'exposition NodePort du laboratoire. | Ingress -> (a définir) |
| Noms de domaine | sslip.io ou nip.io, vers l'IP publique stable de kube-1 | concaprer DuckDNS et sslip.io |
| Dashboard Kubernetes | Kubernetes Dashboard ou Headlamp proposés | à comparer |
| Monitoring et alertes | kube-prometheus ou VictoriaMetrics proposés ; Grafana cité pour la visualisation | à comparer |
| Centralisation des logs | Loki proposé ; collecteur non précisé | Loki |
| Opérateur GitOps | Argo CD ou Flux CD proposés | Argo CD |
| Gestion des manifests | Kustomize demandé | Kustomize|
| Packaging de l'application | Chart Helm à créer | Chart Helm |
| Base de données et chart | Chart officiel demandé ; l'application fournie utilise MySQL | MySQL |
| Gestion des secrets | Sealed Secrets ou External Secrets, choix à justifier | à comparer et comprendre comment l'utiliser |
| Certificats HTTPS | cert-manager et Let's Encrypt demandés | comparer, certbot, cert-manager et let's encrypt |
| Authentification fédérée | OIDC via Dex demandé | oidc via dex |
| Fournisseur d'identité | À héberger dans le cluster, Keycloak proposé | Vérifier si on peut utilsier dex si pas possible alors Keycloak |
| Contrôle d'admission | ValidatingAdmissionPolicy avec CEL imposé | ??? |
| Registre d'images | Privé et authentifié ; produit non précisé | ??? |
| Stockage persistant | EFS fourni et PersistentVolume ; raccordement à choisir | Définir les persistent volume |
| Accès aux VM / connexion Ansible | IAM Identity Center et SSM ; méthode de connexion Ansible à définir | SSMS, SSH |
| Dépôts Git | deux dossiers séparant infrastructure et application | Fait |
| Construction des images / CI | Outils non précisés ; CI facultative |  |
| Sauvegarde / restauration | Outils non précisés, selon l'usage retenu | A définir quoi sauvegarder |
| Autre technologie / bonus | Facultatif, à justifier | À compléter |

## 2. Règles d'exploitation

| Sujet | Points à décider / contraintes à respecter | Notre règle |
| --- | --- | --- |
| Répartition des réplicas | Plusieurs réplicas applicatifs sur des nœuds différents : nombre, nœuds autorisés et règles de placement | Pour l'app, un réplicas sur les cluste 2 et 3, argoCD 2 replicas sur le cluster 1 |
| Ressources CPU / mémoire | Requests et limits demandées : valeurs par composant et capacité disponible pour les mises à jour | à définir plus tard |
| Nommage et labels | Définir les namespaces, noms et labels communs ; labels demandés sur les ressources | APP, une label par serveice "argoCd" |
| Versions et images | Versions utilisées, convention des tags et méthode de mise à jour | à définir |
| Configuration et secrets | ConfigMaps pour les paramètres non sensibles ; Secrets pour les valeurs sensibles ; aucun secret en clair dans Git | À compléter |
| Gestion des accès | Groupes et droits ; OIDC doit couvrir les outils, kubectl et l'API Kubernetes | À compléter |
| Registre privé | Qui peut publier ou télécharger les images ? Comment gérer et renouveler les identifiants ? | À compléter |
| Admission | Quelles règles refuseront une ressource : labels manquants, ressources absentes, registre non autorisé ? Quel périmètre ? | À compléter |
| Réseau et HTTPS | Services publics ou internes, domaines et ports ; HTTPS sur les endpoints exposés, contrôle des certificats | À compléter |
| Répartition Ansible / GitOps | Qui gère quelles ressources ? Comment amorcer le cluster et traiter les modifications manuelles ? | À compléter |
| Validation des changements | Relecture, tests avant intégration et mise à jour de ce document | À compléter |
| Santé et déploiements | Probes, stratégie de rollout et test de disponibilité ; une version défectueuse ne doit pas remplacer la version saine | À compléter |
| Retour arrière | Quand revenir à une version saine, comment le faire depuis Git et qui s'en charge ? | À compléter |
| Migrations et initialisation | Quand exécuter les migrations et le seeding ? Comment éviter les exécutions concurrentes ou répétées ? | À compléter |
| Stockage et persistance | Volumes, droits et conservation ; vérifier que les données survivent au redémarrage du pod de base | À compléter |
| Usage des CronJobs | Choisir un besoin réel : sauvegarde, maintenance, rapport ou autre. La sauvegarde quotidienne n'est pas imposée. | À compléter |
| Planification des CronJobs | Fréquence, horaire, fuseau, chevauchement, tentatives et traitement des exécutions manquées ; tenir compte des arrêts nocturnes | À compléter |
| Sauvegardes, si retenues | Données concernées, fréquence, destination, protection et durée de conservation | À compléter |
| Restauration, si retenue | Procédure, fréquence des tests, responsable et résultat attendu | À compléter |
| Monitoring et logs | Métriques, journaux, tableaux de bord, durée de conservation et exclusion des données sensibles | À compléter |
| Alertes | Incidents surveillés, seuils, destinataires et action attendue ; inclure les tâches planifiées si utile | À compléter |
| Reprise et reconstruction | Contrôles après arrêt des VM, reconstruction Ansible/GitOps et récupération des secrets | À compléter |
| Validation finale | Preuves de répartition, persistance, GitOps, rollout défectueux, HTTPS, OIDC, admission et CronJob | À compléter |
| Autre règle d'équipe | Ajouter les règles utiles au fur et à mesure | À compléter |
