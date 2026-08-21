# AlumniBridge — Improvement pass changelog

Honest account of what was checked, fixed, added, and NOT verified (no
Django/network in this sandbox — see the note at the bottom).

## 1. Code audit (done first, per the brief)

- **18 shadowed duplicate view functions** in `portal/views.py`
  (`register_view`, `student_dashboard`, `alumni_dashboard`,
  `staff_dashboard`, `admin_dashboard`, `alumni_directory`, `jobs`,
  `job_create`, `job_apply`, `event_create`, `certificate_view`,
  `announcement_create`, `resource_create`, `chat`, `resume_review`,
  `resume_review_add`, `reports`, `approve_user`) — each name was defined
  twice; Python only ever ran the later (richer) definition, so this was
  dead code, not a functional bug. Removed the earlier, unreachable copy
  of each with an AST-based script (only ever removes the non-last
  definition of a duplicated name), then verified:
  - `python -m py_compile` on every file — passes.
  - every `views.X` name referenced in `portal/urls.py` still resolves to
    a defined function — verified programmatically, 90 view functions
    remain, 0 missing.
  - `portal/tests.py`'s existing smoke tests target exactly four of the
    deduplicated names (`student_dashboard`, `admin_dashboard`,
    `job_create`, `event_create`) — since the *kept* copy is the same one
    that was already running, this is a zero-behavior-change removal.
- **No broken URL→view references.** Cross-checked every `views.X` in
  `urls.py` against defined functions — all resolve.
- **No missing template context variables found by static check** — every
  `render(request, 'template.html', ...)` call's template path was
  checked against the actual `templates/` tree; all 42 referenced
  templates exist.
- **No orphaned static/media references, TODOs, or leftover debug
  statements** found in `portal/*.py`.
- **N+1 queries**: the directory/list views already use
  `select_related`/`prefetch_related` where it matters (e.g.
  `users_admin`, `approvals`). Left as-is — no regressions found here.

## 2. Demo data — `seed_demo` rewritten

`python manage.py seed_demo` now creates, in one transaction:
- **2 admins, 25 staff, 25 alumni, 25 students** (77 accounts), each with
  department, batch, 2–6 skills, bio, phone, LinkedIn (and GitHub for
  ~60%), and role-specific fields (staff: designation/qualification/
  subject/research area; alumni: company/job role/experience/mentorship
  availability; students: register number + a full `PlacementProgress`
  readiness score).
- **~90 days of backdated, spread-out activity**, one `.update()` pass
  per record so timestamps land at random points across the window
  instead of all at "now": login logs (mostly success, some failures),
  18 jobs with applications + referral requests, 12 events (9 past with
  attendance + issued certificates, 3 upcoming) with registrations, 10
  announcements, 12 resources, 12 forum threads with answers and a
  best-answer mark, a department group chat plus 1:1 rooms created from
  accepted connection requests, 22 mentorship requests (mixed statuses,
  completed ones carry ratings/feedback), resume uploads + reviews, 16
  mock interviews, 14 achievements, 6 complaint reports, and
  notifications (roughly half read/unread).
- **Idempotent**: member accounts use `get_or_create(username=...)`, so
  re-running never duplicates the 25/25/25/2 set. History generation is
  gated behind a `SiteSetting` flag and only runs once unless
  `--reset-history` is passed.
- **Bug fixed**: the old seeder set `profile.photo =
  'profile_photos/xxx.svg'` for every seeded user, but those SVGs never
  actually shipped in the repo (`media/profile_photos/` only has a
  `.gitkeep`) — confirmed by listing `media/`. Templates do guard with
  `{% if profile.photo %}` before rendering an `<img>`, so this didn't
  crash anything, but it silently produced broken image icons everywhere
  a seeded user's photo was shown. Fixed by never setting `photo` for
  seeded users, so the existing initials-avatar fallback (already present
  in `profile.html` / `digital_id.html`) renders correctly instead.
- Login pattern printed at the end of the run:
  `firstname.lastname.role<N>@alumnibridge.local` / `role@12345`.

## 3. Security — passwords and file storage

- Confirmed every account (seed data and registration flow) is created
  via `user.set_password(...)` — never a raw password assignment.
  Grepped the whole codebase for `.password =` to be sure; only
  `set_password(...)` calls exist.
