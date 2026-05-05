# ADR-0001 — Odoo (backend) + Flutter (mobile) as the platform stack

- **Status:** Accepted
- **Date:** 2026-05-05
- **Deciders:** Lead engineer

## Context

We are building a church engagement product with two clearly separated audiences:

1. **Members.** They want a polished, gamified, Duolingo-shaped daily devotional experience. This is a phone-first product. The bar is "feels native, animates well, works offline." Daily push, audio narration, animation, and offline-first behavior all matter.
2. **Staff (pastors, leaders, admins).** They want a CRM-shaped surface to manage members, lessons, events, giving, and prayer. This is an office product. The bar is "powerful, configurable, multi-user, role-aware." Records, views, filters, exports, and audit trails all matter.

The temptation is to build one stack for both. That would be a mistake — the requirements pull in opposite directions. We pick the best stack for each side and accept the integration cost between them.

## Decision

- **Backend / staff surface: Odoo 17 Community.** Member, lesson, event, giving, and prayer state lives in custom Odoo modules. Staff use Odoo's stock UI (extended via QWeb where useful). Odoo gives us out of the box: ORM, access rules, record rules, multi-company structure we can repurpose for multi-church, accounting integration for giving, calendar for events, contacts for members, scheduled actions for cron, and a mature staff UX. Replacing any of those subsystems would cost months.
- **Mobile / member surface: Flutter (stable channel).** Single codebase for iOS + Android, mature animation primitives (Rive, Lottie, implicit animations), strong async/streaming story, and good offline-first libraries (drift). Material 3 is acceptable cross-platform for our audience.
- **Boundary:** the app talks to Odoo over a custom REST API under `/api/v1/...` (see ADR-0002). It does **not** call Odoo's JSON-RPC.

## Alternatives considered

- **Django + React Native or Flutter.** Cleaner code, but we'd reimplement everything Odoo gives us for free — accounting integration alone is a quarter of work. Rejected.
- **Pure Odoo with the mobile experience as a PWA.** Odoo's web UI is not designed for the gamified consumer surface we need; animation, push, audio, and offline-first would all fight the framework. Rejected.
- **React Native instead of Flutter.** Defensible. Flutter wins for us on animation quality (Rive integration, custom paint), single-language consistency (Dart end-to-end on the client), and the dev-loop velocity in `flutter run`. The team's prior experience also points to Flutter.
- **Native iOS + native Android.** Highest quality ceiling, but doubles ongoing maintenance for a small team. Not worth the cost at this stage.

## Consequences

**Positive**
- Staff get a powerful, role-aware admin surface essentially for free, with audit trails, scheduled actions, and accounting wired in.
- Members get a stack that can hit the animation/offline/push bar.
- Each side can evolve at its own pace; the contract between them is the OpenAPI spec.

**Negative / costs**
- We carry two stacks, two CI pipelines, two test cultures (Python/Odoo and Dart/Flutter). Mitigated by clear ownership (subagents) and a strict spec contract.
- Odoo has its own opinions about how things work; fighting them is expensive. Mitigated by treating Odoo modules as the source of staff truth and not bending Odoo into mobile-shaped problems.
- The REST controllers are custom code we own — not freebies from Odoo. Mitigated by keeping the API surface tight and codified in `api_contracts/openapi.yaml`.

**Implications**
- Custom Odoo modules belong under `/odoo_modules/`, one per bounded context.
- The Flutter app does not know about Odoo internals. It only knows the OpenAPI contract.
- All staff workflows route through Odoo, including gamification administration; the app never exposes admin controls.
