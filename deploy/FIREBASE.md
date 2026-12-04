# Firebase Hosting front door

The public dashboard lives at `https://fraudtriage.web.app`. Firebase Hosting serves
the Vite build from `frontend/dist` and rewrites `/api/**` to the Cloud Run service
`fraudtriage-api-proxy` in `asia-southeast1`. The proxy forwards requests to the VM
through its existing HTTPS endpoint. PostgreSQL, RabbitMQ, API services, and workers
stay on the VM.

The proxy accepts browser requests from the Firebase origin and translates their
`Origin` header to the VM origin. The VM's Caddy instance serves proxied requests
only when they carry the shared secret header. Ordinary requests to the former
`sslip.io` hostname receive HTTP 410.

Firebase Hosting forwards only the cookie named `__session` to Cloud Run. The
application uses that cookie for its authenticated session. The VM's APIs compare
the request `Origin` with the configured HTTPS `PUBLIC_ORIGIN`, since the request
reaches Uvicorn over an internal HTTP connection.

The shared token is stored in Secret Manager as
`fraudtriage-hosting-proxy-token`. Cloud Run mounts it as an environment variable.
The VM release script reads the same secret using its service account and puts it
in the root-owned `.release.env`. Never commit the token or print it in logs.

On each release, GitHub Actions builds the frontend, updates the VM, and checks
VM health before publishing with `python deploy/deploy_firebase_hosting.py`.
It then runs `deploy/smoke_hosting.sh` from the VM. The publish script uses
the Firebase Hosting REST API and the existing GCP identity, with no service
account key file. The CI service account has the project custom role
`fraudtriageHostingDeployer`, which can update the existing site but cannot create
or delete sites. The Cloud Run proxy is infrastructure and can be redeployed from
`deploy/hosting-proxy` when its source changes.

After deployment, verify the Hosting page, `/api/auth/me` without a session
(expected 401), login, authenticated case operations, Copilot Case Brief, and that
the old hostname returns 410. Keep the current VM and Cloud Run service running
while the dashboard is in use.