- Added an explicit `PASSWORD_HASHERS` list to `settings.py`: PBKDF2-SHA256
  by default, upgrading to Argon2 automatically if `argon2-cffi` is
  installed (`requirements.txt` documents it as an optional add). This
  was previously implicit (Django's own default); now it's auditable.
- **Added file-upload validation** (type + size) that was completely
  missing before — every `FileField` a user can upload to now carries a
  validator (`portal/utils.py`): profile photos and resumes on
  `UserProfile`, application resumes, event posters, resource files, chat
  attachments, and resume uploads. Rejects unexpected extensions and
  oversized files with a clear `ValidationError` instead of accepting
  anything of any size. System-generated files (event certificates,
  company logos) were left unvalidated since they're not user uploads.
  Note: since `validators=` is part of Django's migration state, run
  `python manage.py makemigrations` once after pulling this — it won't
  change your database schema (validators aren't stored in a column),
  but it keeps `makemigrations --check` clean.
- Confirmed `SECRET_KEY` is sourced from an environment variable (with a
  dev-only fallback), `DEBUG` defaults to `False` and is env-controlled,
  CSRF/session cookies are already `HttpOnly` and forced `Secure` when
  `DEBUG=False`, and media files are already stored under `MEDIA_ROOT`
  (never committed — `media/` only ships `.gitkeep` placeholders).

## 4. Chatbot — English / Tamil / Thanglish + voice (new)

- `portal/chatbot.py` — a rule/intent-based engine, no external API key.
  Matches keywords in English, Tamil script, and Thanglish (Tamil typed
  in Latin letters) against 15 intents: registration, login, jobs,
  mentorship, events, resume review, mock interviews, forum, chat/
  connections, career roadmap, digital ID, notifications, complaints,
  directories, and a greeting/fallback. Replies use **live data** where
  relevant — open job count, the visitor's upcoming events, and (for
  logged-in users) their own unread notification count and pending
  mentorship requests — instead of static copy.
- `views.chatbot_ask` + `POST /chatbot/ask/` — JSON endpoint, works for
  logged-out visitors and logged-in users alike.
- Floating widget added to `templates/portal/base.html` (present on every
  page since it's in the shared base template), styled in
  `static/portal/css/styles.css`, logic in `static/portal/js/chatbot.js`:
  - Language toggle: **English / தமிழ் / Thanglish**.
  - 🎙 Voice input via the Web Speech API (`en-IN` / `ta-IN` recognition
    depending on the selected language); the mic button hides itself if
    the browser has no `SpeechRecognition` support.
  - Voice output via `speechSynthesis`, picking a Tamil voice
    automatically when one is available and the reply is in Tamil.
  - Graceful fallback message (English and Tamil) when no intent matches.

## 5. Flow check

Static/structural checks (see "what I could not verify" below for the
limits of this):
- Every `render()` template path resolves to a real file (42/42).
- Every `urls.py` view reference resolves to a defined function (checked
  programmatically after the dedup pass).
- Password reset URLs use Django's built-in `auth_views` (`PasswordResetView`
  → `...ConfirmView` → `...CompleteView`) wired to the app's own templates —
  present and consistent end-to-end at the URL level.
- Digital ID (`digital_id` view) + QR verification (`qr_code`,
  `certificate_verify`-style pattern) URLs are wired and their view
  functions exist.
- Register → approval → login: `register_view` creates a `pending`
  profile, `approve_user`/`user_status` (staff/admin only, via
  `role_required`) transition it to `approved`/`verified`, and
  `login_view` / `_find_login_user` look the account up by email/
  username/register number either way.

## What I did **not** verify (scope honesty)

This sandbox has **no network access and no Django installed**, and I
could not install it (`pip install django` fails with no matching
distribution — confirmed, not assumed). So I could not run:
`python manage.py migrate`, `python manage.py check`,
`python manage.py makemigrations --check`, `python manage.py seed_demo`,
the dev server, or `portal/tests.py`.

Instead, every change here was verified the way that's actually possible
without Django:
- `python -m py_compile` on every changed `.py` file (and, after the
  final pass, on the whole `portal/` and `alumni_bridge_project/` trees).
- `node --check` on every changed `.js` file.
- Field names, model choices, and `unique_together` constraints used in
  the new `seed_demo.py` were cross-checked line-by-line against the
  actual `portal/models.py` in this repo (not assumed from memory).
- AST-based checks that no duplicate top-level view functions remain and
  that every `urls.py` reference resolves.
- A template-path check that every `render()` call's template actually
  exists on disk.

**Please run `python manage.py migrate && python manage.py seed_demo`
yourself before deploying**, and `python manage.py test` to exercise the
existing smoke tests. If anything doesn't match your exact DB state,
open an issue with the traceback and I'll fix it directly — this note is
here so nothing is claimed as "working" that wasn't actually run.

### Explicitly out of scope for this pass (per the brief)

Full UI/visual redesign, migrating frameworks/databases, real-time chat
via WebSockets (AJAX polling — already in place — is acceptable per the
brief), and payment/SMS/third-party paid API integration.
