<div align="center">
  <img src="assets/cosmos-schedule.jpg" alt="Dhruva — sunrise over Earth from orbit" width="100%">
  <img src="assets/logo.svg" alt="Dhruva logo" width="82">
  <h1>Dhruva</h1>
  <p><strong>Your guiding star for the job hunt.</strong></p>
  <p><a href="https://dhruvaapply.com/"><strong>Visit the public beta</strong></a> · <a href="https://app.dhruvaapply.com/sign_in">Sign in</a></p>
  <p>Discover opportunities, tailor your application, and let Dhruva take care of the workflow — one job at a time.</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&amp;logo=streamlit&amp;logoColor=white" alt="Streamlit">
    <img src="https://img.shields.io/badge/Gemini-4B6BFB?style=flat-square&amp;logo=googlegemini&amp;logoColor=white" alt="Gemini">
    <img src="https://img.shields.io/badge/Playwright-2EAD33?style=flat-square&amp;logo=playwright&amp;logoColor=white" alt="Playwright">
    <img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&amp;logo=postgresql&amp;logoColor=white" alt="PostgreSQL">
  </p>
  <p><a href="#the-experience">Explore the experience</a> · <a href="#architecture">Architecture</a> · <a href="#quick-start">Quick start</a> · <a href="#development-journey">Development journey</a></p>
  <p>Created by <a href="https://github.com/Sahildas2003">Sahil Das</a> · M.S. Machine Learning, Stevens Institute of Technology</p>
</div>

---

## The problem

Job searching is a repetitive workflow. Every employer has a different application form, different requirements and a different job description. Candidates spend time searching, adapting documents, answering similar questions and keeping track of their progress.

Dhruva brings those activities together in a single Python application. It combines deterministic resume matching, AI-assisted writing, scheduled background automation and a human review workflow when an employer requires applicant input.

## The experience

<table>
<tr>
<td width="50%"><img src="assets/cosmos-jobs.jpg" alt="Jobs page artwork" width="100%"><h3>Discover the right opportunities</h3><p>Search live openings across Greenhouse, Lever and Ashby job boards. Filter by role, US states, workplace and posting date. Fresh openings stand out.</p></td>
<td width="50%"><img src="assets/cosmos-apply.jpg" alt="Auto Apply page artwork" width="100%"><h3>Auto Apply</h3><p>Choose up to 30 jobs per batch. The sequential queue prepares each application's own documents, fills supported forms and waits for any required input before continuing.</p></td>
</tr>
<tr>
<td><img src="assets/cosmos-schedule.jpg" alt="Scheduled Apply page artwork" width="100%"><h3>Scheduled Apply</h3><p>Set a time zone, daily window, date range and target of up to 50 jobs. Dhruva searches and ranks suitable jobs when the window begins.</p></td>
<td><img src="assets/cosmos-tracker.jpg" alt="Job tracker page artwork" width="100%"><h3>Application activity</h3><p>Follow submissions, pending questions, progress and failures. The interface provides clickable notifications and a focused question-by-question review.</p></td>
</tr>
<tr>
<td><img src="assets/cosmos-files.jpg" alt="My Files page artwork" width="100%"><h3>Personal application archive</h3><p>Keep job-specific resumes, cover letters, form answers and recruiter drafts together so you can revisit the material before an interview.</p></td>
<td><img src="assets/cosmos-recruiters.jpg" alt="Recruiter workspace artwork" width="100%"><h3>Recruiter outreach</h3><p>Prepare personalized outreach and review available recruiter contacts and messages before sending.</p></td>
</tr>
</table>

<sub>Original astronomical artwork used throughout the Dhruva interface.</sub>

### Why these features matter

| Capability | Implementation |
|:--|:--|
| Resume intelligence | PDF, Word, TXT, Markdown and RTF parsing; embedded LinkedIn/GitHub links; editable education confirmation; ATS estimate; role recommendations |
| Job matching | Skills dictionary, experience-fit categories, live board discovery and normalized posting identities |
| Personalized documents | Gemini-generated resume and cover letter for each job, with checks against supplied facts |
| Sequential automation | Persistent application queue, one application at a time, recoverable form states |
| Human review | In-app questions, character and word limits, copyable suggestions, verification codes and employer-policy pauses |
| Scheduling | Time-zone-aware daily windows, date range, appropriate job selection and duplicate-run protection |
| Data ownership | Private local SQLite or hosted PostgreSQL, separate configuration and application archive |

## Architecture

```mermaid
flowchart TD
  A[Resume upload and editable profile] --> C[Skills and experience matching]
  B[Greenhouse · Lever · Ashby] --> C
  C --> D[Ranked opportunities]
  D --> E[Persistent sequential queue]
  S[Daily schedule and time zone] --> E
  E --> F[Gemini document and answer preparation]
  F --> G[Playwright employer form helper]
  G --> H{Employer form state}
  H -->|Applicant input required| I[Dhruva notifications and question review]
  I --> G
  H -->|Employer restriction| J[Paused application and manual link]
  H -->|Submission confirmed| K[Tracker and per-job file archive]
  DB[(SQLite or PostgreSQL)] --- A
  DB --- E
  DB --- K
```

### Application lifecycle

