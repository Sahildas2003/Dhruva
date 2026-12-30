# Cloud migration

Dhruva is being prepared for a multi-user Google Cloud deployment. The local application remains available while the hosted execution path is developed and tested.

## Target architecture

```mermaid
flowchart LR
  Browser[Customer browser] --> Web[Cloud Run web service]
  Web --> DB[(Cloud SQL PostgreSQL)]
  Worker[Cloud worker - future] --> DB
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

## Next migration milestones

1. Implement a dedicated headless browser worker with isolated browser contexts, durable per-account documents and authenticated continuation for missing answers.
2. Connect manual batches and scheduled runs to the durable queue, including job cancellation, lease renewal, verification-code recovery and confirmed submission harvesting.
3. Test worker restart, concurrent users, interrupted submissions, employer rules and data deletion using isolated synthetic accounts and forms.
4. Create a Google Cloud project and provision Cloud SQL, Secret Manager and a Cloud Run web service plus the worker. Set restrictive service identities and deployment resource limits.
5. Configure the custom domain, HTTPS, visitor analytics, error and downtime alerts, and a private administration interface.

The public web deployment must not advertise hosted automatic submission until milestone 3 has passed. Cloud Run local filesystem state disappears on instance shutdown, so job queues and application records belong in persistent storage.

## References

- [Cloud Run runtime contract](https://docs.cloud.google.com/run/docs/container-contract)
- [Cloud Run security and storage](https://docs.cloud.google.com/run/docs/securing/security)
- [Secret Manager integration](https://docs.cloud.google.com/run/docs/configuring/services/secrets)
