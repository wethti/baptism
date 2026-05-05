# CLAUDE.md — The Contract

This file is the source of truth for working conventions in this repo. Read it first. Update it in the same PR whenever a convention changes.

The full mission statement, stack rationale, phase plan, and acceptance criteria live in `claude_code_bootstrap.md`. This document is the operational distillation: what to do day-to-day.

---

## Stack (do not deviate without an ADR)

**App** — Flutter 3.x stable, Dart, Material 3. State: Riverpod (riverpod_generator + freezed). Routing: go_router. HTTP: dio. Local cache: drift. Secure storage: flutter_secure_storage. Push: firebase_messaging + flutter_local_notifications. Audio: just_audio. Animation: rive (mascot/celebrations), lottie (simple). Analytics: PostHog. Errors: Sentry. Lints: very_good_analysis.

**Backend** — Odoo 17 Community. Custom modules under `odoo_modules/` (`church_core`, `church_lessons`, `church_gamification`, `church_events`, `church_giving`, `church_community`). REST controllers under `/api/v1/...` for the app, JWT bearer auth. JSON-RPC only for staff/admin tooling (see ADR-0002). Postgres + Redis.

**Infra** — Local: docker-compose (odoo, postgres, redis). Prod: single VPS, Caddy + auto-TLS. CI: GitHub Actions.

---

## Repo layout

```
/app                    Flutter project (lib/core, lib/features/<feature>, lib/shared)
/odoo_modules           One Odoo module per bounded context
/api_contracts          openapi.yaml — single source of truth for app endpoints
/infra                  docker-compose.yml, Caddyfile.example, deploy/
/docs                   architecture.md, domain_model.md, design/, decisions/
/.claude                agents/, commands/
/.github/workflows      CI
```

Feature-first organization in Flutter: each feature owns its widgets, providers, models, and tests. `core/` holds wiring (config, theme, http, storage, logging, errors). `shared/` is genuinely cross-feature widgets only — when in doubt it belongs in a feature.

---

## API contract

- Every app endpoint lives in `api_contracts/openapi.yaml` **before** implementation. The spec is authored by the `api-contract` subagent.
- Both the Flutter and Odoo engineers read the spec before changing endpoints.
- Breaking changes require a version bump and an ADR.
- App traffic is REST-over-JSON, bearer-token auth. JSON-RPC is reserved for staff/admin tools (ADR-0002).

---

## Security

- Every Odoo model declares `ir.model.access.csv` and record rules. No model ships without them.
- Secrets never enter the repo. Use `.env.example` and document keys.
- Every phase boundary includes a security review. The `qa-reviewer` subagent refuses approval for PRs that skip access rules or expose endpoints without auth.
- XP, streaks, league placement, and giving totals are server-authoritative. The client may render optimistic state but must never compute the canonical value.

---

## Tests

- **Flutter:** widget test for every screen; unit tests for providers and any non-trivial logic. `flutter analyze` and `flutter test` both gate CI.
- **Odoo:** Python unit tests using Odoo's test framework for every controller and any non-trivial model method. `ruff` + manifest validation gate CI.
- **Gamification:** `church_gamification` carries a 70% line-coverage minimum. Streak/XP/league math has exhaustive tests covering timezone changes, DST, freeze use, and grace periods.

---

## Decisions

- Non-trivial decisions are logged as ADRs under `docs/decisions/` using the format `ADR-XXXX-kebab-title.md`.
- Each ADR captures: context, decision, consequences. Status field at the top: Proposed / Accepted / Superseded.
- Don't backfill ADRs for choices already encoded in this file — only for genuine new decisions.

---

## Commits & PRs

- Conventional Commits: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`, `test:`. Imperative mood, lowercase subject.
- Small PRs. No phase-skipping. A PR that touches Flutter and Odoo together must justify the bundling in its description.
- The PR description states which phase + acceptance criteria the change advances, links the relevant ADRs, and lists the tests that prove it.
- `qa-reviewer` is tagged on every PR. It will refuse without tests, without a green CI, and without ADRs for non-trivial decisions.

---

## Subagents

Defined under `.claude/agents/`. Use the right one for the surface:

- `flutter-engineer` — owns `/app`. Riverpod, go_router, drift, Flutter testing. Doesn't touch Odoo.
- `odoo-engineer` — owns `/odoo_modules`. Odoo ORM, security, controllers, QWeb. Doesn't touch Flutter.
- `api-contract` — owns `openapi.yaml`. Updates the spec before either engineer implements; refuses incompatible changes without a version bump.
- `gamification` — cross-cutting. Owns streak/XP/league algorithms and the spec the engineers implement against.
- `qa-reviewer` — reviews PRs against the phase acceptance criteria.

---

## Phase discipline

Phase plan and acceptance criteria are in `claude_code_bootstrap.md`. Do not start a phase until the previous phase's PR is approved. Within a phase, prefer many small PRs over one monolithic one.

When this contract changes — when stack, layout, conventions, or process shift — update `CLAUDE.md` in the same PR.
