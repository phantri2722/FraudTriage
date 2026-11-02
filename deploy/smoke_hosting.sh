#!/usr/bin/env bash
set -euo pipefail

cd /opt/fraudtriage
set -a
source .env
set +a
origin='https://fraudtriage.web.app'
cookies="$(mktemp)"
headers="$(mktemp)"
body="$(mktemp)"
trap 'rm -f "$cookies" "$headers" "$body"' EXIT

login_body="$(python3 -c 'import json,os; print(json.dumps({"username":"analyst","password":os.environ["ANALYST_PASSWORD"]}))')"
login_code="$(printf '%s' "$login_body" | curl -sS -D "$headers" -o "$body" -w '%{http_code}' -c "$cookies" \
    -H "Origin: $origin" -H 'Content-Type: application/json' \
    --data-binary @- "$origin/api/auth/login")"
echo "Login status: $login_code, Set-Cookie headers: $(grep -ic '^set-cookie:' "$headers" || true)"
[[ "$login_code" == 200 ]] || { cat "$body" >&2; exit 1; }
csrf="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["csrf_token"])' "$body")"
[[ -n "$csrf" ]] || { echo 'Login did not return a CSRF token' >&2; exit 1; }

me_code="$(curl -sS -o "$body" -w '%{http_code}' -b "$cookies" "$origin/api/auth/me")"
echo "Authenticated /auth/me status: $me_code"
[[ "$me_code" == 200 ]] || { cat "$body" >&2; exit 1; }
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["role"] == "analyst"' "$body"
curl -fsS -b "$cookies" "$origin/api/cases?page=1&page_size=1" -o "$body"
case_id="$(python3 -c 'import json,sys; data=json.load(open(sys.argv[1])); assert "items" in data; print(data["items"][0]["id"] if data["items"] else "")' "$body")"
if [[ -n "$case_id" ]]; then
    curl -fsS -b "$cookies" "$origin/api/cases/$case_id" -o "$body"
    python3 -c 'import json,sys; assert json.load(open(sys.argv[1]))["id"] == sys.argv[2]' "$body" "$case_id"
fi
logout_code="$(curl -sS -o /dev/null -w '%{http_code}' -b "$cookies" \
    -H "Origin: $origin" -H "X-CSRF-Token: $csrf" \
    -X POST "$origin/api/auth/logout")"
[[ "$logout_code" == 204 ]] || { echo "Logout returned $logout_code" >&2; exit 1; }
echo 'Firebase Hosting login, authenticated case read, and logout passed'
