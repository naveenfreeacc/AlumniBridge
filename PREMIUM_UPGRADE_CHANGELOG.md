# Premium Upgrade — Pass 2 changelog

Pass 2 builds on pass 1's changelog. Still additive-only: nothing
existing was removed or rewritten, no new dependencies, no paid APIs.
This pass closes two of the gaps pass 1 flagged and does the "wire
premium classes into real templates" work pass 1 left open. It does
**not** attempt everything else (interval polling, global search
backend, analytics, gamification, GET→POST migration of `mark_read=1`
for "mark all") — still open, listed at the bottom, same honesty as
pass 1.

## Bug found and fixed in pass 1's own code

`@require_POST` (used below on the new `mark_notification_read` view)
was only imported 60+ lines *after* the first place it would need to
be used as a decorator. Decorators run at import time, not request
time — so applying `@require_POST` before its import would raise
`NameError` the moment Django loaded `views.py`, i.e. the whole app
would fail to start. Fixed by moving `JsonResponse` and `require_POST`
imports to the top of the file, next to the other top-level imports.
The later, now-redundant `from django.http import ...` /
`from django.views.decorators.http import require_POST` lines further
down were left in place — a duplicate import is a harmless no-op in
Python, so touching that block wasn't necessary.

## What was added this pass

- **`portal/views.py`** — new `mark_notification_read(request, pk)`:
  `@login_required @require_POST`, scoped to `target=request.user` via
  `get_object_or_404` (so you can't mark someone else's notification
  read), sets `is_read=True`, returns JSON `{ok, unread}` for AJAX or
  redirects to the notification's link otherwise. This is genuinely
  new — pass 1's dropdown could only mark *all* notifications read;
  clicking one now marks just that one, without a full page reload.
- **`portal/urls.py`** — `notifications/<int:pk>/read/` →
  `mark_notification_read`.
- **`templates/portal/base.html`** — the notif panel now carries
  `data-csrf` and `data-read-url-template` (built from
  `{% url 'mark_notification_read' 0 %}`, JS swaps the `0` for the
  real id, so the URL comes from Django's own reverse resolution, not
  a hand-built string). The command-palette trigger's "Search" text is
  now wrapped in `<span class="cmdk-label">` so it can be hidden on
  mobile.
- **`static/portal/js/premium.js`** — clicking a notification in the
  dropdown now POSTs to the new endpoint (with the CSRF header) before
  navigating, and updates the unread badge from the response; falls
  back to a plain navigation if the CSRF token or URL template is
  missing, so it degrades safely instead of breaking the link.
- **`static/portal/css/premium.css`** — added a `max-width:700px` rule
  collapsing `.cmdk-trigger` to a 38px icon-only circle, matching how
  `.theme-toggle` already behaves at that breakpoint. Without it the
  visible "🔎 Search Ctrl K" text has no mobile fallback and can
  overflow the fixed 68px topbar from `styles.css`'s existing 700px
  breakpoint. (A prior session transcript claimed this was already
  fixed; it was not present in the files delivered here — this pass
  adds the actual fix.)
