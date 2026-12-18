"""Run from any directory with Python 3, PyYAML and Helm. No cluster required."""

from pathlib import Path
import subprocess
import unittest

import yaml


CHART = Path(__file__).resolve().parents[1] / "app/charts/laravel"
NAMESPACE = "projet-kube"


def render(*overrides):
    command = ["helm", "template", "laravel", str(CHART), "-n", NAMESPACE, "--kube-version", "1.31.0"]
    for setting in overrides:
        command.extend(["--set", setting])
    result = subprocess.run(command, capture_output=True, encoding="utf-8")
    if result.returncode:
        raise ValueError(result.stderr)
    items = list(yaml.safe_load_all(result.stdout))
    if len(items) != 4:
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

    def test_ingress_to_container(self):
        for resource in self.objects.values():
            self.assertEqual(NAMESPACE, resource["metadata"]["namespace"])
            self.assertEqual("laravel", resource["metadata"]["labels"]["app.kubernetes.io/name"])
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
                      "mysql.port=70000", "image.pullSecret=", "resources.requests.cpu=null"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                render(value)


if __name__ == "__main__":
    unittest.main()
