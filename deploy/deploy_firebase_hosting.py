"""Deploy the built dashboard to Firebase Hosting with the official REST API."""

import argparse
import gzip
import hashlib
import json
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "fraudtriage"
API = "https://firebasehosting.googleapis.com/v1beta1"


def serving_config() -> dict:
    hosting = json.loads((ROOT / "firebase.json").read_text(encoding="utf-8"))["hosting"]
    headers = [
        {
            "glob": rule["source"],
            "headers": {item["key"]: item["value"] for item in rule["headers"]},
        }
        for rule in hosting.get("headers", [])
    ]
    rewrites = []
    for rule in hosting["rewrites"]:
        rewrite = {"glob": rule["source"]}
        if "run" in rule:
            rewrite["run"] = rule["run"]
        else:
            rewrite["path"] = rule["destination"]
        rewrites.append(rewrite)
    return {"headers": headers, "rewrites": rewrites}


def assets() -> tuple[dict[str, str], dict[str, bytes]]:
    public = ROOT / "frontend" / "dist"
    if not (public / "index.html").is_file():
        raise RuntimeError("Build frontend first: npm ci --prefix frontend && npm run build --prefix frontend")
    manifest: dict[str, str] = {}
    compressed: dict[str, bytes] = {}
    for path in sorted(public.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        blob = gzip.compress(path.read_bytes(), mtime=0)
        digest = hashlib.sha256(blob).hexdigest()
        manifest["/" + path.relative_to(public).as_posix()] = digest
        compressed[digest] = blob
    return manifest, compressed


def request(token: str, method: str, url: str, payload: dict | bytes | None = None) -> dict:
    body = None if payload is None else (
        payload if isinstance(payload, bytes) else json.dumps(payload, separators=(",", ":")).encode()
    )
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Goog-User-Project": SITE,
    }
    if body is not None:
        headers["Content-Type"] = (
            "application/octet-stream" if isinstance(payload, bytes) else "application/json"
        )
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")
        raise RuntimeError(f"Hosting API {method} {error.code}: {detail}") from None
    return json.loads(data) if data else {}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = serving_config()
    manifest, compressed = assets()
    if args.dry_run:
        print(json.dumps({"site": SITE, "files": list(manifest), "config": config}, indent=2))
        return

    gcloud = shutil.which("gcloud.cmd") or shutil.which("gcloud")
    if not gcloud:
        raise RuntimeError("gcloud CLI is required")
    token = subprocess.check_output([gcloud, "auth", "print-access-token"], text=True).strip()
    version = request(token, "POST", f"{API}/sites/{SITE}/versions", {"config": config})
    name = version["name"]
    print(f"Created {name}")
    populated = request(token, "POST", f"{API}/{name}:populateFiles", {"files": manifest})
    upload_url = populated["uploadUrl"].rstrip("/")
    for digest in populated.get("uploadRequiredHashes", []):
        if digest not in compressed:
            raise RuntimeError(f"Hosting requested unknown hash {digest}")
        request(token, "POST", f"{upload_url}/{digest}", compressed[digest])
    finalized = request(
        token, "PATCH", f"{API}/{name}?update_mask=status", {"status": "FINALIZED"}
    )
    if finalized.get("status") != "FINALIZED":
        raise RuntimeError("Hosting version did not finalize")
    query = urllib.parse.urlencode({"versionName": name})
    release = request(token, "POST", f"{API}/sites/{SITE}/releases?{query}", {})
    print(f"Published {release['name']} at https://{SITE}.web.app")


if __name__ == "__main__":
    main()
