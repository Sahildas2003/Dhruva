"""Build runtime-only Google auth configuration from Cloudflare secrets."""
import json
import os
from pathlib import Path


def configure_auth():
    # Staging has no Google login. The public website must have it, and the worker must never start without it
    if os.getenv('DHRUVA_PRODUCTION') != '1':
        return
    auth = {
        'redirect_uri': os.environ['GOOGLE_REDIRECT_URI'],
        'cookie_secret': os.environ['STREAMLIT_COOKIE_SECRET'],
        'client_id': os.environ['GOOGLE_CLIENT_ID'],
        'client_secret': os.environ['GOOGLE_CLIENT_SECRET'],
        'server_metadata_url': 'https://accounts.google.com/.well-known/openid-configuration',
    }
    if not all(auth.values()) or len(auth['cookie_secret']) < 32:
        raise RuntimeError('Production authentication is not configured.')
    if not auth['redirect_uri'].startswith('https://') or not auth['redirect_uri'].endswith('/oauth2callback'):
        raise RuntimeError('Production OAuth callback must use HTTPS.')
    folder = Path.home() / '.streamlit'
    folder.mkdir(mode=0o700, exist_ok=True)
    file = folder / 'secrets.toml'
    fd = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as handle:
        handle.write('[auth]\n')
        for key, value in auth.items():
            handle.write(f'{key} = {json.dumps(value)}\n')


if __name__ == '__main__':
    configure_auth()
    os.execvp('streamlit', ['streamlit', 'run', 'app.py', '--server.address=0.0.0.0',
                               f'--server.port={os.getenv("PORT", "8080")}', '--server.headless=true'])
