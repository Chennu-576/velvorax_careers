# VELVORAX Careers Geographic Location Data Audit

## Latest implementation work (2026-12-09)

**Status: local data/import package and application safeguards are prepared; live geographic import and production verification are incomplete.** This section supersedes the earlier environment-only attempt below.

### Local geographic package

Downloaded and checksummed GeoNames country dumps for AU, CA, DE, IN, AE, GB, US, plus `admin1CodesASCII.txt`, `admin2Codes.txt`, `cities1000.zip`, and the provider README. Singapore uses the URA/OneMap planning hierarchy. Current AP district names/codes use the AEPOS government register; Telangana uses its state portal. The source manifest records retrieval dates, version, license, source URL and limitations; `geographic_data/derived_manifest.json` hashes the generated CSV/SQL deliverables.

| Country | States / provinces / regions | District / equivalent | City/town source rows | India local-subdivision rows |
|---|---:|---:|---:|---:|
| Australia | 8 | 540 | 3,730 | — |
| Canada | 13 | 1,641 | 2,891 | — |
| Germany | 16 | 400 | 7,741 | — |
| India | 36 | 765 | 6,729 | 5,633 |
| Singapore | 5 | 55 | 0 | — |
| UAE | 7 | 28 | 33 | — |
| United Kingdom | 4 | 185 | 4,640 | — |
| United States | 51 | 3,143 | 17,283 | — |
| **Total** | **140** | **6,757** | **43,047** | **5,633** |

India coverage prepared: all 28 states and 8 UT rows; AP 28 districts (including Markapuram and Polavaram); Telangana 33 districts. The AP/Telangana district lists are enumerated in [geographic_data/coverage_report.md](/C:/Users/lenovo/.gemini/antigravity/scratch/velvorax-careers/geographic_data/coverage_report.md). India has 5,633 GeoNames ADM3 subdivision candidates outside AP/Telangana. Current official LGD subdistrict data was not downloaded, and the AP/Telangana city/subdivision rows are omitted rather than linked to stale district parents. City rows use GeoNames `cities1000`, so they are a populated-place subset rather than every settlement. Singapore has planning regions/areas but no city rows because no verified place-to-area relationship was available.

Local validation found no normalized duplicate states, districts under parent, cities under district, or subdivisions under district, and every included child has a source parent. The builder excluded 449 city rows without eligible parent/name data and 36 rows with an unresolved administrative parent. These are checks on the local package only. The generated [import SQL](/C:/Users/lenovo/.gemini/antigravity/scratch/velvorax-careers/geographic_data/import_locations.sql) preserves the schema, inserts parents first, resolves IDs by ISO2 and normalized parent/name, and aborts on unmatched existing Andhra Pradesh districts or inactive source matches. [Preview SQL](/C:/Users/lenovo/.gemini/antigravity/scratch/velvorax-careers/geographic_data/preview_import.sql) reports planned inserts and those conflicts.

### Application and verification

- `backend/app/api/locations.py`: reject invalid/inactive parents with 404, reject state/district mismatches, filter inactive parents and prevent city/state parent leakage. Existing paths and response models remain compatible.
- `backend/app/api/auth.py`: validate supplied active location IDs and parent relationships before creating the candidate user/profile; validate city, subdivision, and postal-code relationships.
- `frontend/app/register/page.tsx`: retained independent city/subdivision selections and stale-request cancellation; district labels now reflect the selected country, and India-only mandal/tehsil/taluk options are not requested for other countries. The existing location-ID payload fields remain as before.
- Local checks passed: geography package/API tests plus existing location tests (13 passed), Python compile check, TypeScript `--noEmit`, and production frontend build. The production build skips its own type validation; standalone TypeScript checking passed.
- No live API calls, real registration/profile round-trip, live duplicate/orphan checks, import preview against Supabase, or post-import API checks were possible. The configured DB still cannot be reached from this workspace, and no recoverable backup was verified. Therefore **0 database rows were changed**; database existing/preserved/inserted counts remain unknown.
- No schema migration was created or executed. No database schema or candidate location-ID field changed.

### Remaining limits and schema note

The current schema stores parent IDs and names but no administrative-type or source-ID/version fields. Frontend labels use country-specific display text, while the DB cannot retain the distinction between a Canadian census division, German Kreis, UK local authority, etc. No schema change was made; the smallest backward-compatible future extension would be nullable `administrative_type` columns on the administrative-level tables and source/version metadata columns (or a separate provenance table). That requires an approved migration and is not needed to run the current schema-compatible import. `cities_towns.district_id` also lacks an index in the SQLAlchemy model even though the registration API filters on it; with this city volume, a non-destructive index migration is a justified performance follow-up, but none was created or applied.

