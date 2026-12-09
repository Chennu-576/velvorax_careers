# VELVORAX Careers Location Audit

Audit date: 2026-12-08

## Scope and access

This is a source-level audit. `backend/.env.example` contains only a placeholder database URL, and no live Supabase/PostgreSQL credentials or connected database session are available in this workspace. Live table contents, record counts, deployed Alembic revision, and production foreign-key state therefore remain unverified. No database was changed.

## Schema and code findings

- `countries` stores country identity and active status; `states_provinces.country_id` references it.
- `districts.state_id` references `states_provinces`.
- `cities_towns` references `states_provinces` and has a nullable `district_id` (with `ON DELETE SET NULL`).
- `mandals_tehsils` references `districts`, not cities. This matches the existing district-level data model; it cannot accurately express a city-to-mandal relationship without authoritative city/mandal mapping data and a schema change.
- `postal_codes` may reference a city, district, and mandal. Candidate profiles store optional FK IDs for country, state, district, city, mandal, and postal code, plus legacy country/state/city/PIN text fields. The candidate registration payload already sends IDs.
- No recruiter location FKs or company address location FKs were found in the inspected models; recruiter registration retains its existing free-text company location.
- Existing endpoint family is `/api/v1/locations`: countries; states by country; districts by state; cities by state with optional district filtering; mandals by district; and postal codes. These return real DB records. The current registration client loads all state cities first and refetches by district later, with no abort/stale-response protection.
- Indexes exist on most hierarchy foreign keys via `index=True`. The model does not declare composite uniqueness for duplicate names under a parent.
- Seed/import files exist for Andhra Pradesh and general geography, but source inspection shows the AP script uses a hand-maintained subset of towns/mandals. This is not evidence of complete global coverage. Live coverage cannot be counted without DB access.

## Dependencies and risks

Candidate profile IDs reference location IDs individually; preserving those IDs is necessary. Cities and mandals currently have different parents, so presenting a verified city-to-mandal cascade requires reliable data plus a carefully designed migration/backfill. Assigning mandals to cities from the existing district-only list would invent relationships. The US county-equivalent is represented by `districts`, but no guarantee of data completeness is available.

## Minimal approach

Keep the established schema, IDs, APIs, and registration payload. Improve the registration dropdown cascade using the existing parent filters, stale-request cancellation, clear loading/empty/error states, and responsive small-screen spacing. Do not claim complete geographic coverage or change the mandal parent until authoritative mappings and live database inspection are available.
