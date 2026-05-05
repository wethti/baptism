# ADR-0002 — REST-over-JSON for the app, JSON-RPC reserved for staff/admin tools

- **Status:** Accepted
- **Date:** 2026-05-05
- **Deciders:** Lead engineer

## Context

Odoo exposes a JSON-RPC interface that is convenient for internal tooling — it speaks ORM directly and any client with valid credentials can call any model method. That convenience is precisely what makes it the wrong default for a public mobile app:

- JSON-RPC payloads are coupled to Odoo's internal model shape. Any rename of a field on the server becomes a client release.
- Endpoint surface is the entire ORM. There is no good way to constrain "what the app may call" without a layer in front of it.
- Authentication is session-based and assumes browser cookies; mobile is bearer-token shaped.
- There is no machine-readable contract — no OpenAPI, no schema validation we can lint in CI.
- Versioning, deprecation, and field evolution are all unmanaged.

We have two consumers with very different needs: the app (external, untrusted device, narrow surface, evolves on app-store cadence) and staff/admin tooling (internal, trusted, broad surface, evolves continuously).

## Decision

- **App traffic: a custom REST-over-JSON API under `/api/v1/...`.** Bearer-token (JWT) auth. Defined by `api_contracts/openapi.yaml` as the single source of truth. Every endpoint is explicit, narrow, and versioned. Breaking changes require a major version bump.
- **Staff/admin tooling: JSON-RPC is allowed.** Internal scripts, data backfills, ad-hoc admin operations, and Odoo's own web UI all use JSON-RPC. This includes any ad-hoc tool an engineer writes for themselves.
- **No mixing.** The Flutter app does not call JSON-RPC, ever. JSON-RPC handlers are never reused as app endpoints.

## Alternatives considered

- **Pure JSON-RPC for everything, including the app.** Cheapest to start, but every internal model change becomes a client release; surface is impossible to lock down. Rejected.
- **GraphQL.** Buys query flexibility we don't need on a tight, screen-shaped mobile UI. Adds tooling complexity (schema federation, persisted queries, server-side rate-limit and auth complexity). Rejected for v1; can revisit.
- **REST for the app, no JSON-RPC at all (forbid it).** Pure but expensive — staff tooling and one-off admin scripts genuinely benefit from JSON-RPC. Rejected; the boundary "JSON-RPC is fine for staff, never for the app" is enforceable.

## Consequences

**Positive**
- The app↔backend contract is codified, versioned, and lintable. Schema validation can run in CI.
- We can change Odoo internals freely as long as the REST adapters preserve the spec.
- Auth is bearer-token throughout the app, which fits mobile and any future external integration.
- Surface area is bounded; we can review and rate-limit at the controller level.

**Negative / costs**
- Every app endpoint is custom code we own and test, not a freebie from the ORM. Mitigated by keeping the surface tight and reusing schemas in OpenAPI.
- Two concepts to remember: REST-for-app, JSON-RPC-for-staff. Mitigated by making the rule short and putting it in `CLAUDE.md`.

**Implications**
- The `api-contract` subagent owns `openapi.yaml` and authors specs before either engineer implements.
- Flutter clients are generated/typed against the OpenAPI spec; drift between client and spec is a CI failure.
- Internal admin scripts may use JSON-RPC freely, but anything that even smells like app functionality must move to a REST endpoint.