The import is not complete/current for production: the government LGD export is still missing; India subdistrict coverage is incomplete; AP legacy records may block the transaction until child relationships are reconciled; Singapore city associations are absent; and some GeoNames country ADM2 terminology needs national-register validation. See [geographic_data/IMPORT_INSTRUCTIONS.md](/C:/Users/lenovo/.gemini/antigravity/scratch/velvorax-careers/geographic_data/IMPORT_INSTRUCTIONS.md) before any execution.

## Prior first implementation attempt (2026-12-09)

The supplied final implementation prompt was followed as far as the available, protected environment permits. No geographic records were modified and no migration was created or run.

### Database write gate

- The configured application database is PostgreSQL on the app's Supabase project (`aws-1-ap-northeast-1.pooler.supabase.com`, database `postgres`). Credentials were not printed.
- A fresh read-only connection from this environment failed with `WinError 5: Access is denied` during network connection. `pg_dump` and `pg_restore` are not installed, and the workspace contains no verified database backup (the existing backup folder contains only an unrelated invoice JSON).
- Therefore the target could not be connected to for fresh identity/count checks, and no recoverable backup could be created and verified. The required pre-write safeguards are unmet. No insert, correction, or other database write was attempted.

### Current authoritative count discrepancy

The supplied specification requests 26 Andhra Pradesh districts. Current Government of Andhra Pradesh sources retrieved on 2026-12-09 report **28** districts, including Markapuram and Polavaram. The AEPOS government portal enumerates the 28 district names; APSDMA also describes official `admin.ap_districts_28` and `admin.ap_mandals_688` boundary datasets. The district-specific Kadapa government site independently describes YSR Kadapa as one of the state's 28 districts. Consequently, a current import must not be limited to 26 or use the older Andhra Pradesh seed list as-is. Sources: [AEPOS district register](https://aepos.ap.gov.in/smartepos/index.jsp), [APSDMA administrative-boundary source](https://apsdmagis.ap.gov.in/weather-watch/index.html), [YSR Kadapa District government page](https://kadapa.ap.gov.in/about-district/). Retrieved 2026-12-09.

The National Portal of India currently lists 28 states and 8 union territories (including Delhi under UT); this supports the requested 36 top-level India entries. Telangana's official portal confirms 33 districts. Sources: [National Portal of India states and UTs](https://www.india.gov.in/calendar), [Telangana district register](https://www.telangana.gov.in/about/districts/). Retrieved 2026-12-09.

The Government of India's Local Government Directory catalog identifies monthly-updated state and district datasets and points to the LGD portal. It is a suitable authoritative source to obtain and freeze the India dataset before import: [OGD Local Government Directory catalog](https://data.gov.in/catalog/local-government-directory-lgd). This session did not retrieve a complete versioned LGD export, nor complete versioned official/recognized administrative division datasets for the other seven countries. No partial or manually reconstructed dataset was imported.

### Verification and completion status

- Fresh database counts, backup/recovery verification, API calls against the database, and live registration dropdown checks could not be completed because the configured database connection was denied and no backup tooling was available. The prior read-only audit below remains historical evidence dated 2026-12-08; it is not represented as a fresh verification.
- Frontend TypeScript check passed (`tsc --noEmit`). The production Next.js build passed. The build reported that its own type validation was skipped, so TypeScript was checked separately.
- Backend location/schema tests passed: `python -m pytest tests/test_email_and_locations.py -q` (5 passed; deprecation warnings only).
- Candidate registration payload was not changed in this attempt; its live API flow and actual location ID submission were not exercised against the configured database.
- No import script or geographic data file was added: without a complete frozen dataset and verified database baseline, such an artifact would not meet the prompt's requirement for verified data and a preview of actual changes.
- Application/frontend files were not changed during this implementation attempt. The working tree already contained modifications to `frontend/app/register/page.tsx` and untracked audit reports when inspected; those existing changes were preserved.
- Completion remains pending: restore permitted read-only/write connectivity to the intended application database, provide/install PostgreSQL backup/restore tooling, create and verify a recoverable backup, and obtain frozen authoritative administrative datasets (including current 28-district Andhra Pradesh data) for all supported geographies. Then generate a parent-ID-aware preview before any transactional import.

Audit date: 2026-12-08

## Scope and method

