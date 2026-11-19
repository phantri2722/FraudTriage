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
python3 deploy/init_vm_env.py
hostname="fraudtriage.34.124.164.201.sslip.io"
bucket="fraudtriage-886585826488-ml"
model_path="runs/$model_release_id/model.joblib"
mkdir -p artifacts
backup="artifacts/rollback-$(date +%Y%m%d%H%M%S)"
mkdir -p "$backup"
chmod 700 "$backup"
for file in .release.env .provider.env artifacts/model.joblib artifacts/model.joblib.sha256; do
    if [[ -f "$file" ]]; then cp "$file" "$backup/$(basename "$file")"; fi
done
if [[ -f .release.env ]]; then
    docker compose --env-file .env --env-file .provider.env --env-file .release.env \
        -f compose.yaml -f deploy/compose.gcp.yaml \
        exec -T postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -U admin -d fraudtriage -Fc' \
        > "$backup/fraudtriage.dump"
fi
rollback() {
    echo 'Release failed; restoring previous image and model files' >&2
    for file in .release.env .provider.env artifacts/model.joblib artifacts/model.joblib.sha256; do
        if [[ -f "$backup/$(basename "$file")" ]]; then
            cp "$backup/$(basename "$file")" "$file"
        fi
    done
    if [[ -f .release.env ]]; then
        local services=(postgres rabbitmq setup ingestion-api scoring-worker case-service dashboard caddy)
        if grep -Eq '^LLM_MODEL=gemini-' .release.env; then
            services+=(indexer copilot-worker)
        else
            docker compose --env-file .env --env-file .provider.env --env-file .release.env \
                -f compose.yaml -f deploy/compose.gcp.yaml stop copilot-worker || true
        fi
        docker compose --env-file .env --env-file .provider.env --env-file .release.env \
            -f compose.yaml -f deploy/compose.gcp.yaml up -d --no-build \
            "${services[@]}" || true
    fi
}
on_exit() {
    local status=$?
    if (( status != 0 )); then
        echo "Release failed with exit code $status; collecting diagnostics before rollback" >&2
        if declare -p compose >/dev/null 2>&1; then
            "${compose[@]}" ps -a >&2 || true
            "${compose[@]}" logs --no-color --tail=100 \
                setup indexer ingestion-api scoring-worker case-service copilot-worker dashboard caddy >&2 || true
        fi
        rollback
    fi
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
# Vertex AI uses the VM service account; no provider API key is loaded.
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
mv artifacts/model.joblib.next artifacts/model.joblib
mv artifacts/model.joblib.sha256.next artifacts/model.joblib.sha256
cat > .release.env <<EOF
GOOGLE_CLOUD_PROJECT=fraudtriage
GOOGLE_CLOUD_LOCATION=global
VERTEX_ENABLED=true
LLM_MODEL=gemini-3.5-flash-lite
EMBEDDING_MODEL=gemini-embedding-2
PLAYBOOK_VERSION=demo-v3
APP_IMAGE=$app_image
DASHBOARD_IMAGE=$dashboard_image
MODEL_RELEASE_ID=$model_release_id
PUBLIC_HOSTNAME=$hostname
PROXY_SHARED_SECRET=$proxy_secret
EOF
chmod 600 .release.env
compose=(docker compose --env-file .env --env-file .provider.env --env-file .release.env \
    -f compose.yaml -f deploy/compose.gcp.yaml)
services=(postgres rabbitmq setup ingestion-api scoring-worker case-service dashboard caddy)
if [[ "${VERTEX_ENABLED:-true}" == "true" ]]; then
    services+=(indexer copilot-worker)
else
    "${compose[@]}" stop copilot-worker || true
fi
"${compose[@]}" pull "${services[@]}"
"${compose[@]}" up -d --no-build --wait "${services[@]}"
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
printf '%s\n' "$release_id" > .release-id
echo "Release $release_id is healthy behind Firebase Hosting"
