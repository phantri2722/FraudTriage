# CI/CD troubleshooting

## Indexer exits with Vertex HTTP 403

The release on 2026-11-18 failed because the VM service account
`fraudtriage-vm@fraudtriage.iam.gserviceaccount.com` lacked
`aiplatform.endpoints.predict` in project `fraudtriage`. The final container
startup messages belong to rollback; they do not mean the candidate deployed.

An IAM administrator can grant only the required prediction permission:

```bash
gcloud iam roles create fraudtriageVertexPredictor \
  --project=fraudtriage --title='FraudTriage Vertex Predictor' \
  --permissions=aiplatform.endpoints.predict --stage=GA
gcloud projects add-iam-policy-binding fraudtriage \
  --member=serviceAccount:fraudtriage-vm@fraudtriage.iam.gserviceaccount.com \
  --role=projects/fraudtriage/roles/fraudtriageVertexPredictor \
  --condition=None
```

If that custom role already exists, inspect it before reusing it. The VM already
has the `cloud-platform` OAuth scope. Verify a 768-dimensional embedding using
the VM identity before rerunning the failed deployment. Do not promote the
champion manually; the release workflow updates it after smoke checks succeed.

`vm-deploy.sh` now collects container status and logs before rollback, while the
failed indexer container still exists.

## Brief smoke check compares Gemini against an old model default

The next deployment reached healthy services and completed a Gemini brief, but
`check_briefs.py` compared it against the legacy `gpt-4o-mini` default because
there is no `.env` file inside the image. The checker now prefers process
environment variables and uses the application's configured default. Deployment
runs it in `copilot-worker`, which receives the actual Copilot model settings.
Rollback no longer selects GPT automatically. An older release without explicit
Gemini configuration leaves Copilot stopped while restoring the other services.

## Python checks fail in RAG evaluation tests

Run `uv run --group evaluation pytest -q` so the Ragas adapters are installed.
Chunk review bindings hash UTF-8 dataset bytes with CRLF normalized to LF, matching
Linux and Windows checkouts. Evidence changes still invalidate the binding.
