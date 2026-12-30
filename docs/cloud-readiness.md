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
