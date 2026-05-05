# ADR-0003 — Riverpod (with riverpod_generator + freezed) as the Flutter state-management layer

- **Status:** Accepted
- **Date:** 2026-05-05
- **Deciders:** Lead engineer

## Context

The app has several characteristics that pressure the state layer:

- **Heavy async + reactive surface.** Streaks, XP, league standings, prayer feeds, push events. Many providers depend on auth state, on cached drift queries, and on remote calls.
- **Optimistic UI.** XP and streak animations need to fire on tap and reconcile to server-authoritative state on response (see ADR-0001 / gamification spec).
- **Offline-first.** Drift-backed providers must layer on top of remote ones cleanly.
- **Feature-first organization.** Each feature (`auth`, `lessons`, `members`, `events`, `giving`, `community`, `gamification`) owns its providers; we don't want a single global state graph.
- **Testability.** Providers must be straightforward to override in widget and unit tests.

We need a state-management approach that handles compositional async dependencies, supports test overrides cleanly, and has low ceremony per provider so that adding a new screen doesn't require boilerplate.

## Decision

- **Riverpod**, with `riverpod_generator` for codegen and `freezed` for immutable state types and union types.
- One provider per concern, scoped to a feature folder where possible. Cross-feature providers live in `lib/core/`.
- `AsyncValue` is the default return shape for anything that loads.
- Tests override providers via `ProviderScope(overrides: [...])`.

## Alternatives considered

- **Bloc / flutter_bloc.** Mature, widely understood, strong conventions. Costs: a lot of boilerplate per state machine, and the event-state pattern is heavy for the many simple async reads we have. Composing `Bloc`s that depend on each other is awkward; Riverpod composes naturally. Rejected for our shape.
- **Provider (the original `package:provider`).** Simpler but lacks first-class async, scoping, and family/parameterized providers. We'd reinvent half of Riverpod ourselves. Rejected.
- **GetX.** Convenient but pulls routing, DI, and state into one package with surprising globals. Doesn't match the explicit, testable boundaries we want. Rejected.
- **Plain `setState` + `InheritedWidget`.** Fine for a smaller app. Not workable here given the cross-feature async graph. Rejected.

## Consequences

**Positive**
- Async composition is natural: `final x = ref.watch(authProvider); final y = ref.watch(profileProvider(x.userId));`.
- `AsyncValue` makes loading/error/data states explicit at the type level, which lines up with the "every screen has empty/loading/error/offline" rule.
- Test overrides are clean. We can swap remote providers for fakes in widget tests without touching the widget.
- `riverpod_generator` removes provider declaration boilerplate. `freezed` removes `copyWith`/equality boilerplate for state types.

**Negative / costs**
- Codegen step. `build_runner` must run on schema changes; CI guards against drift.
- Riverpod has multiple historical APIs (legacy `StateNotifier`, generator-based `Notifier`/`AsyncNotifier`). We standardize on the generator-based modern API to avoid mixed styles.
- Newer than Bloc; engineers joining from a Bloc background pay a small ramp-up cost.

**Implications**
- `pubspec.yaml` includes `flutter_riverpod`, `riverpod_annotation`, `riverpod_generator`, `freezed`, `freezed_annotation`, `json_annotation`, `build_runner`.
- Every feature has providers under `features/<feature>/providers/` and freezed state types under `features/<feature>/state/`.
- Widget tests use `ProviderScope` with explicit overrides. Provider unit tests use `ProviderContainer`.
