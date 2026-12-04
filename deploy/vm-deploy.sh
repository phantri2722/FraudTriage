#!/usr/bin/env bash
set -euo pipefail

# Invoked as root on the dedicated VM after the release bundle is copied there.
release_id="${1:?full Git SHA required}"
app_image="${2:?app image digest required}"
dashboard_image="${3:?dashboard image digest required}"
model_release_id="${4:-$release_id}"
[[ "$release_id" =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid release ID' >&2; exit 2; }
[[ "$model_release_id" =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid model release ID' >&2; exit 2; }
[[ "$app_image" == *@sha256:* && "$dashboard_image" == *@sha256:* ]] || {
    echo 'Both images must be pinned by digest' >&2; exit 2;
}
cd /opt/fraudtriage
hostname="fraudtriage.34.124.164.201.sslip.io"
bucket="fraudtriage-886585826488-ml"
model_path="runs/$model_release_id/model.joblib"
check_disk_space() {
    local min_mib="$1" min_inodes="$2" path available_mib available_inodes
    shift 2
    for path in "$@"; do
        available_mib="$(df --output=avail -BM "$path" | awk 'NR == 2 { sub(/M$/, "", $1); print $1 }')"
        available_inodes="$(df --output=iavail "$path" | awk 'NR == 2 { print $1 }')"
        if ! [[ "$available_mib" =~ ^[0-9]+$ && "$available_inodes" =~ ^[0-9]+$ ]] ||
            (( available_mib < min_mib || available_inodes < min_inodes )); then
            echo "Insufficient deploy disk capacity at $path. Need ${min_mib} MiB and $min_inodes free inodes." >&2
            df -h "$path" >&2
            df -i "$path" >&2
            return 1
        fi
    done
}
docker_root="$(docker info --format '{{.DockerRootDir}}')"
disk_paths=(. "$docker_root")
if [[ -d /var/lib/containerd ]]; then disk_paths+=(/var/lib/containerd); fi
if [[ -d artifacts ]]; then disk_paths+=(artifacts); fi
# Keep room for unpacking images, staging the model and writing a rollback backup.
check_disk_space 3072 20000 "${disk_paths[@]}"
python3 deploy/init_vm_env.py
mkdir -p artifacts
release_env_next="$(mktemp .release.env.XXXXXX)"
rollback_required=false
rollback() {
    echo 'Release failed; restoring previous image and model files' >&2
    local file saved failed=false
    if [[ ! -f "$backup/.release.env" && -f .release.env ]]; then
        # The first deployment has no previous Compose configuration to restart.
        "${compose[@]}" stop "${services[@]}" || failed=true
    fi
    for file in .release.env artifacts/model.joblib artifacts/model.joblib.sha256; do
        saved="$backup/$(basename "$file")"
        if [[ -f "$saved" ]]; then
            mv -f -- "$saved" "$file" || failed=true
        else
            rm -f -- "$file" || failed=true
        fi
    done
    [[ "$failed" == false ]] || return 1
    if [[ -f .release.env ]]; then
        local previous_services=(postgres rabbitmq setup ingestion-api scoring-worker case-service dashboard caddy)
        if grep -Eq '^LLM_MODEL=gemini-' .release.env; then
            previous_services+=(indexer copilot-worker)
        else
            docker compose --env-file .env --env-file .provider.env --env-file .release.env \
                -f compose.yaml -f deploy/compose.gcp.yaml stop copilot-worker || true
        fi
        docker compose --env-file .env --env-file .provider.env --env-file .release.env \
            -f compose.yaml -f deploy/compose.gcp.yaml up -d --no-build --pull never --wait \
            "${previous_services[@]}"
    fi
}
on_exit() {
    local status=$?
    if (( status != 0 )) && [[ "$rollback_required" == true ]]; then
        echo "Release failed with exit code $status; collecting diagnostics before rollback" >&2
        if declare -p compose >/dev/null 2>&1; then
            "${compose[@]}" ps -a >&2 || true
            "${compose[@]}" logs --no-color --tail=100 \
                setup indexer ingestion-api scoring-worker case-service copilot-worker dashboard caddy >&2 || true
        fi
        rollback || echo "Rollback incomplete. Check VM state and backup at $backup." >&2
    fi
    rm -f -- "$release_env_next" .release-id.next artifacts/model.joblib.next artifacts/model.joblib.sha256.next ||
        echo 'Could not remove staged release files' >&2
    return "$status"
}
trap on_exit EXIT
metadata='http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token'
token="$(curl -fsS -H 'Metadata-Flavor: Google' "$metadata" | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')"
proxy_secret="$(curl -fsS -H "Authorization: Bearer $token" \
    'https://secretmanager.googleapis.com/v1/projects/fraudtriage/secrets/fraudtriage-hosting-proxy-token/versions/latest:access' \
    | python3 -c 'import base64,json,sys; print(base64.b64decode(json.load(sys.stdin)["payload"]["data"]).decode())')"
[[ "$proxy_secret" =~ ^[0-9a-f]{64}$ ]] || { echo 'Invalid Hosting proxy token' >&2; exit 1; }
printf '%s' "$token" | docker login -u oauth2accesstoken --password-stdin \
    asia-southeast1-docker.pkg.dev >/dev/null
cat > "$release_env_next" <<EOF
GOOGLE_CLOUD_PROJECT=fraudtriage
GOOGLE_CLOUD_LOCATION=global
VERTEX_ENABLED=true
LLM_MODEL=gemini-3.1-flash-lite
EMBEDDING_MODEL=gemini-embedding-2
PLAYBOOK_VERSION=demo-v3
APP_IMAGE=$app_image
DASHBOARD_IMAGE=$dashboard_image
MODEL_RELEASE_ID=$model_release_id
PUBLIC_HOSTNAME=$hostname
PROXY_SHARED_SECRET=$proxy_secret
EOF
compose=(docker compose --env-file .env --env-file .provider.env)
compose_files=(-f compose.yaml -f deploy/compose.gcp.yaml)
services=(postgres rabbitmq setup ingestion-api scoring-worker case-service dashboard caddy)
if [[ "${VERTEX_ENABLED:-true}" == "true" ]]; then
    services+=(indexer copilot-worker)
fi
"${compose[@]}" --env-file "$release_env_next" "${compose_files[@]}" pull "${services[@]}"

download() {
    local object="$1" destination="$2"
    curl -fsS -H "Authorization: Bearer $token" \
        "https://storage.googleapis.com/$bucket/$object" -o "$destination"
}
download "$model_path" artifacts/model.joblib.next
download "$model_path.sha256" artifacts/model.joblib.sha256.next
expected="$(tr -d '\r\n' < artifacts/model.joblib.sha256.next)"
actual="$(sha256sum artifacts/model.joblib.next | cut -d ' ' -f1)"
[[ "$expected" == "$actual" ]] || { echo 'Model checksum mismatch' >&2; exit 1; }

backup="$(mktemp -d "artifacts/rollback-$(date +%Y%m%d%H%M%S)-XXXXXX")"
for file in .release.env .provider.env artifacts/model.joblib artifacts/model.joblib.sha256; do
    if [[ -f "$file" ]]; then cp "$file" "$backup/$(basename "$file")"; fi
done
compose+=(--env-file .release.env "${compose_files[@]}")
if [[ -f .release.env ]]; then
    "${compose[@]}" exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U admin -d fraudtriage -Fc' \
        > "$backup/fraudtriage.dump"
fi
# Leave working space for startup after the images, model and backup are on disk.
check_disk_space 512 1000 "${disk_paths[@]}"
rollback_required=true
mv artifacts/model.joblib.next artifacts/model.joblib
mv artifacts/model.joblib.sha256.next artifacts/model.joblib.sha256
mv "$release_env_next" .release.env
if [[ "${VERTEX_ENABLED:-true}" != "true" ]]; then
    "${compose[@]}" stop copilot-worker || true
fi
"${compose[@]}" up -d --no-build --pull never --wait "${services[@]}"
smoke_output="$("${compose[@]}" exec -T ingestion-api python scripts/smoke.py)"
printf '%s\n' "$smoke_output"
if [[ "${VERTEX_ENABLED:-true}" == "true" ]]; then
    smoke_id="$(printf '%s' "$smoke_output" | python3 -c 'import json,sys; print(json.load(sys.stdin)["transaction_id"])')"
    "${compose[@]}" exec -T -e COPILOT_CASE_ID="$smoke_id" \
        -e COPILOT_CASE_URL=http://case-service:8000 \
        -e COPILOT_REPORT_PATH=/tmp/copilot_validation.json \
        copilot-worker python scripts/check_briefs.py
fi
https_ready=false
for attempt in {1..12}; do
    if [[ "$(curl -fsS -H "X-FraudTriage-Proxy: $proxy_secret" \
        --connect-timeout 5 --max-time 10 "https://$hostname/healthz" 2>/dev/null)" == ok ]]; then
        https_ready=true
        break
    fi
    echo "Waiting for HTTPS certificate and health check ($attempt/12)" >&2
    sleep 10
done
[[ "$https_ready" == true ]] || { echo 'HTTPS health check failed' >&2; exit 1; }
printf '%s\n' "$release_id" > .release-id.next
mv .release-id.next .release-id
rollback_required=false
echo "VM release $release_id is healthy"
