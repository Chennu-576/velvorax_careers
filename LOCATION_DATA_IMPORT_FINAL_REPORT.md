# Location Data Import Final Report

**Final status: PARTIALLY COMPLETE**

The database import and critical integrity verification succeeded. End-to-end browser registration verification remains pending.

## Database Identity

- Project reference: `owlrakjcebkorztzerwn`
- Supabase project host: session pooler for the configured project
- Database: `postgres`
- Database version: PostgreSQL 17.12
- Connection verification: successful through the configured pooler

## Backup

A public-schema custom-format backup was created and its SHA-256 checksum was recorded in `SUPABASE_PRE_IMPORT_BACKUP_REPORT.md`. It was successfully restored into an isolated local PostgreSQL database after applying compatibility placeholders for Supabase-specific parameters and roles.

## Fresh Live Audit

| Table | Before |
|---|---:|
| countries | 8 |
| states_provinces | 25 |
| districts | 36 |
| cities_towns | 130 |
| mandals_tehsils | 181 |
| postal_codes | 9 |

## Post-Import Counts

| Table | Before | Source rows | Matched existing | Newly inserted | After |
|---|---:|---:|---:|---:|---:|
| countries | 8 | 8 | 8 | 0 | 8 |
| states_provinces | 25 | 140 | 22 | 118 | 143 |
| districts | 36 | 6,757 | 35 | 6,722 | 6,760 |
| cities_towns | 130 | 43,047 | 130 | 43,045 | 43,175 |
| mandals_tehsils | 181 | 5,633 | 181 | 5,633 | 5,814 |
| postal_codes | 9 | 9 | 9 | 0 | 9 |

- Active countries: 8
- Active states/provinces: 25
- Active districts: 36
- Active cities/towns: 130
- Active mandals/tehsils: 181
- Candidate profiles: 51
- Normalized duplicate groups: 0
- Hierarchy orphan rows: 0
- Candidate geographic reference orphans: 0

## Preview Results

The live preview used `preview_import.sql`, ran in a transaction, and rolled back:

| Table | Would insert |
|---|---:|
| states/provinces | 118 |
| districts | 6,722 |
| mandals/tehsils | 5,633 |
| cities/towns | 43,045 |

Critical conflict:

| Conflict | Rows |
|---|---:|
| Unmatched existing Andhra Pradesh districts | 0 |
| Inactive source matches | 0 |

The reconciled Andhra Pradesh conflict count was zero in the final preview.

## Andhra Pradesh and Telangana

- Andhra Pradesh before reconciliation: 26 districts
- Source package count: 28 districts
- Reconciled live Andhra Pradesh count: 28 districts
- Legacy district IDs: preserved
- Existing child and candidate relationships: preserved
- Added districts: Markapuram and Polavaram
- Telangana live count: 5 districts
- Source package count: 33 districts
- Telangana source-preview conflicts: no unmatched existing Telangana conflict and no inactive match

No AP or Telangana reconciliation or data rename was performed.

## Integrity and Verification

- Normalized duplicate groups: 0
- State/country, district/state, city/state, city/district, mandal/district, and postal parent orphans: 0
- Candidate geographic reference orphans: 0
- Candidate profiles: 51
- Existing postal-code records: 9, unchanged
- Import transaction: committed
