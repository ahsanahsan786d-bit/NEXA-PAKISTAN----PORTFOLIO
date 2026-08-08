# Changelog

All notable changes to this project are documented here.
Format loosely follows [Keep a Changelog](https://keepachangelog.com/).

## [1.3.0]
### Added
- Content-Security-Policy on both frontend pages (script/style/font/img/connect source restrictions).
- GitHub Actions CI workflow — backend test suite runs on every push/PR.
- `LICENSE` (MIT for code, personal content excluded) and this changelog.
### Fixed
- Reveal animations, skill bars, and animated counters now fall back to a fully
  visible, static state if the GSAP CDN fails to load (ad blockers, strict
  firewalls, CDN outage) — content is never permanently hidden by a third-party
  script failure.
- Raw HTML now ships with real static content (name, bio, location, contact
  info) instead of "Loading…" placeholders, so non-JS crawlers and social
  media link previews see real information immediately.

## [1.2.0]
### Added
- Extended `schema.org` structured data: `EducationalOccupationalCredential`
  for the ACT AI certificate, `CreativeWork` for the SkillBridge AI project.

## [1.1.0]
### Added
- Admin self-service password change (`PATCH /api/auth/password`).
- Draft/Published status for projects — unpublished projects are hidden from
  the public API and site, but visible (with a "Draft" badge) to a logged-in
  admin.
### Fixed
- Partial project updates (`PUT /api/projects/:id`) no longer silently reset
  `featured` or `is_published` to their defaults when those fields are omitted
  from the request body.

## [1.0.0] — Full-stack rebuild
### Added
- Flask REST API backend with SQLite, replacing the earlier static HTML build.
- JWT authentication, salted password hashing, per-IP rate limiting on login
  and the contact form.
- Full CRUD for projects, skills, experience/journey, and certificates.
- Contact form with server-side validation, honeypot spam field, and optional
  SMTP email notification.
- File upload endpoint (images + resume PDF) with extension/size validation.
- Admin dashboard (`/admin`) — login + CRUD UI for every content type.
- Dynamic frontend — all content fetched from the API, nothing hardcoded.
- 28 automated backend tests (`unittest`) covering auth, CRUD, validation, and
  security behavior.
- SEO: meta tags, Open Graph/Twitter cards, `schema.org` Person structured
  data, sitemap, robots.txt, custom favicon set and social share image.
- Accessibility: skip-to-content link, semantic landmarks, focus states,
  `prefers-reduced-motion` support.

## [0.1.0] — Initial static build
### Added
- Single-file static HTML/CSS/JS portfolio (dark teal/gold design, GSAP
  animations, particle canvas hero, custom cursor, command palette).
