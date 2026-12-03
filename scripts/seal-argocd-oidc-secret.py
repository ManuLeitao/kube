import argparse
import base64
import json
from pathlib import Path
import secrets
import subprocess


def seal_secret(secret: dict[str, object], cert: Path) -> bytes:
    result = subprocess.run(
        ["kubeseal", "--cert", str(cert), "--scope", "strict", "--format", "yaml"],
        input=json.dumps(secret).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    if result.stdout is None:
        raise RuntimeError("kubeseal did not produce a SealedSecret")
    return result.stdout


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the sealed Dex-Argo CD client secret for both namespaces."
    )
    parser.add_argument("--cert", required=True, type=Path)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    dex_output = root / "infra/gitops/identity/manifests/argocd-dex-client-secret.yaml"
    argocd_output = root / "infra/ansible/roles/argocd/files/argocd-oidc-client-secret.yaml"
    outputs = (dex_output, argocd_output)
    existing = [path for path in outputs if path.exists()]
    if existing:
        parser.error("Refusing to overwrite: " + ", ".join(str(path) for path in existing))
    if not args.cert.is_file():
        parser.error("Sealed Secrets certificate does not exist: " + str(args.cert))

    client_secret = secrets.token_urlsafe(36)
    encoded_secret = base64.b64encode(client_secret.encode()).decode("ascii")
    dex_secret: dict[str, object] = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "argocd-dex-client",
            "namespace": "identity",
            "labels": {"app.kubernetes.io/part-of": "identity"},
        },
        "type": "Opaque",
        "data": {"client-secret": encoded_secret},
    }
    argocd_secret: dict[str, object] = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            "name": "argocd-secret",
            "namespace": "argocd",
            "annotations": {
                "sealedsecrets.bitnami.com/managed": "true",
                "sealedsecrets.bitnami.com/patch": "true",
                "sealedsecrets.bitnami.com/skip-set-owner-references": "true",
            },
        },
        "type": "Opaque",
        "data": {"oidc.dex.clientSecret": encoded_secret},
    }
    sealed_outputs = {
        dex_output: seal_secret(dex_secret, args.cert),
        argocd_output: seal_secret(argocd_secret, args.cert),
    }

    for path, content in sealed_outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(content)
        print(path)


if __name__ == "__main__":
    main()
