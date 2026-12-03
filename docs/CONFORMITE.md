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
