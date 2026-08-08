# Muhammad Ahsan Tanveer — Full-Stack Portfolio

A real full-stack portfolio: **Flask REST API + SQLite database + JWT auth + CRUD**
on the backend, and a **dynamic, API-driven frontend** (no hardcoded content) with a
built-in **admin dashboard** to manage everything — no code edits needed to update
projects, skills, experience, certificates, or your resume.

```
portfolio-fullstack/
├── backend/                 Flask REST API
│   ├── app/
│   │   ├── routes/          One blueprint per resource (auth, profile, projects, ...)
│   │   ├── utils/            security.py (JWT/passwords), validators.py, errors.py, mailer.py
│   │   ├── config.py         All settings read from environment variables
│   │   ├── db.py              SQLite connection + migrations
│   │   └── schema.sql         Table definitions
│   ├── tests/                unittest suite (21 tests) covering auth, CRUD, validation
│   ├── seed.py                 Seeds the DB with real starter content + admin account
│   ├── run.py                    Dev entrypoint
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                 Static site — plain HTML/CSS/JS, fetches everything from the API
│   ├── index.html
│   ├── admin/                 Admin dashboard (login + CRUD UI) at /admin
│   └── assets/
│       ├── css/style.css
│       ├── js/{api.js, main.js, config.js}
│       ├── img/                Seeded photo + certificate
│       └── uploads/             Files uploaded via the admin dashboard land here
└── docker-compose.yml
```

## Why this stack

The brief called for React/TypeScript/Vite/Node/Mongo. This was built in a sandboxed
environment with **no internet access**, so `npm install`-ing that stack wasn't
possible — Python/Flask (already available, zero extra dependencies beyond what's in
`requirements.txt`) let the whole thing actually be built **and tested end-to-end**
rather than handed over unverified. The API is a normal REST/JSON service — the
frontend is deliberately framework-agnostic (fetch + vanilla JS) so migrating it to
React later is a matter of pointing new components at the same endpoints; nothing on
the backend needs to change.

## Quick start (local)

### 1. Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt

cp .env.example .env
# Edit .env — set SECRET_KEY, JWT_SECRET, ADMIN_EMAIL, ADMIN_PASSWORD at minimum.
# Generate strong secrets with:
python3 -c "import secrets; print(secrets.token_hex(32))"

python3 seed.py        # creates the DB, an admin user, and real starter content
python3 run.py         # runs on http://localhost:5000
```

### 2. Frontend

Any static file server works — the frontend is plain HTML/CSS/JS.

```bash
cd frontend
python3 -m http.server 8080
# open http://localhost:8080
```

The frontend auto-detects `http://localhost:5000` as the API when opened from
`localhost`/`127.0.0.1`. For a different setup, edit `frontend/assets/js/config.js`.

### 3. Log in to the admin dashboard

Go to `http://localhost:8080/admin/` and log in with the `ADMIN_EMAIL` /
`ADMIN_PASSWORD` you set in `.env`. From there you can edit your profile/hero
content, and add/edit/delete projects, skills, journey entries, and certificates —
including uploading images and a resume PDF. Contact form submissions show up under
**Messages**.

**Change the admin password after first login** — go to the **Profile** tab in the
admin dashboard and use the **Security** section at the bottom (current password +
new password, no `.env` editing or reseeding needed).

## Draft / Published projects

Every project has a **Published** checkbox in its admin form. Uncheck it to save a
project as a draft — it's hidden from the public site and from search engines, but
still visible (with a "Draft" badge) in the admin dashboard while you finish writing
it up. Check it again when it's ready to go live.

## Running tests

```bash
cd backend
python3 -m unittest discover -s tests -v
```

28 tests cover: health check, login success/failure/rate-limiting, JWT-protected
routes, full CRUD lifecycle + validation errors for projects/skills, contact form
submission + honeypot + rate limiting, profile create/update, file upload
(auth required, extension validation, successful upload), admin password change, and
draft/published project visibility rules.

## API overview

