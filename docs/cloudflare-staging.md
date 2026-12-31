# Dhruva on Cloudflare

Cloudflare is the proposed hosting provider for the student-budget staging environment. The existing Linux web container runs behind a Cloudflare Worker and Durable Object. The local Cloudflare emulator successfully built the container, rejected unauthorized requests, served the authenticated Streamlit health endpoint, and opened the browser's Streamlit WebSocket.

```mermaid
flowchart LR
  Owner[Staging owner] --> Edge[Cloudflare Worker]
  Edge --> Web[On-demand Streamlit container]
  Web --> DB[(Hosted PostgreSQL)]
  Web --> Gemini[Gemini API]
  Edge --> Logs[Cloudflare observability]
```

## Cost-conscious configuration

- Workers Paid has a $5/month base charge and included container usage. Additional container memory, CPU, storage, network, and Worker usage can increase the bill.
- The staging web container starts on authenticated requests only, uses the basic 1 GiB instance, and sets a two-minute inactivity timeout. An open WebSocket can keep a session running.
- For a small private staging workload, 60 total active web-container hours per month at the documented rates would add about $0.96 above the $5 base if the container used its full CPU allocation throughout. This is an illustration for memory, CPU and disk only, with the included monthly allowances applied once. Domain, database, Gemini and other usage are separate.
- Neon Free is a candidate hosted PostgreSQL database with automatic suspension when idle. Its free allowances include 100 CU-hours and 1 GB storage per project. Supabase Free is another option with 500 MB database capacity and inactivity pausing. Choose one and configure TLS before connecting.
- Continuous browser processing can materially increase costs. The background worker requires a separate Cloudflare scheduling and shutdown lifecycle test before enabling it. At 4 GiB, simply running a container 24 hours a day can exceed $25/month in memory charges alone. Do not configure a continuous worker as the initial low-budget deployment.

## Local validation

1. Install dependencies with `npm ci` and run `npm run cf:test`.
2. Run `npm run cf:check` with Docker running to validate the Wrangler configuration and build the image without deploying.
3. Copy `.dev.vars.example` to `.dev.vars`, set a disposable PostgreSQL URL and a random staging password, and run `npm run cf:dev`. Never put these values into Git.
4. Visit `http://localhost:18787` and authenticate as `staging` with the configured password. Use only synthetic accounts and documents during staging.

## Live staging setup

1. The owner reviews Cloudflare Workers Paid checkout and explicitly activates the plan.
2. Create an external PostgreSQL staging database and obtain its TLS connection string. Create an independent random ASCII staging password with at least 24 characters.
3. Configure Worker secrets through the Cloudflare dashboard or Wrangler without printing their values: `DATABASE_URL`, `STAGING_PASSWORD`, and optionally `GEMINI_API_KEY`. The owner enters the API key privately.
4. Authenticate Wrangler and deploy the staging Worker. The staging gate fails closed when its database URL or password is missing. Unauthenticated requests cannot launch the web container. Cloudflare Access is the intended longer-term owner-access mechanism.
5. Verify login, WebSockets, database access, idle shutdown, billing telemetry and failure handling against the real Cloudflare environment. Configure alerting and domain DNS after successful staging.

The Cloudflare configuration deliberately disables employer submissions and scheduling during web staging. A production-ready background worker still needs bounded execution and durable scheduling on Cloudflare, external connectivity checks and a validated monthly cost model. Keep customer records separate from test data. The Google Cloud configuration is preserved as another deployment option.

## References

- [Container pricing](https://developers.cloudflare.com/containers/platform/pricing/)
- [WebSocket forwarding](https://developers.cloudflare.com/containers/examples/websocket/)
- [Scheduled containers](https://developers.cloudflare.com/containers/examples/cron/)
- [Neon plans](https://neon.com/docs/introduction/plans)
- [Supabase pricing](https://supabase.com/pricing)

## Hosted staging verification

The private staging web application has been deployed to Cloudflare and connected to a dedicated Neon PostgreSQL database through encrypted Worker secrets. The hosted health endpoint returned HTTP 200 with valid staging credentials and rejected unauthenticated requests. An origin-checked WebSocket proxy preserves the external site's browser-origin security and forwards Streamlit requests to the internal container. The live browser rendered the original Dhruva interface, created a synthetic account, opened onboarding, displayed the signed-in navigation, and removed the synthetic account through the account settings.

`PUBLIC_HOST` identifies the public staging hostname in `wrangler.jsonc`. Set this to the exact intended hostname for another deployment. The hosted AI features require the owner's `GEMINI_API_KEY` Worker secret. The background browser worker, scheduled applications, Google OAuth, recruiter email sending, alerts and public production launch still require separate hosted validation. Only the web container is currently deployed.

## Additional staging checks

A live, owner-authenticated diagnostic verified the Cloudflare container's PostgreSQL query and a small Gemini request; both succeeded, and Gemini returned HTTP 200 with a candidate response. The temporary diagnostic was removed immediately after testing. The private staging endpoint also sends `X-Robots-Tag: noindex, nofollow` to discourage search indexing while access is restricted.

The reproducible `tests/cloud_worker_staging.py` smoke test uses the real Linux Chromium worker and disposable PostgreSQL, but intercepts every browser request with a synthetic employer form. It checks schedule-window authorization, job-specific artifacts, form character limits, owner-only continuation, email-code entry and confirmed submission. Live employer automation remains disabled until the Cloudflare worker lifecycle, resource budget and supported employer form compatibility pass staging.

A subsequent live browser smoke test uploaded a synthetic resume, displayed a Gemini-generated resume improvement, and opened Resume Builder, Job Tracker, My Files, Cover Letter, Auto Apply, Scheduled Apply, Recruiter Email Agent and Job Optimizer without a rendered Streamlit exception. The synthetic account was deleted afterward. This verifies page rendering and the AI improvement path; it does not establish live employer submission, recruiter delivery or scheduled worker execution in Cloudflare.
