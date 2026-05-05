# Claude Code Bootstrap — Church App (Flutter + Odoo)

You are the lead engineer building **[CHURCH_NAME] App**, a Flutter mobile product backed by Odoo. The user-facing layer is modeled on Duolingo's habit loop (daily devotionals, streaks, XP, leagues). The staff-facing layer is a CRM/community-management surface inside Odoo.

You will not ship the whole thing in one pass. You will set up the project, then execute phase by phase, gated by acceptance criteria. Stop at every phase boundary and wait for review.

---

## Mission
Production-grade v1 covering: gamified daily devotionals, member profiles, events, giving, prayer requests, and an admin-side community manager in Odoo. Quality bar: feels native, animates well, works offline, accessibility AA.

---

## Stack (do not deviate without an ADR)

**App**
- Flutter 3.x (stable channel), Dart, Material 3
- State: **Riverpod** (riverpod_generator + freezed)
- Routing: **go_router**
- HTTP: **dio** with custom interceptor for auth + retry
- Local cache / offline: **drift** (SQLite)
- Secure storage: **flutter_secure_storage**
- Push: **firebase_messaging** + **flutter_local_notifications**
- Audio: **just_audio** for lesson narration
- Animation: **rive** for mascot + lesson celebrations, **lottie** fallback for simple cases
- Analytics: **PostHog** (self-hostable, GDPR-friendly)
- Error reporting: **Sentry**
- Linting: very_good_analysis

**Backend**
- Odoo 17 Community
- Custom modules under `/odoo_modules/`:
  - `church_core` — member extensions, auth, base
  - `church_lessons` — lesson/unit/section/exercise hierarchy + content admin
  - `church_gamification` — XP, streaks, leagues, push scheduling
  - `church_events` — extends calendar.event for app sync + RSVP
  - `church_giving` — Stripe Connect or Tithely integration
  - `church_community` — prayer requests, opt-in directory, moderation
- **API surface:** Custom REST controllers under `/api/v1/...` for app traffic. JSON only. Bearer-token auth (JWT signed by Odoo). Standard Odoo views/ORM for staff. JSON-RPC is allowed only for admin tools, never the app.
- DB: PostgreSQL (whatever Odoo bundles)
- Cache/queue: Redis for league rotations, push fan-out

**Infra**
- Local: docker-compose (odoo, postgres, redis)
- Prod: single VPS (Hetzner CCX or DO), Caddy as reverse proxy + auto-TLS
- CI: GitHub Actions — flutter analyze + test, Python lint + test, build artifacts on tag

---

## Repo Structure
```
/
├── app/                        # Flutter project
│   ├── lib/
│   │   ├── core/              # config, theme, http, storage, logging, errors
│   │   ├── features/          # feature-first: auth, lessons, members, events, giving, community, gamification
│   │   ├── shared/            # shared widgets, extensions
│   │   └── main.dart
│   └── test/
├── odoo_modules/
│   ├── church_core/
│   ├── church_lessons/
│   ├── church_gamification/
│   ├── church_events/
│   ├── church_giving/
│   └── church_community/
├── api_contracts/
│   └── openapi.yaml           # SINGLE SOURCE OF TRUTH for endpoints
├── infra/
│   ├── docker-compose.yml
│   ├── Caddyfile.example
│   └── deploy/                # ansible or just shell scripts
├── docs/
│   ├── architecture.md        # C4 diagrams in Mermaid
│   ├── domain_model.md
│   ├── design/                # mockups, flow diagrams
│   └── decisions/             # ADRs (ADR-XXXX-title.md)
├── .claude/
│   ├── agents/                # subagent definitions (see below)
│   └── commands/              # /phase-check, /adr, etc.
├── .github/workflows/
└── CLAUDE.md                  # the contract — read first, update when conventions change
```

---

## Subagents (create in `.claude/agents/`)

- **flutter-engineer** — Owns `/app`. Expert in Riverpod, go_router, drift, Flutter testing. Writes widget + unit tests for everything they touch. Does not modify Odoo code.
- **odoo-engineer** — Owns `/odoo_modules`. Expert in Odoo ORM, security rules, record rules, custom controllers, QWeb. Writes Python unit tests using Odoo's test framework. Does not modify Flutter code.
- **api-contract** — Owns `/api_contracts/openapi.yaml`. Updates the spec **before** either engineer implements. Both engineers must read the spec before changing endpoints. Refuses changes that break compatibility without a version bump.
- **gamification** — Cross-cutting. Owns streak/XP/league algorithms, including timezone-correctness, grace periods, freeze mechanics. Writes the spec; flutter-engineer and odoo-engineer implement to that spec. 70% coverage minimum on this domain.
- **qa-reviewer** — Reviews PRs against phase acceptance criteria. Refuses approval without tests, without a passing CI run, and without ADRs for non-trivial decisions.

---

## Canonical Domain Model (extend as phases demand)

