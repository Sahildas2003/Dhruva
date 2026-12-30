# Dhruva

**Your guiding star for the job hunt.** Dhruva finds real open jobs, ranks jobs by skills and experience, and prepares a resume, a cover letter and an email for each one.

Built by [Sahil Das](https://www.linkedin.com/in/sahil-das-11a43023b), machine learning M.S. graduate at Stevens Institute of Technology.

## What it does

- **Reads your resume** (PDF, Word, TXT, Markdown or RTF) and builds a profile you can edit.
- **ATS check:** 100 points in plain code, with a list of what to fix. It is Dhruva's own estimate, not a company's score.
- **Live jobs** from the public job boards of more than 250 tech companies (Greenhouse, Lever and Ashby).
- **Match score** from a skills dictionary, not from AI. The same resume and job always give the same score.
- **Auto Apply (on your own computer):** search with filters, days since posted and a match score, then fills in Greenhouse, Lever and Ashby forms in the background with your saved answers. It asks you when a company wants something new, and it leaves robot checks and emailed codes to you. Needs `pip install playwright` and Google Chrome.
- **Apply together:** pick up to 30 jobs and process them sequentially.
- **Tracker:** date, salary, status, recruiter email, notes and the job description for every application.

## How it stays honest

Google Gemini only rewrites wording. After every answer, code checks for new skills, new numbers and buzzwords. If something was added, Gemini gets one more try, and any problem that is left is shown to you. Email addresses and phone numbers are masked in resume prompts.

## Built with

Python, Streamlit, Google Gemini API, Google sign-in (OpenID Connect), PostgreSQL online and SQLite on a laptop.

## Run it on your computer

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Make a file named `.env` with your own key:

```
GEMINI_API_KEY=your-key
```

Google sign-in needs `.streamlit/secrets.toml` (see the [Streamlit guide](https://docs.streamlit.io/develop/tutorials/authentication/google)). To use an online database, also set `DATABASE_URL`. Never upload either file.

## Files

| File | Job |
|---|---|
| `app.py` | Opens the pages and the menu |
| `account.py`, `db.py` | Accounts, saved data, daily AI limit |
| `resume_reader.py`, `resume_parts.py` | Read a resume and cut it into parts |
| `ats.py` | The ATS check |
| `companies.py`, `job_search.py`, `job_index.py` | The companies and their open jobs |
| `skills.py`, `roles.py`, `levels.py` | Skills, roles and experience matching |
| `tailor.py` | Everything that talks to Gemini, and the honesty check |
| `find.py` | Search, filters and match for Auto Apply |
| `mailer.py` | Emails you when an application is sent (needs `MAIL_USER` and `MAIL_PASSWORD` in `.env`) |
| `sender.py`, `form_filler.py`, `form_answers.py` | Fill in company forms |
| `kit.py` | One application: documents, status, notes |
| `views/` | One file for each page |

## Architecture and workflow

```mermaid
flowchart LR
  A[Resume upload and profile] --> B[Job board discovery]
  B --> C[Skills and experience ranking]
  C --> D[Sequential application queue]
  D --> E[Gemini tailored resume and cover letter]
  E --> F[Playwright form helper]
  F --> G{Needs applicant input?}
  G -->|Yes| H[In-app notification and question review]
  H --> F
  G -->|Submission confirmed| I[Tracker and document archive]
  J[Daily schedule and timezone] --> D
```

### Application workflow

Choose individual jobs or a batch of up to 30, or configure a daily schedule of up to 50 suitable jobs. Dhruva prioritizes matches and processes applications sequentially. Each application receives its own tailored documents. The assistant waits for required answers or verification codes, preserves employer restrictions on AI assistance, and provides direct links for manual applications. A submission is recorded as sent when the employer confirms it.

### Implementation map

| Module | Responsibility |
|---|---|
| `scheduler.py` | Persistent schedules, daily claims, duplicate prevention and sequential dispatch |
| `application_ui.py` | Application activity dashboard and animated status cards |
| `schedule_ui.py` | Scheduling interface and visual timeline |
| `orbit_ui.py`, `theme.py`, `night.py` | Shared visual identity, animation, and cosmic artwork |
| `views/notifications.py` | Clickable pending application notifications |
| `views/apply.py` | Job search, sequential queue, and single-question review |
| `views/schedule.py` | AM/PM schedule configuration and suitability preview |
| `views/files.py` | Job-specific document archive |
| `views/recruiters.py`, `mailer.py` | Recruiter communication and application notifications |

### Configuration

Copy `.env.example` to `.env` and supply your own Gemini credentials. Use Google Chrome and install Playwright with `pip install playwright` for the local form helper. Keep the Mac awake and connected for scheduled sending. The local runner keeps going with the browser closed. The hosted web app requires persistent PostgreSQL storage; remote form automation and always-on scheduling require additional infrastructure.

### Visual assets

The `assets/` directory contains the Dhruva brand, night sky artwork, page-specific astronomical illustrations, and author portrait. Interface animations reside in the page modules and shared UI modules. Personal resumes, session tokens, credentials, local databases and application records are excluded from source control.

## Development history

Dhruva evolved through several stages of implementation and testing.

1. **Resume intelligence:** parsing, profile editing, skill recognition, ATS estimates and experience-based role recommendations.
2. **Job discovery:** live career-board integration, location and workplace filters, fresh-job indicators and duplicate-posting recognition.
3. **Application automation:** Playwright background forms, personalized Gemini documents, employer-rule checks, verification codes and bounded answer generation.
4. **Scheduled applications:** persistent daily schedules, time-zone-aware windows, a sequential queue and application-state recovery.
5. **Application review:** clickable notifications, one-question-at-a-time input, explicit manual application links and per-job document history.
6. **Interface design:** Streamlit layouts, custom astronomical assets, responsive status dashboards, animated progress and reduced-motion support.

The public repository captures the assembled working project. Live application data and earlier private experiments remain local.

## Verification

The development workflow included Python syntax checks, simulated scheduler runs, duplicate-prevention checks, form-answer character-limit tests and Safari interface checks. Production submission depends on the employer's form, account permissions and confirmation response.
