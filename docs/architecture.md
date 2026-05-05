# Architecture

A high-level view of the system using the [C4 model](https://c4model.com/). This document is the contract for component-level decisions; deeper details belong in the relevant module or feature folder.

## C1 — System Context

```mermaid
C4Context
    title System Context — Baptism Church App

    Person(member, "Member", "Uses the mobile app for daily devotionals, lessons, prayer, events, and giving.")
    Person(staff, "Staff / Pastor / Leader", "Uses Odoo to manage members, content, events, and community.")

    System(churchApp, "Baptism Platform", "Flutter mobile app + Odoo backend offering gamified discipleship and church-management tooling.")

    System_Ext(stripe, "Stripe Connect / Tithely", "Payment provider for giving.")
    System_Ext(fcm, "Firebase Cloud Messaging", "Push notifications.")
    System_Ext(sentry, "Sentry", "Error reporting.")
    System_Ext(posthog, "PostHog", "Product analytics.")

    Rel(member, churchApp, "Lessons, prayer, events, giving — via mobile app")
    Rel(staff, churchApp, "Manages members, content, community — via Odoo web UI")
    Rel(churchApp, stripe, "Charges, transfers, reconciliation")
    Rel(churchApp, fcm, "Daily reminders, milestone notifications")
    Rel(churchApp, sentry, "Error events from app + backend")
    Rel(churchApp, posthog, "Product analytics events")
```

## C2 — Containers

```mermaid
C4Container
    title Container Diagram — Baptism Platform

    Person(member, "Member")
    Person(staff, "Staff / Pastor / Leader")

    System_Boundary(platform, "Baptism Platform") {
        Container(app, "Mobile App", "Flutter (iOS, Android)", "Member-facing experience: lessons, streaks, leagues, prayer, events, giving. Drift-backed offline cache.")
        Container(odoo, "Odoo 17", "Python / PostgreSQL", "Custom modules: church_core, church_lessons, church_gamification, church_events, church_giving, church_community. Hosts staff web UI and the REST API.")
        ContainerDb(pg, "PostgreSQL", "Database", "Primary store: members, lessons, progress, leagues, events, giving, prayer.")
        ContainerDb(redis, "Redis", "Cache + queue", "League rotation queue, push fan-out, ephemeral counters.")
        Container(caddy, "Caddy", "Reverse proxy", "TLS termination, routing, rate limiting.")
    }

    System_Ext(stripe, "Stripe Connect / Tithely")
    System_Ext(fcm, "Firebase Cloud Messaging")
    System_Ext(sentry, "Sentry")
    System_Ext(posthog, "PostHog")

    Rel(member, app, "Uses", "iOS / Android")
    Rel(staff, caddy, "Uses Odoo web UI", "HTTPS")
    Rel(app, caddy, "REST /api/v1/*", "HTTPS, JWT bearer")
    Rel(caddy, odoo, "Proxies app + staff traffic", "HTTP (internal)")
    Rel(odoo, pg, "Reads/writes", "SQL")
    Rel(odoo, redis, "Queues, schedules, caches", "Redis protocol")
    Rel(odoo, stripe, "Server-side payment ops", "HTTPS")
    Rel(odoo, fcm, "Push fan-out", "HTTPS (Admin SDK)")
    Rel(app, sentry, "Errors, performance", "HTTPS")
    Rel(app, posthog, "Events", "HTTPS")
    Rel(odoo, sentry, "Errors", "HTTPS")
    Rel(odoo, posthog, "Server-side events", "HTTPS")
```

## Notes

- **Auth.** App authenticates via `POST /api/v1/auth/login`, receives a JWT, and presents it on every authenticated call. Staff authenticate via Odoo's web session (Caddy → Odoo cookies). The two paths are separate; the app never touches Odoo session cookies.
- **API surface.** App ↔ Odoo speaks REST-over-JSON only (ADR-0002). Any JSON-RPC traffic is staff/admin tooling. The OpenAPI spec at `api_contracts/openapi.yaml` is canonical.
- **Server authority.** XP, streaks, league placement, and giving totals are computed in `church_gamification` / `church_giving` and surfaced to the app read-only. The app may render optimistic state but never sends a canonical value.
- **Offline.** The app uses drift-backed local storage for lessons and recent progress. On reconnect, queued writes (lesson completions, RSVPs, prayer posts) sync via REST.
- **Push.** Reminders are scheduled by Odoo cron, fanned out via Redis-backed workers, delivered via FCM.
- **Deployment.** Single VPS for v1: Caddy fronts Odoo, Postgres and Redis run alongside. docker-compose handles local; production uses the same compose layout under a process supervisor.
