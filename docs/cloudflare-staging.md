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

The Cloudflare configuration disables employer submissions and scheduling during private web staging. The separate production deployment uses a bounded alarm-driven worker. Keep customer records separate from test data. The Google Cloud configuration remains an alternative deployment option.

## References

- [Container pricing](https://developers.cloudflare.com/containers/platform/pricing/)
- [WebSocket forwarding](https://developers.cloudflare.com/containers/examples/websocket/)
- [Scheduled containers](https://developers.cloudflare.com/containers/examples/cron/)
- [Neon plans](https://neon.com/docs/introduction/plans)
- [Supabase pricing](https://supabase.com/pricing)

## Hosted staging verification

The private staging web application has been deployed to Cloudflare and connected to a dedicated Neon PostgreSQL database through encrypted Worker secrets. The hosted health endpoint returned HTTP 200 with valid staging credentials and rejected unauthenticated requests. An origin-checked WebSocket proxy preserves the external site's browser-origin security and forwards Streamlit requests to the internal container. The live browser rendered the original Dhruva interface, created a synthetic account, opened onboarding, displayed the signed-in navigation, and removed the synthetic account through the account settings.

`PUBLIC_HOST` identifies the public staging hostname in `wrangler.jsonc`. Set this to the exact intended hostname for another deployment. The hosted AI features require the owner's `GEMINI_API_KEY` Worker secret. This describes the initial staging deployment. Production Google OAuth, the alarm-driven browser worker and alerts were subsequently configured as documented below.

## Additional staging checks

A live, owner-authenticated diagnostic verified the Cloudflare container's PostgreSQL query and a small Gemini request; both succeeded, and Gemini returned HTTP 200 with a candidate response. The temporary diagnostic was removed immediately after testing. The private staging endpoint also sends `X-Robots-Tag: noindex, nofollow` to discourage search indexing while access is restricted.

The reproducible `tests/cloud_worker_staging.py` smoke test uses the real Linux Chromium worker and disposable PostgreSQL, but intercepts every browser request with a synthetic employer form. It checks schedule-window authorization, job-specific artifacts, form character limits, owner-only continuation, email-code entry and confirmed submission. Live employer automation remains disabled until the Cloudflare worker lifecycle, resource budget and supported employer form compatibility pass staging.

A subsequent live browser smoke test uploaded a synthetic resume, displayed a Gemini-generated resume improvement, and opened Resume Builder, Job Tracker, My Files, Cover Letter, Auto Apply, Scheduled Apply, Recruiter Email Agent and Job Optimizer without a rendered Streamlit exception. The synthetic account was deleted afterward. This verifies page rendering and the AI improvement path; it does not establish live employer submission, recruiter delivery or scheduled worker execution in Cloudflare.


## Public beta deployment

- Landing page: `https://dhruvaapply.com/` (static Worker assets). Application: `https://app.dhruvaapply.com/` (HTTPS and WebSocket proxy to the web container).
- Production and staging use different Neon PostgreSQL databases and separate Durable Object instances. Visitors can sign in with Google or with an email and password. Set the `GOOGLE_ONLY` variable to `1` to hide the password login. Password accounts are not email-verified; password recovery uses email links when the outgoing mail secrets are configured; new accounts and wrong passwords are limited per visitor, and password accounts together may use at most half of the daily AI budget. Google OAuth uses a verified email address; its callback and signed identity cookies retain the public browser origin. The private staging hostname requires an owner-only credential and returns `noindex`.
- The web container sleeps after ten quiet minutes. A page visit during start-up gets a small "waking up" page that opens the app by itself. Sign-in callbacks and data requests wait for the real server.
- One browser run may last up to 12 minutes and works through many applications. A job that needs an answer is saved and the next one starts. Up to three browser containers run when several people apply at once.
- Worker secrets are configured on Cloudflare: `DATABASE_URL`, `PRODUCTION_DATABASE_URL`, `GEMINI_API_KEY`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `STREAMLIT_COOKIE_SECRET`, `STAGING_PASSWORD`, and `WORKER_WAKE_TOKEN`. All values are encrypted in the host and excluded from Git.
- The browser worker starts through a durable alarm after an authenticated server-side wake request. It handles one claim at a time per account, limits live browser waits, resumes approved follow-up work, and shuts down when there is no eligible work. Scheduled windows determine the next wake time; active queue leases prevent concurrent attempts for one account. Failed submissions require review before retrying.
- The hosted web proxy enforces exact browser origins and HTTPS-only cookies. File uploads are limited to 10 MB and hosted resume extraction runs in a separate, time- and memory-bounded process. Access tests cover staging credentials, the private worker wake and normalized dynamic-action rate keys.
- The Cloudflare account has an email monitor for live application 5xx responses and a default usage-budget alert. Zone analytics reports traffic and visits. Google Search Console domain verification, sitemap submission and homepage indexing request are complete; Google determines crawl and search-result timing.

### Verification

The production sign-in journey reached the real onboarding interface using a verified Google account. Staging checks used synthetic accounts and disposable documents. The queue regression tests passed for concurrency, account isolation, atomic schedule updates, application-specific resume and cover-letter artifacts, employer character limits, in-app answers and verification codes. The live Cloudflare lifecycle probe reached a staging PostgreSQL database and a public job-board feed, launched Chromium and destroyed the container afterward. An authenticated production idle wake likewise completed and shut down. Live employer form compatibility varies by ATS and employer rules; no synthetic job application was sent to an actual employer during these checks.

### Dependencies and costs

The Python dependency audit identified a PDF parsing denial-of-service issue, fixed by upgrading `pypdf` to 7.4.2. The audit also identified Pillow CVE-2026-137940. Version 13.0.0 is the latest published release available to this deployment; the affected ImageMath divide/modulo operations are not called by Dhruva. Monitor the upstream advisory for the fixed release. The worker uses non-root containers and restricts browser network requests to supported application hosts. Security is a continuing process.

The $5/month Workers Paid subscription includes an allocation of resources, with usage-based charges beyond the included allocation. The on-demand worker avoids a continuously running browser container. Budget notifications report usage and do not stop billable activity. Recruiter outreach remains a reviewed draft workflow; automatic mailbox status tracking and bulk sending require separate verified per-user email integration.


### Resume and profile checks

The resume reader now preserves embedded PDF and DOCX hyperlink targets, including links displayed only as “LinkedIn” or “GitHub.” Parsing runs in the existing resource-limited process. Older saved profiles need a fresh upload because source files are deleted after parsing.

Education is extracted from the resume's education section, ordered by qualification level, and shown with source text in an editable confirmation form. Confirmed details populate application answers. Unknown details remain empty. Starting an individual profile question continues through the remaining unanswered questions.

Run `python tests/resume_profile.py` for hyperlink, education confirmation and question-flow regression checks. Use disposable accounts and documents for hosted browser checks; do not send synthetic applications to real employers.


### Password recovery email setup

The login page includes **Forgot password?**. Recovery links expire after 20 minutes, are stored only as hashes and can be redeemed once. A new link replaces the previous link. A successful reset revokes every password session for that address and never signs the person in automatically. Reset responses do not disclose whether an address has an account. Google-only accounts continue using Google sign-in.

Configure `MAIL_USER` and `MAIL_PASSWORD` as **Cloudflare Worker secrets** on `dhruva-staging`, not as public variables and never in Git. For Gmail, `MAIL_PASSWORD` must be a dedicated Google app password; do not use the normal Google sign-in password. `MAIL_HOST` defaults to `smtp.gmail.com`. The web container builds reset URLs from the fixed public application address. Restart it by changing `WEB_RELEASE` after setting the mail secrets. Sending stays visibly unavailable until both secrets are present. Verify real inbox delivery after setup.

Run `python tests/password_recovery.py` for token expiry/reuse, concurrent redemption, session revocation, rate limits, failed delivery and matching-password screen checks. Recovery errors log only event names, never reset tokens or recipient addresses.
