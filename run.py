"""Start the Village Bank Flask web app.

    python run.py

Then open http://127.0.0.1:5000 - demo login staff / staff123
(change the login in .env before any real use).
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
