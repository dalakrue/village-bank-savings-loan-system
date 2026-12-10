"""Start the Village Bank Flask web app (local development).

    python run.py

Then open http://127.0.0.1:5000 - demo login staff / staff123
(change the login in .env before any real use).

Production (Render) does NOT use this file: it runs
`gunicorn wsgi:app` (see Procfile / render.yaml). Debug is off
unless VB_DEBUG=1, and the port comes from the PORT environment
variable when one is set (Render sets it).
"""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("VB_DEBUG", "0") == "1"
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    app.run(host=host, port=port, debug=debug)
