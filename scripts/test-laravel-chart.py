"""Run from any directory with Python 3, PyYAML, kubectl and Helm. No cluster required."""

from pathlib import Path
import subprocess
import unittest

import yaml


CHART = Path(__file__).resolve().parents[1] / "app/charts/laravel"
VALUES = CHART.parents[1] / "gitops/app/values.yaml"
NAMESPACE = "projet-kube"


def render(*overrides):
    command = ["helm", "template", "laravel", str(CHART), "-f", str(VALUES), "-n", NAMESPACE, "--kube-version", "1.31.0"]
    for setting in overrides:
        command.extend(["--set", setting])
    result = subprocess.run(command, capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ValueError(result.stderr)
    items = list(yaml.safe_load_all(result.stdout))
    if len(items) != 5 or {item["kind"] for item in items} != {"Job", "Deployment", "Service", "Ingress", "ConfigMap"}:
        raise AssertionError("Unexpected number of resources")
    return {item["kind"]: item for item in items}


class LaravelChartTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.objects = render()
        cls.deployment = cls.objects["Deployment"]["spec"]
        cls.template = cls.deployment["template"]
        cls.pod = cls.template["spec"]
        cls.web = cls.pod["containers"][0]

    def test_gitops_sources_and_ownership(self):
        apps = CHART.parents[2] / "infra/gitops/applications"
        app = yaml.safe_load((apps / "laravel.yaml").read_text(encoding="utf-8"))
        self.assertEqual("Application", app["kind"])
        self.assertEqual({"namespace": "argocd", "name": "laravel"}, app["metadata"])
        spec = app["spec"]
        self.assertEqual({"server": "https://kubernetes.default.svc", "namespace": NAMESPACE}, spec["destination"])
        config, chart = spec["sources"]
        for source in (config, chart):
            self.assertEqual("https://github.com/ManuLeitao/kube.git", source["repoURL"])
            self.assertEqual("dev", source["targetRevision"])
        self.assertEqual("app/gitops/app", config["path"])
        self.assertEqual("app/charts/laravel", chart["path"])
        self.assertEqual("laravel", chart["helm"]["releaseName"])
        self.assertEqual([f"${config['ref']}/{config['path']}/values.yaml"], chart["helm"]["valueFiles"])
        policy = spec["syncPolicy"]
        self.assertEqual({"prune": True, "selfHeal": True, "allowEmpty": False}, policy["automated"])
        self.assertEqual(0, policy["retry"]["limit"])
        self.assertIn("FailOnSharedResource=true", policy["syncOptions"])
        self.assertIn("PruneLast=true", policy["syncOptions"])
        self.assertNotIn("CreateNamespace=true", policy["syncOptions"])
        self.assertNotIn("ApplyOutOfSyncOnly=true", policy["syncOptions"])

    def test_kustomize_keeps_strict_scopes_and_secret_references(self):
        rendered = subprocess.check_output(["kubectl", "kustomize", str(VALUES.parent)])
        items = list(yaml.safe_load_all(rendered))
        self.assertEqual(2, len(items))
        by_name = {item["metadata"]["name"]: item for item in items}
        refs = {e["name"]: e["valueFrom"]["secretKeyRef"] for e in self.web["env"]}
        password = refs["DB_PASSWORD"]
        db_file = VALUES.parent.parent / "db/manifests/credentials.yaml"
        db = {x["metadata"]["name"]: x for x in yaml.safe_load_all(db_file.read_bytes())}
        self.assertIn(password["key"], db[password["name"]]["spec"]["encryptedData"])
        self.assertTrue(by_name.keys().isdisjoint(db.keys()))
        expected = {
            self.pod["imagePullSecrets"][0]["name"]: (".dockerconfigjson", "kubernetes.io/dockerconfigjson"),
            refs["APP_KEY"]["name"]: ("APP_KEY", "Opaque"),
        }
        self.assertEqual(expected.keys(), by_name.keys())
        for name, (field, kind) in expected.items():
            secret = by_name[name]
            self.assertEqual("SealedSecret", secret["kind"])
            self.assertEqual(NAMESPACE, secret["metadata"]["namespace"])
            self.assertEqual(kind, secret["spec"]["template"]["type"])
            self.assertEqual({field}, set(secret["spec"]["encryptedData"]))
            original = yaml.safe_load((VALUES.parent / "manifests" / f"{name}.yaml").read_bytes())
            self.assertEqual(original, secret)

    def test_aws_host_and_ingress_health(self):
        variables = CHART.parents[2] / "infra/ansible/group_vars/all.yaml"
        domain = yaml.safe_load(variables.read_bytes())["public_domain"]
        self.assertEqual("https://app." + domain, self.objects["ConfigMap"]["data"]["APP_URL"])
        flag = "argocd.argoproj.io/ignore-healthcheck"
        self.assertEqual("true", self.objects["Ingress"]["metadata"]["annotations"][flag])
        for kind in ("Deployment", "Job", "Service", "ConfigMap"):
            self.assertNotIn(flag, self.objects[kind]["metadata"]["annotations"])
        normal = render("ingress.ignoreArgoHealthCheck=false")
        self.assertNotIn(flag, normal["Ingress"]["metadata"]["annotations"])

    def test_ingress_to_container(self):
        for resource in self.objects.values():
            self.assertEqual(NAMESPACE, resource["metadata"]["namespace"])
            expected = "laravel-migrations" if resource["kind"] == "Job" else "laravel"
            self.assertEqual(expected, resource["metadata"]["labels"]["app.kubernetes.io/name"])
        ingress = self.objects["Ingress"]
        self.assertEqual("letsencrypt-prod", ingress["metadata"]["annotations"]["cert-manager.io/cluster-issuer"])
        spec = ingress["spec"]
        self.assertEqual("traefik", spec["ingressClassName"])
        host = "app.34.251.243.113.sslip.io"
        self.assertEqual([host], spec["tls"][0]["hosts"])
        self.assertEqual(host, spec["rules"][0]["host"])
        backend = spec["rules"][0]["http"]["paths"][0]["backend"]["service"]
        service = self.objects["Service"]
        self.assertEqual(service["metadata"]["name"], backend["name"])
        self.assertEqual("ClusterIP", service["spec"]["type"])
        port = service["spec"]["ports"][0]
        self.assertEqual(port["name"], backend["port"]["name"])
        self.assertEqual(port["targetPort"], self.web["ports"][0]["name"])
        self.assertEqual(80, self.web["ports"][0]["containerPort"])
        selector = service["spec"]["selector"]
        self.assertEqual(self.deployment["selector"]["matchLabels"], selector)
        self.assertLessEqual(selector.items(), self.template["metadata"]["labels"].items())

    def test_database_and_secrets(self):
        config = self.objects["ConfigMap"]
        self.assertEqual(config["metadata"]["name"], self.web["envFrom"][0]["configMapRef"]["name"])
        self.assertEqual("mysql", config["data"]["DB_CONNECTION"])
        self.assertEqual("mysql", config["data"]["DB_HOST"])
        self.assertEqual("cookie", config["data"]["SESSION_DRIVER"])
        self.assertEqual("false", config["data"]["APP_DEBUG"])
        self.assertFalse({"APP_KEY", "DB_PASSWORD", "DATABASE_URL"} & config["data"].keys())
        self.assertEqual([{"name": "ghcr-pull-secret"}], self.pod["imagePullSecrets"])
        refs = {e["name"]: e["valueFrom"]["secretKeyRef"] for e in self.web["env"]}
        self.assertEqual({
            "APP_KEY": {"name": "laravel-app", "key": "APP_KEY"},
            "DB_PASSWORD": {"name": "mysql-laravel", "key": "DB_PASSWORD"},
        }, refs)

    def test_rollout(self):
        self.assertEqual(2, self.deployment["replicas"])
        self.assertEqual({"maxSurge": 1, "maxUnavailable": 0}, self.deployment["strategy"]["rollingUpdate"])
        self.assertRegex(self.web["image"], r"^ghcr\.io/manuleitao/kube-app@sha256:[0-9a-f]{64}$")
        self.assertEqual("arm64", self.pod["nodeSelector"]["kubernetes.io/arch"])
        rules = self.pod["affinity"]["podAntiAffinity"]["requiredDuringSchedulingIgnoredDuringExecution"]
        self.assertEqual("kubernetes.io/hostname", rules[0]["topologyKey"])
        self.assertEqual(["pod-template-hash"], rules[0]["matchLabelKeys"])
        self.assertEqual(self.deployment["selector"], rules[0]["labelSelector"])
        for section in ("requests", "limits"):
            self.assertTrue({"cpu", "memory"} <= self.web["resources"][section].keys())
        for probe in ("startupProbe", "livenessProbe", "readinessProbe"):
            http = self.web[probe]["httpGet"]
            self.assertEqual("http", http["port"])
            self.assertEqual("/" if probe == "readinessProbe" else "/robots.txt", http["path"])

    def test_sync_waves_and_hook(self):
        for kind, wave in {"ConfigMap": "-1", "Job": "0", "Service": "1",
                           "Deployment": "1", "Ingress": "2"}.items():
            annotations = self.objects[kind]["metadata"]["annotations"]
            self.assertEqual(wave, annotations["argocd.argoproj.io/sync-wave"])
            if kind != "Job":
                self.assertNotIn("argocd.argoproj.io/hook", annotations)
        manifests = CHART.parents[1] / "gitops/app/manifests"
        for name in ("laravel-app", "ghcr-pull-secret"):
            secret = yaml.safe_load((manifests / f"{name}.yaml").read_text(encoding="utf-8"))
            self.assertEqual("SealedSecret", secret["kind"])
            self.assertEqual(NAMESPACE, secret["metadata"]["namespace"])
            self.assertEqual(name, secret["metadata"]["name"])
            self.assertEqual("-2", secret["metadata"]["annotations"]["argocd.argoproj.io/sync-wave"])
        meta = self.objects["Job"]["metadata"]
        self.assertEqual("laravel-migrations", meta["name"])
        self.assertEqual("Sync", meta["annotations"]["argocd.argoproj.io/hook"])
        self.assertEqual("BeforeHookCreation", meta["annotations"]["argocd.argoproj.io/hook-delete-policy"])

    def test_job_lifecycle_and_isolation(self):
        job = self.objects["Job"]["spec"]
        self.assertEqual(1, job["completions"])
        self.assertEqual(1, job["parallelism"])
        self.assertEqual(0, job["backoffLimit"])
        self.assertEqual(300, job["activeDeadlineSeconds"])
        self.assertNotIn("ttlSecondsAfterFinished", job)
        labels = job["template"]["metadata"]["labels"]
        self.assertFalse(self.objects["Service"]["spec"]["selector"].items() <= labels.items())
        self.assertFalse(self.deployment["selector"]["matchLabels"].items() <= labels.items())
        pod = job["template"]["spec"]
        self.assertEqual("Never", pod["restartPolicy"])
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(1, len(pod["containers"]))
        container = pod["containers"][0]
        self.assertEqual(["sh", "-ec"], container["args"][:2])
        script = container["args"][2]
        self.assertIn("php docker/check-mysql.php", script)
        self.assertTrue(script.rstrip().endswith("exec php artisan migrate --force --no-interaction"))
        self.assertNotIn("args", self.web)
        self.assertNotIn("command", self.web)

    def test_job_uses_same_runtime_as_web(self):
        changed = render("image.digest=sha256:" + "a" * 64, "appKeySecret=new-key",
                         "mysql.passwordSecret=new-password", "image.pullSecret=new-pull",
                         "resources.limits.cpu=750m")
        for docs in (self.objects, changed):
            job = docs["Job"]["spec"]["template"]["spec"]
            web = docs["Deployment"]["spec"]["template"]["spec"]
            for field in ("nodeSelector", "imagePullSecrets"):
                self.assertEqual(web[field], job[field])
            self.assertEqual(web["affinity"]["nodeAffinity"], job["affinity"]["nodeAffinity"])
            for field in ("image", "env", "envFrom", "resources"):
                self.assertEqual(web["containers"][0][field], job["containers"][0][field])

    def test_migration_overrides(self):
        docs = render("migrations.connectionAttempts=3", "migrations.retryDelaySeconds=2",
                      "migrations.activeDeadlineSeconds=90", "migrations.connectionTimeoutSeconds=8")
        job = docs["Job"]["spec"]
        self.assertEqual(90, job["activeDeadlineSeconds"])
        script = job["template"]["spec"]["containers"][0]["args"][2]
        for text in ("limit=3", "sleep 2", "timeout 8s"):
            self.assertIn(text, script)

    def test_configuration_change_triggers_rollout(self):
        changed = render("ingress.host=app.example.org", "mysql.host=db", "service.port=8080")
        self.assertEqual("https://app.example.org", changed["ConfigMap"]["data"]["APP_URL"])
        self.assertEqual("db", changed["ConfigMap"]["data"]["DB_HOST"])
        self.assertEqual(8080, changed["Service"]["spec"]["ports"][0]["port"])
        old = self.template["metadata"]["annotations"]["checksum/config"]
        new = changed["Deployment"]["spec"]["template"]["metadata"]["annotations"]["checksum/config"]
        self.assertNotEqual(old, new)

    def test_reject_invalid_values(self):
        for value in ("image.digest=latest", "replicaCount=1", "mysql.password=forbidden",
                      "mysql.port=70000", "image.pullSecret=", "resources.requests.cpu=null",
                      "migrations.connectionAttempts=0", "migrations.activeDeadlineSeconds=-1",
                      "migrations.retryDelaySeconds=0", "migrations.connectionTimeoutSeconds=off"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                render(value)


if __name__ == "__main__":
    unittest.main()