The configured application database was reachable. Database checks were run in read-only PostgreSQL transactions using `SELECT` statements only. The existing location route handlers were also invoked with a read-only session to compare returned records with their backing tables. No migration, import, or data/schema mutation was run. No application files were changed for this investigation.

## Database counts

| Table | Rows | Active | Inactive |
|---|---:|---:|---:|
| `countries` | 8 | 8 | 0 |
| `states_provinces` | 25 | 25 | 0 |
| `districts` | 36 | 36 | 0 |
| `cities_towns` | 130 | 130 | 0 |
| `mandals_tehsils` | 181 | 181 | 0 |
| `postal_codes` | 9 | N/A (no `is_active` column) | N/A |

All eight country rows are active and are returned by the countries endpoint. No inactive location records were found in the five tables with an `is_active` column.

### Country records

The database contains these supported countries (all active): Australia, Canada, Germany, India, Singapore, United Arab Emirates, United Kingdom, and United States.

### India states/provinces

All 10 rows linked to India are active and have `country_id = 1`, matching the India country record:

Andhra Pradesh, Delhi, Gujarat, Karnataka, Kerala, Maharashtra, Tamil Nadu, Telangana, Uttar Pradesh, and West Bengal.

The National Portal of India lists 28 states and 8 union territories. Compared with that reference, 19 states and 7 union territories are absent from the database:

- States: Arunachal Pradesh, Assam, Bihar, Chhattisgarh, Goa, Haryana, Himachal Pradesh, Jharkhand, Madhya Pradesh, Manipur, Meghalaya, Mizoram, Nagaland, Odisha, Punjab, Rajasthan, Sikkim, Tripura, Uttarakhand.
- Union territories: Andaman and Nicobar Islands, Chandigarh, Dadra and Nagar Haveli and Daman and Diu, Jammu and Kashmir, Ladakh, Lakshadweep, Puducherry.

