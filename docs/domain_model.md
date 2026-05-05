# Domain Model

Canonical domain entities for the Baptism platform. Extend as phases land. The authoritative shape lives in Odoo models; this document is the reading-room view.

## Member (`res.partner` extended)

- `is_church_member` — boolean
- `church_role` — enum: `member` | `leader` | `staff` | `pastor`
- `joined_date` — date
- `birth_date` — date
- `baptism_date` — date
- `home_group_id` — many2one to a home-group/small-group record (added in Phase 1)
- `timezone` — IANA tz name; required for streak calculations

## Curriculum

```
church.lesson
   └── church.unit
         └── church.section
               └── church.exercise
```

Mirrors a Duolingo-style hierarchy. `church.lesson` is the curriculum-level container; `church.devotional` is a separate, daily, standalone content type.

## Progress (`church.user_progress`)

- `partner_id` — fk to member
- `xp_total`, `xp_this_week`
- `current_streak`, `longest_streak`
- `last_active_local_date` — date in user's local tz at the time of activity
- `timezone` — captured per progress row to handle tz changes
- `freeze_count`
- `league_id` — fk to current league cohort

## Leagues

- `church.league` — weekly cohort, ~30 members grouped by activity tier
- `church.league_membership` — placement record linking a member to a league for a specific week

Rotation runs as a weekly Odoo cron, fanning out via Redis-queued workers.

## Devotional (`church.devotional`)

Daily standalone content distinct from lesson curriculum. One devotional per day.

## Prayer (`church.prayer_request`)

- `partner_id` — author
- `body`
- `privacy` — enum: `public` | `group` | `leaders_only` | `anonymous`
- `status` — enum: `open` | `answered` | `archived`
- Privacy is enforced server-side via record rules; the app never decides what a user can see.

## Events

- `church.event` extends `calendar.event` with church-specific metadata
- `church.event_rsvp` — partner ↔ event with response state and optional plus-ones

## Giving

- `church.giving_transaction` — links to `account.payment` and an external provider id (Stripe / Tithely)
- Server is authoritative for totals. The app surfaces history; it never computes balances.

## Cross-cutting notes

- All money values are stored in minor units (cents) plus an ISO-4217 currency code. Never floats.
- All dates that participate in streak math carry a timezone alongside them; UTC-only storage is not enough.
- All user-generated content (prayer requests, profile bios) flows through Odoo's moderation queue before public visibility, configurable per content type.
