# Conformité

## Labels

| Label | Valeur | |
| --- | --- | --- |
| `app.kubernetes.io/name` | nom du composant (`laravel`, `mysql`, `grafana`…) | obligatoire, vérifié par l'admission |
| `app.kubernetes.io/part-of` | `kube` | recommandé |
| `app.kubernetes.io/component` | rôle (`web`, `database`, `monitoring`…) | recommandé |
| `app.kubernetes.io/instance`, `app.kubernetes.io/managed-by` | | ajoutés par Helm |

## Namespaces

| Namespace | Contenu |
| --- | --- |
| `projet-kube` | application et MySQL, `kube-admission/mode=deny` |
| `traefik`, `cert-manager`, `argocd` | composants existants |
| `identity` | Keycloak, Dex |
| `observability` | Prometheus, Alertmanager, Grafana, Loki, Alloy |
| `kube-admission` | paramètres des policies d'admission |

## Checklist

Chaque workload :

- [ ] labels ci-dessus
- [ ] `requests` et `limits` CPU/mémoire
- [ ] `readinessProbe` et `livenessProbe`
- [ ] image versionnée (pas de `latest`), depuis le registre privé pour l'application
- [ ] configuration en ConfigMap, données sensibles en Secret chiffré, rien en clair dans Git

Application :

- [ ] au moins 2 réplicas sur des nœuds différents (anti-affinité)
- [ ] rollout qui garde l'ancienne version tant que la nouvelle n'est pas prête
- [ ] base de données sur un PVC adossé à EFS
- [ ] CronJob avec un besoin réel

Plateforme :

- [ ] endpoints publics en HTTPS
- [ ] OIDC sur Argo CD, Grafana, Headlamp et l'API Kubernetes
- [ ] déploiements via Argo CD
- [ ] policies d'admission actives
- [ ] métriques et logs collectés