This comparison uses the National Portal of India’s current state/UT list: [India.gov.in — States and Union Territories](https://www.india.gov.in/calendar).

### Telangana districts

The Telangana row is active and has `country_id = 1`. Its five active district rows all reference `state_id = 1` (Telangana): Hyderabad, Medchal-Malkajgiri, Rangareddy, Sangareddy, and Warangal.

The Telangana State Portal identifies 33 districts. The following 28 names from that list are absent from the database: Adilabad, Bhadradri Kothagudem, Hanumakonda, Jagtial, Jangaon, Jayashankar Bhupalpally, Jogulamba Gadwal, Kamareddy, Karimnagar, Khammam, Kumuram Bheem, Mahabubabad, Mahabubnagar, Mancherial, Medak, Mulugu, Nagarkurnool, Nalgonda, Narayanpet, Nirmal, Nizamabad, Peddapalli, Rajanna Sircilla, Siddipet, Suryapet, Vikarabad, Wanaparthy, and Yadadri Bhuvanagiri. Reference: [Telangana State Portal — Districts](https://www.telangana.gov.in/about/districts/).

The Andhra Pradesh state row currently has 26 districts in the database. This report did not independently audit those names against an official Andhra Pradesh district register.

### State and district coverage by country

Active state/province row counts: Australia 2, Canada 2, Germany 2, India 10, Singapore 1, United Arab Emirates 2, United Kingdom 2, United States 4.

District counts by state are sparse: India’s 26 Andhra Pradesh districts, 5 Telangana districts, and 1 each for Delhi, Karnataka, Maharashtra, and Tamil Nadu; all other state/province rows currently have zero districts. This indicates further incomplete coverage beyond India, although expected district totals for every country were not checked against country-specific official datasets.

## Relationships, nulls, and duplicates

- State `country_id`, district `state_id`, city `state_id`, and mandal `district_id` required-parent columns had no null values.
- There were zero orphan state-to-country, district-to-state, city-to-state, city-to-district, mandal-to-district, or postal-code-to-location references.
- `cities_towns.district_id` is nullable by schema; 13 city/town rows have no district. Those rows cannot be returned for any district-specific city request.
- Optional postal-code parent IDs were null on some rows: 3 without a district and 5 without a mandal. No postal row had a non-null invalid parent.
- No duplicate groups were found for country names or for normalized child names under the relevant parent (case-insensitive, trimmed-name checks; postal codes checked on their locality and parent fields).
- Database foreign keys exist for the hierarchy: states→countries, districts→states, cities→states and optional districts, mandals→districts, and postal codes→city/district/mandal.
- All inspected state and district parent IDs reference existing rows. The India states all reference the India row; all 26 Andhra Pradesh districts reference Andhra Pradesh, and all five Telangana districts reference Telangana. Country/state parent assignments outside these inspected India relationships were not compared against official country datasets. A valid FK confirms that a parent row exists, not that every geography name is current or assigned to the correct real-world administrative area.

## API audit and database comparison

Existing endpoints are defined in `backend/app/api/locations.py` (countries around line 78, states around line 124, districts around line 158, mandals around line 192, cities around line 226) and are reused without changes:

| Request behavior | API result | Matching database rows |
|---|---:|---:|
| `GET /api/v1/locations/countries` | 8 active countries | 8 active countries |
| `GET /api/v1/locations/states/1` (India ID) | 10 active states/provinces | 10 active India rows |
| `GET /api/v1/locations/districts/1` (Telangana ID) | 5 active districts | 5 active Telangana rows |

The route handlers were called directly with real database sessions rather than through an externally hosted HTTP server. Per-district endpoint results for Telangana also matched the corresponding active rows: city counts were Hyderabad 1, Medchal-Malkajgiri 1, Rangareddy 0, Sangareddy 0, Warangal 0; mandal counts were 3, 4, 2, 0, and 0 respectively.

The country endpoint filters only on `Country.is_active` (and an optional region parameter, which registration does not send). State, district, city, and mandal queries filter by active status and the supplied parent ID. These hierarchy endpoints have no pagination or result limit. The only inspected location limit is the unrelated postal-code endpoint’s 100-row limit. Thus, no API pagination or restrictive query is hiding the missing India/Telangana rows; the corresponding rows are absent from the tables. All rows that exist for India and Telangana are active.

## Frontend behavior

`frontend/app/register/page.tsx` (fetch effects around lines 67–138, payload around lines 163–174, dropdown mapping around lines 300–360) uses the real country records and IDs; it does not contain hardcoded geographic arrays or apply a local state/district filter. It maps every returned country, state, district, city, and mandal item into its respective dropdown.

- Country selection requests `/locations/states/{country_id}`.
- State selection requests `/locations/districts/{state_id}`.
- District selection independently requests `/locations/cities?district_id={district_id}` and `/locations/mandals?district_id={district_id}`.
- Changing country/state/district resets downstream selections. City changes do not clear mandal; mandal changes do not clear city.
- The candidate payload still sends `country_id`, `state_id`, `district_id`, `city_id`, `mandal_id`, and `postal_code_id` as IDs.

No additional frontend filtering explains the small India or Telangana lists. The frontend faithfully displays the incomplete API results.

## Root cause

**Verified cause: incomplete database geographic coverage.** The API counts match the active database counts for India and Telangana, and the frontend does not further filter the returned lists. Therefore the missing India states/UTs and Telangana districts are absent in the configured database, not hidden by API filters or frontend logic.

## Alembic and profile schema

The configured database reports Alembic revision `f8a1b2c3d4e5`. Migration `c1d2e3f4a5b6` is an ancestor of that revision, so the location-FK migration has been applied. All six candidate profile columns exist as nullable integers and their foreign keys point to the expected location tables: `country_id`→`countries.id`, `state_id`→`states_provinces.id`, `district_id`→`districts.id`, `city_id`→`cities_towns.id`, `mandal_id`→`mandals_tehsils.id`, and `postal_code_id`→`postal_codes.id`. These columns and FK targets agree with the SQLAlchemy `CandidateProfile` model and the migration definition.

The repository’s latest migration file is `9c7d5e1f2a3b` (WhatsApp integration), whose parent is `f8a1b2c3d4e5`; the configured database is one revision behind the repository head. This is unrelated to location coverage. No migration was run.

## Files and endpoints inspected

- `backend/app/models/location.py`
- `backend/app/api/locations.py`
- `backend/app/models/candidate.py`
- `backend/app/schemas/auth.py`
- `backend/alembic/versions/c1d2e3f4a5b6_add_location_fks_to_candidate_profiles.py`
- `backend/alembic/versions/9c7d5e1f2a3b_add_whatsapp_integration.py`
- `frontend/app/register/page.tsx`
- `/api/v1/locations/countries`
- `/api/v1/locations/states/{country_id}`
- `/api/v1/locations/districts/{state_id}`
- `/api/v1/locations/cities?district_id=...`
- `/api/v1/locations/mandals?district_id=...`

## Restrictions honored

All database work was read-only. No application behavior, migration, schema, or record was changed. This report documents the coverage gap; it does not propose or perform a data import or fix.
