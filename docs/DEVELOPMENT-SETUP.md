# Dhruva development setup and installed tools

This is a snapshot of the project development environment. The ZIP contains the complete current shareable source, images, documentation and deployment configuration. Install the dependencies on your own machine using the steps below.

## Main tools

| Tool | Version observed | Purpose |
|---|---|---|
| VS Code | Local editor | Write and run Dhruva code |
| Python | 3.12.12 in the project virtual environment | Application and background automation |
| pip | 25.0.1 | Python package installation |
| Streamlit | 1.68.0 | Web interface |
| Playwright | 1.66.1 | Browser automation |
| Google Chrome | 159.0.8154.113 | Local application form helper |
| Docker Desktop / Docker CLI | 28.0.4 | Build and test Linux containers |
| PostgreSQL | 16 container for local staging | Persistent hosted data and job queue |
| Node.js | 23.11.0 | Cloudflare development tools |
| npm | 11.2.0 | JavaScript dependencies |
| Wrangler | 4.177.0 | Cloudflare staging build and deployment tools |
| Git | 2.54.0 | Source control |
| Gemini API | Configurable | Resume, cover letter and answer generation |

## Run in VS Code

Open the extracted `Dhruva` folder. Use Python 3.12 and run these commands in the integrated terminal on macOS or Linux.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install playwright==1.66.1
cp .env.example .env
```

Enter your own Gemini API key in the local `.env` file. Install Google Chrome for the local form helper. Then start the website.

```bash
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1`. Local browser automation was developed for macOS. The Linux container images are the hosted deployment path.

Google sign-in requires your own OAuth configuration in `.streamlit/secrets.toml`. Optional email sending and hosted PostgreSQL use the variable names listed in `.env.example`.

## Cloud development

```bash
npm ci
npm run cf:test
npm run cf:check
```

Docker must be running for container builds. `Dockerfile` builds the web application, and `Dockerfile.worker` installs Playwright and Chromium for the separate background worker. The cloud worker and real application submission remain disabled for Cloudflare staging. Read `docs/cloudflare-staging.md` and `docs/cloud-readiness.md` for deployment details. The package lock records Wrangler's JavaScript dependencies. Cloudflare billing, database secrets and production deployment require your own account configuration.

## Direct Python dependencies

The primary list is `requirements.txt`. Playwright is an additional dependency for local form automation and is pinned in the worker Dockerfile. The table below is the complete observed Python virtual-environment package inventory, including dependencies installed automatically by other packages. Use `requirements.txt` for normal installation.

```text
altair==6.4.0
anyio==4.16.0
attrs==26.1.0
Authlib==1.10.0
certifi==2026.10.23
cffi==2.1.1
charset-normalizer==3.5.2
click==8.5.1
cryptography==51.0.1
fonttools==4.69.1
greenlet==3.5.6
h11==0.16.0
httpcore==1.0.9
httpx==0.29.0
idna==3.20
itsdangerous==2.2.0
Jinja2==3.1.6
joserfc==1.8.0
jsonschema==4.26.0
jsonschema-specifications==2025.9.1
lxml==6.1.3
MarkupSafe==3.0.4
narwhals==2.30.0
numpy==2.5.5
packaging==26.4
pandas==3.1.2
pillow==13.0.0
pip==25.0.1
playwright==1.66.1
protobuf==7.36.2
psycopg==3.3.11
psycopg-binary==3.3.11
psycopg-pool==3.3.4
pyarrow==26.0.1
pycparser==3.12
pydeck==0.9.3
pypdf==7.1.1
python-dateutil==4.0.0
python-docx==1.2.0
python-dotenv==1.2.4
python-multipart==0.0.34
referencing==0.37.0
requests==2.34.2
rpds-py==2026.9.1
starlette==1.10.0
streamlit==1.68.0
striprtf==0.0.35
typing_extensions==4.16.0
tzdata==2026.6
urllib3==2.8.0
uvicorn==0.56.0
websockets==17.4
```

## Package contents and privacy

The ZIP includes the application code, UI pages, source assets, configuration examples, tests, README, and deployment files. Environment files containing actual credentials, local databases, application history, personal resumes, dependency caches, virtual environments, and Git history are excluded. The recipient can regenerate the installed packages using the dependency files.

The project originated on macOS. Its cloud builds and synthetic PostgreSQL queue tests were validated locally. Actual hosted deployment and employer submission require additional live staging validation.