All responses are JSON. Errors always look like:
```json
{ "error": "validation_error", "message": "...", "details": { ... } }
```

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | – | Health check |
| GET | `/api/profile` | – | Public hero/about content |
| PUT | `/api/profile` | ✅ | Update hero/about content |
| GET | `/api/skills` | – | All skills, grouped by category |
| POST/PUT/DELETE | `/api/skills[/:id]` | ✅ | Manage skills |
| GET | `/api/projects` | – | All projects (`?category=` filter) |
| GET | `/api/projects/:slug` | – | Single project |
| POST/PUT/DELETE | `/api/projects[/:id]` | ✅ | Manage projects |
| GET | `/api/experience` | – | Journey/timeline entries |
| POST/PUT/DELETE | `/api/experience[/:id]` | ✅ | Manage journey entries |
| GET | `/api/certificates` | – | Certificates |
| POST/PUT/DELETE | `/api/certificates[/:id]` | ✅ | Manage certificates |
| POST | `/api/contact` | – | Submit contact form (rate-limited, honeypot, emailed if SMTP set) |
| GET | `/api/contact` | ✅ | List messages |
| PATCH | `/api/contact/:id/read` | ✅ | Mark a message read |
| DELETE | `/api/contact/:id` | ✅ | Delete a message |
| POST | `/api/auth/login` | – | Get a JWT (rate-limited) |
| GET | `/api/auth/me` | ✅ | Verify the current token |
| PATCH | `/api/auth/password` | ✅ | Change the admin password |
| POST | `/api/uploads` | ✅ | Upload an image or PDF (multipart) |

`✅` routes require `Authorization: Bearer <token>` from `/api/auth/login`.

## Security notes

- Passwords hashed with Werkzeug's salted PBKDF2-SHA256.
- Stateless JWT auth, 12h expiry by default (`JWT_EXPIRES_HOURS`).
- Login and contact-form endpoints are rate-limited per IP (in-memory; swap for
  Redis if you run multiple backend processes/instances).
- Contact form has a hidden honeypot field to silently drop simple bots.
- All inputs are validated server-side (length, type, email/URL format) — see
  `app/utils/validators.py`. No raw SQL string interpolation anywhere; all queries
  are parameterized.
- Security headers (`X-Content-Type-Options`, `X-Frame-Options`,
  `Referrer-Policy`) are set on every API response; CORS is restricted to the
  origins listed in `CORS_ORIGINS` (don't leave this as `*` in production).
- Content-Security-Policy is set two ways: a `<meta>` tag in the HTML (works
  anywhere, but can't set `frame-ancestors` or HSTS) and, for real deployments,
  `frontend/nginx.conf` sets the same policy plus `frame-ancestors`,
  `Permissions-Policy`, and (commented out until you're on HTTPS)
  `Strict-Transport-Security` as real HTTP headers.
- The admin dashboard (`/admin`) is marked `noindex, nofollow` and is blocked in
  `robots.txt`; Nginx also sends `X-Robots-Tag: noindex` and `Cache-Control:
  no-store` for that path.
- Uploaded files are renamed to random tokens and restricted by extension +
  request size (`MAX_UPLOAD_MB`).
- Third-party script failures never hide your content: if the GSAP CDN is
  blocked (ad blockers, strict firewalls), the frontend falls back to showing
  everything without animation instead of leaving sections invisible.

## Continuous integration

`.github/workflows/backend-tests.yml` runs the full backend test suite on every
push and pull request via GitHub Actions — no setup needed once this repo is
pushed to GitHub.

## License

Code is MIT-licensed (see `LICENSE`). Personal content — name, photo, bio,
resume, certificate, and project descriptions — is **not** licensed for reuse.
See `CHANGELOG.md` for version history.

## Email notifications (optional)

Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` in `.env` and every
contact-form submission will also email `NOTIFY_EMAIL`. If `SMTP_HOST` is left
blank, messages still save to the database — the site just won't email you. For
Gmail, use an **App Password**, not your normal login password.

## Logging

Requests and errors are logged to `backend/logs/app.log` (rotating, 3×1MB). Check
this file first if something misbehaves in production.

## Deploying

**Docker (simplest):**
```bash
cp backend/.env.example backend/.env   # fill in real values first
docker compose up -d --build
docker compose exec backend python seed.py
```
This runs the API on port 5000 (via gunicorn) and serves the frontend with Nginx on
port 8080. Put both behind a real reverse proxy / TLS terminator (Caddy, Nginx with
Let's Encrypt, or your host's built-in HTTPS) before going live.

**Managed hosting (no Docker):**
- Backend: any host that runs Python (Render, Railway, Fly.io, a VPS with
  gunicorn + systemd). Set the same env vars as `.env.example`.
- Frontend: any static host (Vercel, Netlify, GitHub Pages, S3). Set
  `window.__API_BASE__` in `frontend/assets/js/config.js` to your backend's public
  URL before deploying, since frontend and backend will be on different domains.
- Update `CORS_ORIGINS` in the backend's env to the frontend's real domain.

**Database:** SQLite is file-based and fine for a personal portfolio's traffic. If
you outgrow it, only `backend/app/db.py` needs to change (swap the sqlite3 calls for
a Postgres driver) — routes and validation are unaffected.

## What's still a placeholder

- Only one project (SkillBridge AI) is seeded with a real live link — add more from
  the admin dashboard.
- The "add a role" entry in the Journey timeline is intentionally a placeholder —
  edit or delete it once you have more experience to add.
- No GitHub link is set anywhere, per instruction.
