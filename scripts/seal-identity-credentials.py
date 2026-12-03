import argparse
import base64
import json
from pathlib import Path
import secrets
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cert", required=True, type=Path)
    args = parser.parse_args()
    directory = Path(__file__).resolve().parents[1] / "infra/gitops/identity/manifests"
    output = directory / "identity-credentials.yaml"
    if output.exists():
        sys.exit(f"Le fichier existe déjà : {output}")

    keys = ("postgres-admin-password", "keycloak-db-password", "keycloak-admin-password", "dex-client-secret")
    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "identity-credentials",
            "namespace": "identity",
            "labels": {"app.kubernetes.io/part-of": "identity"},
        },
        "type": "Opaque",
        "data": {
            key: base64.b64encode(secrets.token_urlsafe(36).encode()).decode()
            for key in keys
        },
    }
    sealed = subprocess.run(
        ["kubeseal", "--cert", str(args.cert), "--scope", "strict", "--format", "yaml"],
        input=json.dumps(secret).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    with output.open("xb") as stream:
        stream.write(sealed.stdout)
    print(output)


if __name__ == "__main__":
    main()
