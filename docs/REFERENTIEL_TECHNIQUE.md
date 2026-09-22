# Choix techniques et règles du projet KUBE

À remplir en équipe. Les propositions et conseils ne sont pas des choix validés. Source : [sujet du projet](kube-project.pdf).

## 1. Choix techniques

| Besoin | Imposé ou proposé par le sujet | Notre choix / version |
| --- | --- | --- |
| Orchestration | Kubernetes imposé | À compléter |
| Provisionnement | Ansible imposé | À compléter |
| Installation de Kubernetes | Méthode ou distribution non précisée | À compléter |
| Runtime de conteneurs | Non précisé | À compléter |
| Réseau des pods / CNI | Non précisé | À compléter |
| Exposition des services | Ingress : Nginx ou Traefik proposés ; Gateway API : Traefik ou Envoy Gateway proposés. Respecter l'exposition NodePort du laboratoire. | À compléter |
| Noms de domaine | sslip.io ou nip.io, vers l'IP publique stable de kube-1 | À compléter |
| Dashboard Kubernetes | Kubernetes Dashboard ou Headlamp proposés | À compléter |
| Monitoring et alertes | kube-prometheus ou VictoriaMetrics proposés ; Grafana cité pour la visualisation | À compléter |
| Centralisation des logs | Loki proposé ; collecteur non précisé | À compléter |
| Opérateur GitOps | Argo CD ou Flux CD proposés | À compléter |
| Gestion des manifests | Kustomize demandé | À compléter |
| Packaging de l'application | Chart Helm à créer | À compléter |
| Base de données et chart | Chart officiel demandé ; l'application fournie utilise MySQL | À compléter |
| Gestion des secrets | Sealed Secrets ou External Secrets, choix à justifier | À compléter |
| Certificats HTTPS | cert-manager et Let's Encrypt demandés | À compléter |
| Authentification fédérée | OIDC via Dex demandé | À compléter |
| Fournisseur d'identité | À héberger dans le cluster ; Keycloak proposé | À compléter |
| Contrôle d'admission | ValidatingAdmissionPolicy avec CEL imposé | À compléter |
| Registre d'images | Privé et authentifié ; produit non précisé | À compléter |
| Stockage persistant | EFS fourni et PersistentVolume ; raccordement à choisir | À compléter |
| Accès aux VM / connexion Ansible | IAM Identity Center et SSM ; méthode de connexion Ansible à définir | À compléter |
| Dépôts Git | Deux dépôts ou deux dossiers séparant infrastructure et application | À compléter |
| Construction des images / CI | Outils non précisés ; CI facultative | À compléter |
| Sauvegarde / restauration | Outils non précisés, selon l'usage retenu | À compléter |
| Autre technologie / bonus | Facultatif, à justifier | À compléter |

## 2. Règles d'exploitation

| Sujet | Points à décider / contraintes à respecter | Notre règle |
| --- | --- | --- |
| Répartition des réplicas | Plusieurs réplicas applicatifs sur des nœuds différents : nombre, nœuds autorisés et règles de placement | À compléter |
| Ressources CPU / mémoire | Requests et limits demandées : valeurs par composant et capacité disponible pour les mises à jour | À compléter |
| Nommage et labels | Définir les namespaces, noms et labels communs ; labels demandés sur les ressources | À compléter |
| Versions et images | Versions utilisées, convention des tags et méthode de mise à jour | À compléter |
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
