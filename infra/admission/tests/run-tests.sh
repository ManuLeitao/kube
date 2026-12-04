#!/usr/bin/env bash
set -uo pipefail
shopt -s lastpipe

NS_DENY=adm-test-deny
NS_WARN=adm-test-warn
NS_OFF=adm-test-off
PASS=0
FAIL=0

cleanup() {
  kubectl delete namespace "$NS_DENY" "$NS_WARN" "$NS_OFF" --ignore-not-found --wait=false >/dev/null 2>&1
}
trap cleanup EXIT

allowed=$(kubectl -n kube-admission get configmap admission-params -o jsonpath='{.data.allowedRegistries}' 2>/dev/null)
first_allowed=$(printf '%s' "$allowed" | cut -d, -f1 | tr -d ' ')
if [ -z "$first_allowed" ]; then
  echo "ConfigMap kube-admission/admission-params absente ou allowedRegistries vide." >&2
  exit 2
fi
GOOD_IMAGE="${first_allowed}demo:1.0.0"
BAD_IMAGE="untrusted.example.com/demo:1.0.0"

deployment() {
  local ns=$1 name=$2; shift 2
  local opts=" $* "
  local obj_label="app.kubernetes.io/name: $name" pod_label="app.kubernetes.io/name: $name"
  local image=$GOOD_IMAGE limits="limits: {cpu: 100m, memory: 64Mi}" init=""
  [[ $opts == *" no-obj-label "* ]] && obj_label="team: p4"
  [[ $opts == *" no-pod-label "* ]] && pod_label="team: p4"
  [[ $opts == *" no-limits "* ]] && limits=""
  [[ $opts == *" bad-image "* ]] && image=$BAD_IMAGE
  [[ $opts == *" short-image "* ]] && image="nginx:1.27"
  [[ $opts == *" bad-init "* ]] && init="      initContainers:
        - name: init
          image: $GOOD_IMAGE"
  cat <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: $name
  namespace: $ns
  labels:
    app: $name
    $obj_label
spec:
  replicas: 1
  selector:
    matchLabels: {app: $name}
  template:
    metadata:
      labels:
        app: $name
        $pod_label
    spec:
$init
      containers:
        - name: web
          image: $image
          resources:
            requests: {cpu: 50m, memory: 32Mi}
            $limits
EOF
}

cronjob() {
  local ns=$1 name=$2; shift 2
  local opts=" $* " pod_label="app.kubernetes.io/name: $name"
  [[ $opts == *" no-pod-label "* ]] && pod_label="team: p4"
  cat <<EOF
apiVersion: batch/v1
kind: CronJob
metadata:
  name: $name
  namespace: $ns
  labels:
    app.kubernetes.io/name: $name
spec:
  schedule: "0 12 * * *"
  timeZone: Europe/Paris
  jobTemplate:
    spec:
      template:
        metadata:
          labels:
            $pod_label
        spec:
          restartPolicy: OnFailure
          containers:
            - name: job
              image: $GOOD_IMAGE
              resources:
                requests: {cpu: 50m, memory: 32Mi}
                limits: {cpu: 100m, memory: 64Mi}
EOF
}

bare_pod() {
  cat <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: $2
  namespace: $1
  labels:
    app.kubernetes.io/name: $2
spec:
  containers:
    - name: web
      image: $GOOD_IMAGE
EOF
}

expect() {
  local want=$1 desc=$2 out got
  if out=$(kubectl apply --dry-run=server -f - 2>&1); then
    if grep -q '^Warning:' <<<"$out"; then got=warn; else got=accept; fi
  else
    got=deny
  fi
  if [ "$got" = "$want" ]; then
    PASS=$((PASS + 1)); printf '  ok     %-58s -> %s\n' "$desc" "$got"
  else
    FAIL=$((FAIL + 1)); printf '  ECHEC  %-58s -> %s (attendu : %s)\n' "$desc" "$got" "$want"
  fi
  if [ "$got" != accept ]; then
    grep -m1 -oE "(denied request|Warning): .*" <<<"$out" | sed -E 's/^/           /' | cut -c1-200
  fi
}

for ns in "$NS_DENY" "$NS_WARN" "$NS_OFF"; do
  kubectl create namespace "$ns" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
done
kubectl label namespace "$NS_DENY" kube-admission/mode=deny --overwrite >/dev/null
kubectl label namespace "$NS_WARN" kube-admission/mode=warn --overwrite >/dev/null

echo "Registres autorisés : $allowed"
echo
echo "Namespace $NS_DENY (kube-admission/mode=deny)"
deployment "$NS_DENY" conforme                  | expect accept "Deployment conforme"
deployment "$NS_DENY" sans-label no-obj-label   | expect deny   "Deployment sans label obligatoire"
deployment "$NS_DENY" pod-sans-label no-pod-label | expect deny "Deployment, template de pod sans label"
deployment "$NS_DENY" sans-limits no-limits     | expect deny   "Deployment sans limits"
deployment "$NS_DENY" init-sans-res bad-init    | expect deny   "initContainer sans requests/limits"
deployment "$NS_DENY" mauvais-registre bad-image | expect deny  "Image d'un registre non autorisé"
if [[ ",$allowed" == *",docker.io/"* ]]; then
  echo "  (test du nom court ignoré : docker.io est autorisé)"
else
  deployment "$NS_DENY" nom-court short-image   | expect deny   "Nom court (nginx -> docker.io/library/nginx)"
fi
cronjob "$NS_DENY" cron-conforme                | expect accept "CronJob conforme"
cronjob "$NS_DENY" cron-sans-label no-pod-label | expect deny   "CronJob, template de pod sans label"
bare_pod "$NS_DENY" pod-isole                   | expect deny   "Pod isolé sans resources"
echo
echo "Namespace $NS_WARN (kube-admission/mode=warn)"
deployment "$NS_WARN" non-conforme no-obj-label no-limits bad-image | expect warn "Deployment non conforme : accepté avec avertissement"
echo
echo "Namespace $NS_OFF (sans label) et kube-system"
deployment "$NS_OFF" non-conforme no-obj-label no-limits bad-image | expect accept "Deployment non conforme hors périmètre"
deployment kube-system non-conforme no-obj-label no-limits bad-image | expect accept "Deployment non conforme dans kube-system"

echo
echo "Résultat : $PASS ok, $FAIL échec(s)"
[ "$FAIL" -eq 0 ]
