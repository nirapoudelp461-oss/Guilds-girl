# TZR Read-only Dashboard — Render deployment

This package is a **read-only dashboard**. It does not run game actions, create accounts,
submit matches, or control the bot. It contains no bot source code and does not include
device fingerprint/IP data or account passwords/tokens.

## Deploy to Render

1. Create a **private** GitHub repository and upload the contents of this folder
   (the files `dashboard_server.py`, `dashboard.html`, `requirements.txt`, and the
   `TZR/` folder must be at the repository root).
2. In Render, choose **New + → Web Service**, connect the repository.
3. Set:
   - Runtime: **Python**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python dashboard_server.py`
4. In Render → your service → **Environment**, add:
   - `TZR_DASH_USER` = a username you choose (example: `admin`)
   - `TZR_DASH_PASSWORD` = a long, unique password (at least 20 characters)
   Do not put the password in GitHub or in the Start Command.
5. Create/deploy the service. Open the `https://...onrender.com` URL. Your browser
   will ask for the username and password you set above.

## Important

- The site uses Render's `PORT` environment variable and binds to `0.0.0.0`.
- The dashboard requires `TZR_DASH_PASSWORD`; it will stop if that secret is missing.
- Keep the GitHub repository private. Basic Authentication protects the site, but
  only upload data you are comfortable hosting. Use a unique password.
- This is a snapshot of the JSON data included in the original uploaded archive.
  To show updated records later, safely replace the dashboard's whitelisted JSON
  data files and redeploy. Do not upload raw device/IP files or credentials.
- `requirements.txt` has no third-party dependencies.