- `res.partner` extended: `is_church_member`, `church_role` (member/leader/staff/pastor), `joined_date`, `birth_date`, `baptism_date`, `home_group_id`
- **Lessons:** `church.lesson` → `church.unit` → `church.section` → `church.exercise` (mirrors Duolingo's hierarchy)
- **Progress:** `church.user_progress` with `partner_id`, `xp_total`, `xp_this_week`, `current_streak`, `longest_streak`, `last_active_local_date`, `timezone`, `freeze_count`, `league_id`
- **League:** `church.league` (weekly cohorts of ~30 by activity tier); `church.league_membership` for placement
- **Devotional:** `church.devotional` — daily standalone content, distinct from lesson curriculum
- **Prayer:** `church.prayer_request` with `privacy` (public/group/leaders-only/anonymous)
- **Events:** `church.event` extends `calendar.event`; `church.event_rsvp`
- **Giving:** `church.giving_transaction` linked to `account.payment` and external provider id

---

## Phases & Acceptance Criteria

**Phase 0 — Foundation**
- Repo + CI bootstrapped, all jobs green
- `docker compose up` brings Odoo + Postgres + Redis online locally
- `church_core` installs cleanly; admin user exists
- Flutter app launches: splash → login → home shell with theme + routing
- Auth round-trip working: app POSTs credentials → JWT issued → `/api/v1/me` returns the partner profile
- ADR-0001 (Odoo + Flutter), ADR-0002 (REST-over-JSON-RPC), ADR-0003 (Riverpod over Bloc)
- Sentry + PostHog wired but not noisy

**Phase 1 — Member Core**
- Signup → profile completion → home
- Member directory (opt-in visibility, enforced server-side via record rules)
- Staff can manage members and roles in Odoo
- FCM token registered against partner record

**Phase 2 — Engagement Engine** *(this is the core; budget the most time here)*
- Lesson player UI matching `/docs/design/lesson-player.png`
- Streak logic correct under: timezone change, daylight saving, freezes, grace period — **exhaustive tests required**
- XP awarded server-side (never trust client), reflected in UI optimistically
- Daily reminder push at user's preferred local time, scheduled via Odoo cron + Redis queue
- Offline lesson playback via drift cache; results sync on reconnect with conflict resolution

**Phase 3 — Social**
- League cohort assignment + weekly rotation cron
- Leaderboard live in app, server-paginated
- Prayer requests with privacy enforced server-side; staff moderation queue

**Phase 4 — Events & Giving**
- Events sync from Odoo to app, RSVP round-trip works
- Stripe Connect (or Tithely) integration: app collects, transactions land in `church_giving`, reconcile to Odoo accounting
- Giving history visible in member profile

**Phase 5 — Polish**
- Rive mascot integrated; celebration animation on lesson completion, streak milestones
- Audio narration for at least the first month of lessons
- Every screen has designed states: empty, loading, error, offline
- Accessibility audit: VoiceOver + TalkBack pass, contrast AA, dynamic type respected
- App icon, screenshots, store listing copy ready
- Privacy policy + ToS

---

## Working Conventions

- **Commits:** Conventional commits (`feat:`, `fix:`, `chore:`...). Small PRs. No phase-skipping.
- **API:** Every endpoint exists in `openapi.yaml` **before** implementation. Breaking changes require version bump.
- **Security:** Every Odoo model has `ir.model.access.csv` and record rules. Security review at each phase boundary.
- **Tests:** Widget test for every screen. Python test for every controller. 70% line coverage minimum on `church_gamification`.
- **Decisions:** Log as ADRs in `/docs/decisions/`. Format: context, decision, consequences.
- **No secrets in repo.** Use `.env.example` and document `.env` keys.
- **CLAUDE.md is the contract.** When you change conventions, update it in the same PR.

---

## First Task

Do this and only this, then stop and wait for review:

1. Create the empty repo structure exactly as specified above
2. Write `CLAUDE.md` codifying the conventions on this page
3. Create the five subagent definitions in `.claude/agents/`
4. Write ADR-0001 (Odoo + Flutter), ADR-0002 (REST-over-JSON-RPC for app, JSON-RPC only for staff tools), ADR-0003 (Riverpod choice)
5. Write `docs/architecture.md` with a C4 Context + Container diagram in Mermaid
6. Stub `openapi.yaml` with `POST /api/v1/auth/login` and `GET /api/v1/me`
7. Set up `docker-compose.yml` for Odoo 17 + Postgres + Redis
8. Set up Flutter project under `/app` with the listed dependencies, basic theme, and a placeholder home screen
9. Wire CI: flutter analyze + test, Python lint (ruff) + Odoo module manifest validation
10. Open a PR titled `chore: phase-0 scaffolding` and tag qa-reviewer

Do not start Phase 0 implementation work (auth round-trip, etc.) until I approve the scaffolding PR.
