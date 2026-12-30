# Cloud migration

Dhruva is being prepared for a multi-user Google Cloud deployment. The local application remains available while the hosted execution path is developed and tested.

## Target architecture

```mermaid
flowchart LR
  Browser[Customer browser] --> Web[Cloud Run web service]
  Web --> DB[(Cloud SQL PostgreSQL)]
  Worker[Dedicated browser worker] --> DB
  Worker --> Boards[Employer application forms]
  Worker --> Gemini[Gemini API]
  Secrets[Secret Manager] --> Web
  Secrets --> Worker
  Monitoring[Cloud Monitoring] --> Owner[Owner alerts]
```

## Implemented in this milestone

- The hosted web container runs as an unprivileged account and requires persistent database configuration.
- Hosted application identifiers contain the customer identity as well as the posting URL. Existing local identifiers are preserved.
- A database-backed queue persists application ownership, claim state, lease ownership and outcome.
- A partial unique index prevents two active cloud applications for the same account.
- An expired worker lease changes to review-required instead of automatically retrying a potentially submitted form.
- Hosted progress reads are account-scoped. The legacy local worker cannot be started from the hosted web service.

## Browser worker milestone

- `Dockerfile.worker` packages Chromium and the application worker separately from the web service.
- Every claimed application receives a fresh browser process and temporary directory. Each account has at most one active application.
- Progress, missing answers, verification requests and continuation commands are persisted in the database. Expired leases require review before retrying.
- The worker checks employer rules and customer authorization before submitting, and requires confirmation before recording a successful application.
- Local synthetic browser fixtures exercised submission, missing-answer continuation, email verification and cross-account command rejection.

## Remaining migration milestones

1. Build and validate both container images in staging. Exercise PostgreSQL claims concurrently, worker restarts, cancellation, account deletion and read-only compatibility with supported employer forms.
2. Configure isolated service identities, network egress restrictions and secrets. Provision Cloud SQL, web hosting and persistent worker capacity.
3. Configure the custom domain, HTTPS, visitor analytics, error and downtime alerts, and a private administration interface.

Hosted execution is gated by `DHRUVA_CLOUD_WORKER_ENABLED=1` and `DHRUVA_CLOUD_ALLOW_SUBMIT=1`. Keep submission disabled until staging verification is complete. Employer restrictions, human verification challenges and unsupported attachments can require the customer to use the employer form. Live browser sessions cannot be recovered after a worker restart. Application state and documents remain in persistent storage for review.

## References

- [Cloud Run runtime contract](https://docs.cloud.google.com/run/docs/container-contract)
- [Cloud Run security and storage](https://docs.cloud.google.com/run/docs/securing/security)
- [Secret Manager integration](https://docs.cloud.google.com/run/docs/configuring/services/secrets)

## Staging verification

The `Dhruva Staging` Google Cloud project is a separate environment. Billing must be reviewed and activated by the owner before creating billable resources. Keep the staging web service authenticated with Cloud Run IAM and use synthetic accounts. The production database should be a separate instance or database with separate credentials.

Local verification uses PostgreSQL 16 and the `linux/amd64` images, matching the Cloud Run target architecture. To reproduce queue concurrency tests, set `DHRUVA_STAGING_DATABASE_URL` to a disposable empty PostgreSQL database and run `python tests/cloud_queue_staging.py`. The test exercises competing claims, serial execution, account isolation, duplicate command rejection, verification code deletion, expired leases and explicit recovery.

`cloudbuild.yaml` builds the web and worker images with a common immutable build ID. It expects an Artifact Registry repository in the chosen region. The default region is `us-east1`; configure both the registry and Cloud SQL in the same region. Keep API keys and database credentials in Secret Manager. Google sign-in also requires an OAuth client with the hosted redirect URI and a Streamlit authentication secret mounted at `/app/.streamlit/secrets.toml` for the web service.

### Monitoring plan

- Cloud Run request count, latency and server errors provide service-level traffic and reliability metrics.
- Uptime checks should target the hosted health endpoint using the required authentication for staging. Verify the notification channel before launch.
- The worker emits structured `worker_heartbeat`, `worker_leases_expired`, and `worker_slot_stopped` events. Configure a log-based heartbeat metric and an absence alert, plus an alert for abnormal lease expiry and stopped slots.
- Start with a small worker pool and explicit instance limits on the web service. Review database capacity and cost alerts before enabling customers.
- Use aggregate, privacy-conscious visitor analytics. Request counts alone do not measure unique people. The owner dashboard and visitor analytics remain separate launch tasks.

References: [Cloud Run worker pools](https://docs.cloud.google.com/run/docs/deploy-worker-pools), [Cloud Run monitoring](https://docs.cloud.google.com/run/docs/monitoring), [Cloud Build deployment](https://docs.cloud.google.com/run/docs/manually-set-up-continuous-deployment).
