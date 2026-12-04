# Admission

Policies : `require-labels`, `require-resources`, `allowed-registries`. Paramètres dans la ConfigMap `kube-admission/admission-params`.

Activées par namespace avec le label `kube-admission/mode` (`deny` ou `warn`) :

```bash
kubectl apply -k infra/admission
kubectl label namespace <ns> kube-admission/mode=deny
infra/admission/tests/run-tests.sh
```