- **Dashboard + directory templates wired to the premium layer** (pass
  1 shipped the CSS for these but only the header used it):
  - `templates/portal/dashboards/{admin,alumni,staff,student}.html` —
    every `.card.metric` KPI tile also carries `.kpi-card`, its
    `<b>`/`<span>` carry `.kpi-value`/`.kpi-label`. Old classes stayed
    alongside the new ones so anything depending on the old
    `.metric b` / `.metric span` styling still works.
  - Every `{% empty %}` fallback across those four dashboards and
    `alumni_directory.html` now renders `.empty-state` markup (icon +
    heading + hint, with a CTA link where one made sense — "Update
    Profile", "Find a Mentor") instead of a bare `<p>`.
  - `alumni_directory.html` avatars now get `.ring-verified` /
    `.ring-approved` / `.ring-pending` from the profile's real
    `approval_status`. Checked against `STATUS_CHOICES` in
    `models.py` before using — the template already tested for
    `'verified'`, and `'approved'`/`'pending'` were confirmed as real
    choices, not guessed.

## Verified this pass

- `python3 -m py_compile` on every file in `portal/` and
  `alumni_bridge_project/` — passes, including the new view.
- `node --check` on `premium.js` — passes.
- Walked every `{% static %}` reference in `base.html` against files
  actually on disk — all resolve.
- Counted Django template tag open/close pairs (`for`/`endfor`,
  `if`/`endif`, etc.) in every file touched — all balanced. (Syntax
  sanity check, not proof of render — see limits below.)
- Confirmed `approval_status` values used in the new avatar-ring logic
  against `UserProfile.STATUS_CHOICES`.

## What was NOT verified (same sandbox limits as pass 1 — still true)

No network access and Django isn't installed here, so
`makemigrations`, `migrate`, `runserver`, `collectstatic`, and an
actual browser load were **not** run. Everything above is verified
statically — not at runtime. Test before trusting in production:

1. `python manage.py migrate && python manage.py runserver`, log in.
2. Click the bell → dropdown loads → click one unread notification →
   confirm it navigates AND reopening the bell shows it no longer
   unread (badge drops by one, not to zero).
3. Resize to ~375px width, reload a logged-in page → confirm the
   search trigger is icon-only, nothing overlaps the topbar.
4. Visit each of the four dashboards and the Alumni Directory (as
   admin/staff/alumni/student + logged out for the directory) →
   confirm KPI cards render with the elevated/hover style and an
   empty list (e.g. a fresh admin with no logs) shows the new
   empty-state block, not a raw blank.
5. As a second user, POST to `/notifications/<someone-elses-id>/read/`
   → should 404, not mark it read — worth confirming for real, not
   just trusting the code reading correctly.

## Still open (unchanged in scope from pass 1, honestly listed)

- Notifications still only refresh on bell click — no polling or
  websocket for real-time badge updates.
- `?mark_read=1` (mark-all) still mutates via GET — pre-existing
  pattern from before pass 1, extended rather than fixed.
- Command palette still only searches nav labels client-side, not
  live data (people, jobs, etc.).
- Analytics charts, gamification, and the rest of Part 3/4/5 from the
  original upgrade prompt are untouched.
- Student/staff directory and the remaining module templates (jobs,
  mentorship, events, forum, etc.) don't yet use the KPI/empty-state/
  ring classes — this pass scoped to the four dashboards + alumni
  directory specifically.

---

# Pass 3 — closing the gaps pass 2 left open

Additive again, same constraints (no network/Django here, so still no
`migrate`/`runserver`; verified via `py_compile`, `node --check`, and
template-tag balance across the *whole* `templates/portal/` tree, not
just the files touched).

## Fixed

- **`?mark_read=1` moved from GET to POST.** The view now only
  mutates on `request.method == 'POST'`; a GET with that param is
  ignored (falls through to the normal listing) instead of mutating.
  `notifications.html`'s "Mark all read" is now a `<form
  method="post">` with `{% csrf_token %}` instead of a plain `<a
  href="?mark_read=1">`. `premium.js`'s dropdown "Mark all read"
  button now POSTs with the CSRF header (was a bare GET `fetch`,
  which is exactly the prefetch/CSRF risk this was meant to close —
  it wasn't actually fixed in pass 2 despite being listed as a gap).
- **Badge polling.** The bell now polls its own endpoint every 45s
  (skipped while the tab is hidden, via the Page Visibility API) so
  the unread count updates without the user having to click the bell
  or reload. If the dropdown happens to be open when a poll lands, it
  also refreshes the visible list, not just the badge number.

## Wired the premium layer into everything that was still plain

Pass 2 covered the 4 dashboards + alumni directory. This pass covers
the rest:

- `student_directory.html`, `staff_directory.html` — both had **no**
  `{% empty %}` case at all (an empty result rendered a blank grid,
  not even a "no results" message) — added `.empty-state` blocks.
  This is a genuine bug fix, not a style upgrade.
- `company_network.html` — its two card-grid branches (`counts` and
  the `companies` fallback) now use `.kpi-card`/`.kpi-value`/
  `.kpi-label`, plus an `.empty-state` for the case where *both* are
  empty (previously silently rendered nothing).
- `.empty-state` markup replacing a bare `<p>No X.</p>` in:
  `achievements.html`, `announcements.html`, `approvals.html`,
  `connections.html` (both the received and sent lists),
  `event_calendar.html`, `events.html`, `forum_detail.html`,
  `jobs.html`, `mentorship.html`, `mock_interview.html`,
  `notifications.html`, `referrals.html`, `resources.html`,
  `resume_review.html`, `chat.html` (room list).
- `profile.html`'s "no skills" line was deliberately left as plain
  text — it's an inline chip row, not a card grid, and the
  icon+heading empty-state block would look oversized there next to
  its sibling "LinkedIn not added" / "GitHub not added" lines.

## Verified this pass

- `python3 -m py_compile` on every touched `.py` file.
- `node --check` on `premium.js`.
- Template tag balance (`for`/`endfor`, `if`/`endif`, etc.) checked
  across **every** `.html` file under `templates/portal/`, not just
  the ones edited — all balanced.
- Re-confirmed `@require_POST` is used only after its import, by
  scanning line numbers directly rather than assuming — the earlier
  ordering bug (see pass 2 section above) is the kind of mistake that
  could easily recur, so this was checked again rather than trusted.

## What was NOT verified — same honest limit as every prior pass

Still no network, still no Django installed in this sandbox. None of
`migrate`, `runserver`, `collectstatic`, or a real page load have
been run on this code, ever, across all three passes. Test before
production:

1. `python manage.py migrate && python manage.py runserver`.
2. Log in, open Notifications page → click "Mark all read" → confirm
   it's a real form POST (check dev tools Network tab, not just that
   the page redirects) and badge clears.
3. Open the bell dropdown, click "Mark all read" there too → same
   check, via `fetch`/XHR this time.
4. Leave a logged-in tab open, trigger a notification for that user
   from another session/admin action → within ~45s the badge count
   should update on its own, no click or reload needed. Switch tabs
   away and back to confirm polling pauses while hidden (check
   Network tab timing, or just trust the `document.hidden` guard).
5. Visit Student Directory and Staff Directory with filters that
   return zero results → confirm you see a real empty-state message,
   not a blank page.
6. Spot-check a few of the fifteen `.empty-state`-converted templates
   (Jobs, Mentorship, Achievements) with genuinely empty data to
   confirm the icon/heading renders instead of the old plain text.

## Still open after this pass

- Command palette still only searches nav labels client-side — no
  backend/global search across people, jobs, posts, etc.
- No websocket — the 45s poll is a reasonable middle ground, not true
  real-time.
- `.kpi-trend` (up/down/flat trend badges) exists in CSS from pass 1
  but nothing populates it — no view currently computes a
  period-over-period delta to show. Would need new aggregation logic
  in the dashboard views, not just template wiring, so it's out of
  scope for a template-only pass.
- Analytics charts, gamification, and the rest of Part 3/4/5 from the
  original upgrade prompt are still untouched.