```mermaid
stateDiagram-v2
    [*] --> Queued
    Queued --> Preparing
    Preparing --> Filling
    Filling --> NeedsInput: Missing information or code
    NeedsInput --> Filling: Applicant response
    Filling --> Sent: Employer confirmation
    Preparing --> Paused: Document review
    Filling --> Paused: Employer restriction or form issue
    Paused --> Filling: Authorized recovery
    Paused --> Stopped: User stops
    Sent --> [*]
    Stopped --> [*]
```

The queue runs one application per account at a time. A form waiting for applicant input can pause so other queued jobs proceed; returning answers requeues that form. A confirmed employer restriction ends that automation attempt. Dhruva provides links for personal completion and preserves the application record.

## Under the hood

| Component | Responsibilities |
|:--|:--|
| [`app.py`](app.py), [`views/`](views/) | Streamlit navigation, sign-in, workspace pages |
| [`account.py`](account.py), [`db.py`](db.py) | User accounts, persistent data, sessions and AI usage |
| [`resume_reader.py`](resume_reader.py), [`resume_parts.py`](resume_parts.py), [`resume_education.py`](resume_education.py), [`ats.py`](ats.py) | Resume ingestion, structured profiles and ATS estimation |
| [`job_search.py`](job_search.py), [`companies.py`](companies.py), [`job_index.py`](job_index.py) | Career-board readers and shared job catalog |
| [`skills.py`](skills.py), [`roles.py`](roles.py), [`levels.py`](levels.py), [`find.py`](find.py) | Role discovery, ranking, experience fit and filters |
| [`scheduler.py`](scheduler.py) | Persistent daily schedules, claims and sequential dispatch |
| [`tailor.py`](tailor.py) | Gemini document drafting, natural answers and validation |
| [`sender.py`](sender.py), [`form_filler.py`](form_filler.py), [`form_answers.py`](form_answers.py) | Background form helper, checking and recovery |
| [`kit.py`](kit.py), [`mailer.py`](mailer.py) | Application artifacts, tracking and email notifications |
| [`application_ui.py`](application_ui.py), [`schedule_ui.py`](schedule_ui.py), [`orbit_ui.py`](orbit_ui.py) | Animated application dashboard, scheduling timeline and visual components |
| [`assets/`](assets/) | Brand assets and original astronomical artwork |

## Quick start

For the complete installed tools and dependency inventory, see [Development setup](docs/DEVELOPMENT-SETUP.md).

### 1. Clone and install

```bash
git clone https://github.com/Sahildas2003/Dhruva.git
cd Dhruva
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install playwright
```

### 2. Configure your credentials locally

```bash
cp .env.example .env
```

Edit the new local `.env` file and enter your own Gemini API key. The example file contains placeholders. Keep the real `.env` private.

Google sign-in uses `.streamlit/secrets.toml`; follow the [Streamlit authentication guide](https://docs.streamlit.io/develop/tutorials/authentication/google). Optional email and PostgreSQL settings are documented in [`.env.example`](.env.example).

### 3. Start Dhruva

```bash
streamlit run app.py
```

Open the local URL from the terminal. For background forms, install Google Chrome. Keep your Mac awake and online while scheduled applications are running.

> **Deployment status:** The public beta is live on [dhruvaapply.com](https://dhruvaapply.com/). The hosted application uses Cloudflare containers, Google or email/password sign-in, a dedicated production PostgreSQL database, Gemini and an on-demand browser worker. Supported employer applications can be queued with applicant authorization. The local helper remains available. See the [Cloudflare deployment guide](docs/cloudflare-staging.md) for architecture, verification and operational limitations.

## Engineering decisions

- **Deterministic matching:** the same resume and job text produce the same skills-based estimate. The match score is distinct from an employer's hiring decision.
- **Grounded generation:** the model receives the relevant job and applicant facts. Skill and number checks, response validation and character limits help maintain accuracy.
- **Human intervention:** unsupported answers and verification requirements surface inside Dhruva. Employer restrictions are respected.
- **Queue integrity:** posting identifiers help prevent duplicates. Scheduled daily claims and sequential processing reduce overlapping applications.
- **Privacy:** private application records, personal resumes, credentials and local session files are excluded from the repository. Email addresses and phone numbers are masked in resume prompts.

## Development journey

| Milestone | What was built |
|:--|:--|
| Resume intelligence | Parsing, structured profile, ATS estimate and recommended roles |
| Career discovery | Multi-board search, ranked matches, US location filters and posting freshness |
| Application assistant | Personalized documents, browser form filling, input validation and employer-rule checks |
| Orchestration | Daily schedules, sequential queue, persisted progress and error recovery |
| Review experience | Answer suggestions, one question at a time, clickable notifications and manual fallback links |
| Visual identity | Unique astronomical artwork, animated progress indicators, responsive cards and reduced-motion support |

### Verification

Development checks included Python compilation, simulated scheduled runs, duplicate-prevention checks, character-limit regression checks and Safari interface verification. Actual employer submissions depend on supported forms, permissions and confirmation responses.

---

<div align="center">
  <img src="assets/night_sky.jpg" alt="Dhruva night sky" width="100%">
  <p><strong>Dhruva · Your guiding star for the job hunt</strong></p>
  <p>Built by <a href="https://www.linkedin.com/in/sahil-das-11a43023b">Sahil Das</a> · <a href="https://github.com/Sahildas2003">More projects on GitHub</a></p>
</div>
