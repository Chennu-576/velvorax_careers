# Supabase Pre-Import Backup Report

- Project reference: `owlrakjcebkorztzerwn`
- Database: `postgres`
- Database user: application pooler user
- Connection: session pooler, PostgreSQL 17.12
- Backup timestamp: `2026-12-09T07:04:40Z`
- Scope: public application schema
- Dump format: PostgreSQL custom format, gzip compression 9
- Backup file: `backups/supabase/pre_geographic_import/velvorax_public_20261209T070440Z.dump`
- SHA-256: `28f6eb3699a1d29fa0ec97e02b2985733cacf01e21b76e1ca0bcffb441f570ce`
- Size: 323,011 bytes
- Restore test: successful in an isolated PostgreSQL 18 local cluster
- Restored geography counts: countries 8, states 25, districts 36, cities 130, mandals 181, postal codes 9
- Supabase managed schemas excluded: `auth`, `storage`, `realtime`, `vault`, and other managed infrastructure
- Supabase Auth and Storage require separate dashboard/API backup procedures
- Project configuration, secrets, Edge Functions, and storage objects are not included in this dump

## Restore Notes

The custom-format dump contains a Supabase-specific `pg_attver` storage parameter and references Supabase `auth` functions and roles that are not present in a vanilla PostgreSQL cluster. The restore test used a compatibility-filtered SQL export and placeholder Supabase roles/functions. It successfully restored and verified the application `public` schema at the table-count level. These compatibility substitutions do not alter the source dump or production database.
