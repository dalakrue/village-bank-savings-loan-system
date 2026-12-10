"""WSGI entry point for production (Render / gunicorn).

    gunicorn wsgi:app

Do not run this file directly for local development — use
`python run.py` instead. The app is created once at import,
so gunicorn workers each get their own repository instance.
"""

from app import create_app

app = create_app()
