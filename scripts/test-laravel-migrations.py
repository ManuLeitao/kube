"""Exercise the rendered Laravel Job on a disposable Docker network, without kubectl."""

import base64
import os
from pathlib import Path
import secrets
import subprocess
import time
import uuid

import yaml


CHART = Path(__file__).resolve().parents[1] / "app/charts/laravel"
VALUES = CHART.parents[1] / "gitops/app/values.yaml"
MYSQL_IMAGE = "mysql:8.0.46"


def docker(*args, env=None, check=True, timeout=90):
    return subprocess.run(
        ["docker", *args], env=env, check=check, timeout=timeout,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
    )


def render(*overrides):
    args = ["helm", "template", "laravel", str(CHART), "-f", str(VALUES), "-n", "projet-kube", "--kube-version", "1.31.0"]
    for setting in overrides:
        args.extend(["--set", setting])
    manifests = subprocess.check_output(args)
    return {item["kind"]: item for item in yaml.safe_load_all(manifests)}


def main():
    manifests = render()
    short = render("migrations.connectionAttempts=2", "migrations.retryDelaySeconds=1")
    network = "laravel-test-" + uuid.uuid4().hex[:12]
    db, job = network + "-mysql", network + "-job"
    key = "base64:" + base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    password = secrets.token_hex(24)
    wrong = secrets.token_hex(24)
    root = secrets.token_hex(24)

    def sql(statement):
        result = docker(
            "exec", db, "sh", "-ec",
            'MYSQL_PWD="$MYSQL_PASSWORD" exec mysql -h127.0.0.1 -ularavel -BN laravel -e "$1"',
            "query", statement,
        )
        return result.stdout.strip()

    def migrate(case, docs, expected, *, db_password=password, restart=False):
        spec = docs["Job"]["spec"]
        pod = spec["template"]["spec"]
        container = pod["containers"][0]
        config = docs["ConfigMap"]["data"]
        # Never pass an external database address to a migration test.
        if (config["DB_HOST"], config["DB_DATABASE"], config["DB_USERNAME"]) != ("mysql", "laravel", "laravel"):
            raise RuntimeError("The test expects the default isolated MySQL settings")
        env = dict(os.environ, **config, APP_KEY=key, DB_PASSWORD=db_password)
        flags = [opt for name in [*config, "APP_KEY", "DB_PASSWORD"] for opt in ("-e", name)]
        security = pod["securityContext"]
        user = f"{security['runAsUser']}:{security['runAsGroup']}"
        docker("run", "-d", "--name", job, "--platform", "linux/arm64",
               "--network", network, "--user", user, "--cap-drop=ALL",
               "--security-opt=no-new-privileges", *flags,
               container["image"], *container["args"], env=env)
        try:
            if restart:
                for _ in range(45):
                    if "(1/" in docker("logs", job).stdout:
                        break
                    time.sleep(1)
                else:
                    raise RuntimeError("No retry observed before MySQL recovery")
                docker("start", db)
            code = int(docker("wait", job, timeout=spec["activeDeadlineSeconds"]).stdout.strip())
            logs = docker("logs", job).stdout
            if any(value in logs for value in (key, root, password, wrong)):
                raise RuntimeError("Credential found in Job output")
            if code != expected:
                raise RuntimeError(f"{case}: exit {code} instead of {expected}\n{logs[-1000:]}")
            if expected and docs is short:
                if "(2/2)" not in logs or "Connexion MySQL validée" in logs:
                    raise RuntimeError(f"{case}: unexpected preflight behaviour")
            print(f"{case}: exit {code}", flush=True)
            return logs
        finally:
            docker("rm", "-fv", job, check=False)

    docker("network", "create", "--internal", network)
    try:
        docker("run", "-d", "--name", db, "--network", network, "--network-alias", "mysql",
               "-e", "MYSQL_DATABASE=laravel", "-e", "MYSQL_USER=laravel",
               "-e", "MYSQL_PASSWORD", "-e", "MYSQL_ROOT_PASSWORD", MYSQL_IMAGE,
               env=dict(os.environ, MYSQL_PASSWORD=password, MYSQL_ROOT_PASSWORD=root))

        first = migrate("Empty database", manifests, 0)
        if sql("SELECT COUNT(*) FROM migrations") != "5" or first.count("Migrated:") != 5:
            raise RuntimeError("Expected five migrations")
        sql("INSERT INTO counters (count) VALUES (7)")
        second = migrate("Re-run", manifests, 0)
        if "Nothing to migrate" not in second or sql("SELECT SUM(count) FROM counters") != "7":
            raise RuntimeError("Non-idempotent migration")
        print("Five migrations, counter preserved at 7", flush=True)

        migrate("Invalid credentials", short, 1, db_password=wrong)
        docker("stop", db)
        migrate("Unavailable MySQL", short, 1)
        migrate("MySQL returns during retries", manifests, 0, restart=True)

        # Simulate a partially applied migration on the disposable database only.
        sql("UPDATE migrations SET migration='simulated_drift' WHERE migration LIKE '%create_counters_table'")
        failed = migrate("Existing table conflict", manifests, 1)
        if "already exists" not in failed or sql("SELECT SUM(count) FROM counters") != "7":
            raise RuntimeError("Expected the existing counters table to survive the conflict")
        print("SQL failure propagated, existing counter preserved", flush=True)
    finally:
        docker("rm", "-fv", db, check=False)
        docker("network", "rm", network)


if __name__ == "__main__":
    main()
