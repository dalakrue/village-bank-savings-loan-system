# Deploy — free website, step by step

The app is ready to deploy. **Nothing here creates an account
for you, and nothing here costs money.** You do the account
steps yourself, with your own email — I cannot and will not
type your passwords anywhere.

## Option 1 — Render (first choice, free tier)

Render's free web service needs **no card**. It runs this Flask
app with gunicorn (`render.yaml` + `Procfile` in this repo).
The service is started by `render.yaml`, so you do not type
build/start commands yourself.

**Free-tier limits — read this first, honestly:**
- The service **sleeps after inactivity**. The first visit
  after a pause takes 30–60 seconds to wake up. That is normal
  on the free tier.
- The SQLite file lives on an **ephemeral disk**: it resets
  when Render restarts or redeploys the service. So the Render
  site is the **free demo / seminar site**, not the permanent
  bank record. The permanent record is the IBM i database
  (library THET1). Do not put real customer money data on the
  Render site.
- Free Render does not run the IBM i ODBC driver — the Render
  site always uses SQLite (`VB_DB=sqlite` in `render.yaml`).

### Click-by-click

1. Go to **https://dashboard.render.com** and click **Sign Up**.
   Sign up with GitHub (your `dalakrue` account) or with an
   email address. No card is asked for.
2. In the Render dashboard, click **New +** (top right), then
   **Web Service**.
3. Choose **Build and deploy from a Git repository**, click
   **Next**, and select the repository
   **`dalakrue/village-bank-savings-loan-system`**.
   If it is not listed, click **Configure account** and give
   Render access to that repository, then come back.
4. Render finds `render.yaml` in the repo and fills in the
   settings for you. Check them:
   - Name: `village-bank`
   - Region: pick the nearest one (Singapore is nearest)
   - Branch: `main`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 60`
   - Instance Type: **Free**
5. Environment variables — Render shows these from `render.yaml`:
   - `VB_ENV` = `production` (already set)
   - `VB_DB` = `sqlite` (already set)
   - `VB_SECRET_KEY` — Render generates a random value for you
     (you never need to type it).
   - `VB_STAFF_USER` = `staff` (already set)
   - `VB_STAFF_PASSWORD` — **type your own staff password here**
     (at least 6 characters). Write it down somewhere safe.
     This is the password you will log in with on the website.
     Do NOT use your PUB400 password here.
6. Click **Create Web Service**. Render builds the app — this
   takes 2–5 minutes the first time. Watch the Logs tab.
   A good build ends with something like `Listening at:
   http://0.0.0.0:10000` and no red error lines.
7. When the build is green, Render shows your URL at the top,
   like `https://village-bank-xxxx.onrender.com`. Click it.
8. Test it, in this order:
   - Open `https://village-bank-xxxx.onrender.com/healthz` —
     it should show `{"status":"ok"}`.
   - Open the site, log in with `staff` and the password you
     typed in step 5. You should see the Dashboard with the
     3 sample customers (Aung Kyaw, Mya Mya, Ko Ko).
   - Open a loan (Loan 1), check the repayment schedule shows
     12 months and ends at 0.00 remaining.
   - Log out.
9. If the first visit is slow, wait 60 seconds and refresh —
   the free service was asleep. That is normal.

### If the build fails

- **"VB_ENV=production needs a real VB_SECRET_KEY"** — the
  secret key variable was not generated. In the dashboard,
  go to **Environment**, find `VB_SECRET_KEY`, click **Generate**
  (or type a long random value), then **Manual Deploy >
  Deploy latest commit**.
- **"No module named 'flask'"** — the build command did not run.
  Check Build Command is `pip install -r requirements.txt`.
- **The site shows an error after login** — check the Logs tab
  for the red lines and read them; they say which file/line
  failed. The local tests (`python -m unittest discover -s
  tests`) passing means the code is good, so a Render-only
  error is almost always a missing environment variable.

### Changing the staff password on Render

Do it in the Render dashboard (**Environment** >
`VB_STAFF_PASSWORD` > change the value > **Save Changes**),
then redeploy. The **Change Password** page inside the app
changes the password only for that running service — Render
forgets it on the next restart, because the free disk is
ephemeral. So the dashboard is the real place to change it.

## Option 2 — PythonAnywhere (fallback, free tier)

If Render does not work for you, PythonAnywhere's free
(Beginner) account also needs no card, and it keeps one free
web app at `yourname.pythonanywhere.com`.

1. Go to **https://www.pythonanywhere.com**, click
   **Create a Beginner account** (free, no card).
2. Open a **Bash** console and run:
   ```bash
   git clone https://github.com/dalakrue/village-bank-savings-loan-system.git
   cd village-bank-savings-loan-system
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. In the **Web** tab, click **Add a new web app**, choose
   **Flask**, Python 3.12, and point the WSGI file at this
   repo's `wsgi.py` (edit the generated WSGI file so it imports
   `app` from this folder — the PythonAnywhere help page
   "Flask" shows the 3 lines to change).
4. In the **Web** tab, under **Environment variables**, add:
   `VB_ENV=production`, `VB_DB=sqlite`,
   `VB_SECRET_KEY=` (a long random value you make up),
   `VB_STAFF_USER=staff`, `VB_STAFF_PASSWORD=` (your own
   password, at least 6 characters).
5. Click **Reload**, open `https://yourname.pythonanywhere.com`,
   and test login the same way as step 8 for Render.
   The same free-tier warning applies: the SQLite file is
   only for the demo; the permanent record is IBM i.

## What is NOT live yet

Preparing the config (this repo, `render.yaml`, `Procfile`,
`wsgi.py`, `/healthz`) is done. The website itself is **not
live** until you do the account steps above yourself — nobody
else can create the Render account for you. After you deploy,
send me the URL and I will check the site with you.
