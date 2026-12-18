"""Create one strict-scope SealedSecret without writing the plaintext Secret."""

import argparse
import base64
import getpass
import json
from pathlib import Path
import secrets
import subprocess
import warnings

import yaml

NAMESPACE = "projet-kube"
OUTPUT = Path(__file__).resolve().parents[1] / "app/gitops/app/manifests"


def encode(value: str) -> str:
    return base64.b64encode(value.encode()).decode("ascii")


def registry_config(username: str) -> str:
    # Refuse the getpass fallback to echoed input on a non-interactive terminal.
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        token = getpass.getpass("Jeton GHCR de lecture (read:packages) : ").strip()
    if not token:
        raise SystemExit("Jeton vide.")
    auth = encode(f"{username}:{token}")
    return json.dumps({"auths": {"ghcr.io": {"auth": auth}}})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cert", type=Path, required=True, help="Certificat public du contrôleur")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--app-key", action="store_true", help="Générer une clé Laravel")
    target.add_argument("--ghcr-user", help="Utilisateur du jeton de lecture GHCR")
    args = parser.parse_args()
    if not args.cert.is_file():
        parser.error("Certificat public introuvable.")
    name = "laravel-app" if args.app_key else "ghcr-pull-secret"
    output = OUTPUT / f"{name}.yaml"
    if output.exists():
        parser.error(f"Refus de remplacer {output}. Prévoir une rotation explicite.")
    if args.app_key:
        kind, field = "Opaque", "APP_KEY"
        value = "base64:" + base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    else:
        if not args.ghcr_user.strip() or ":" in args.ghcr_user:
            parser.error("Utilisateur GHCR invalide.")
        kind, field = "kubernetes.io/dockerconfigjson", ".dockerconfigjson"
        value = registry_config(args.ghcr_user.strip())

    secret = {
        "apiVersion": "v1",
        "kind": "Secret",
        "type": kind,
        "metadata": {
            "name": name,
            "namespace": NAMESPACE,
            "labels": {"app.kubernetes.io/name": "laravel", "app.kubernetes.io/part-of": "kube"},
        },
        "data": {field: encode(value)},
    }
    result = subprocess.run(
        ["kubeseal", "--cert", str(args.cert), "--scope", "strict", "--format", "yaml"],
        input=json.dumps(secret).encode(), stdout=subprocess.PIPE, check=True,
    )
    sealed = yaml.safe_load(result.stdout)
    if sealed.get("kind") != "SealedSecret" or set(sealed["spec"]["encryptedData"]) != {field}:
        raise SystemExit("Sortie kubeseal inattendue.")
    sealed["metadata"]["labels"] = secret["metadata"]["labels"]
    sealed["metadata"]["annotations"] = {"argocd.argoproj.io/sync-wave": "-2"}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(yaml.safe_dump(sealed, sort_keys=False, explicit_start=True).encode())
    print(output)


if __name__ == "__main__":
    main()
