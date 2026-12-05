import os
import sys
import asyncio
import sqlite3
from datetime import datetime, timezone
from typing import Dict, List, Any, Set
import asyncpg

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../velvorax_careers.db"))
SUPABASE_URL = "postgresql://postgres.owlrakjcebkorztzerwn:Chensupa%40123@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres"

# Strict topological foreign key dependency order
TABLE_MIGRATION_ORDER = [
    "users",
    "countries",
    "states_provinces",
    "districts",
    "mandals_tehsils",
    "cities_towns",
    "postal_codes",
    "job_categories",
    "job_subcategories",
    "companies",
    "recruiter_profiles",
    "candidate_profiles",
    "candidate_resumes",
    "candidate_educations",
    "candidate_experiences",
    "skills",
    "candidate_skills",
    "candidate_certifications",
    "jobs",
    "job_skills",
    "saved_jobs",
    "applications",
    "application_status_history",
    "interviews",
    "recruiter_notes",
    "employer_hiring_requests",
    "hiring_request_status_history",
    "training_programs",
    "training_enrollments",
    "invoices",
    "invoice_items",
    "payments",
    "cms_contents",
    "announcements",
    "platform_settings",
    "audit_logs",
    "notifications",
    "email_verification_tokens",
    "password_reset_tokens"
]

def parse_val(val: Any, data_type: str) -> Any:
    if val is None:
        return None
    if data_type in ("boolean", "bool"):
        if isinstance(val, (int, float)):
            return bool(val)
        if isinstance(val, str):
            return val.lower() in ("true", "1", "t", "yes")
        return bool(val)
    if "timestamp" in data_type or "date" in data_type:
        if isinstance(val, str):
            val_clean = val.strip().replace("Z", "+00:00")
            try:
                dt = datetime.fromisoformat(val_clean)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt
            except Exception:
                try:
                    return datetime.strptime(val_clean, "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=timezone.utc)
                except Exception:
                    try:
                        return datetime.strptime(val_clean, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
                    except Exception:
                        return None
    return val

async def run_reconciliation():
    print("=" * 80)
    print("VELVORAX CAREERS: SUPABASE DATA RECONCILIATION & PRODUCTION MIGRATION")
    print("=" * 80)
    print(f"Source SQLite: {SQLITE_PATH}")
    print(f"Target Supabase: {SUPABASE_URL.split('@')[1]}")
    print("-" * 80)

    s_conn = sqlite3.connect(SQLITE_PATH)
    s_conn.row_factory = sqlite3.Row
    s_cur = s_conn.cursor()

    p_conn = await asyncpg.connect(SUPABASE_URL, timeout=30)

    # 1. Fetch column specifications for target Supabase tables
    target_columns: Dict[str, Dict[str, str]] = {}
    rows = await p_conn.fetch("""
        SELECT table_name, column_name, data_type 
        FROM information_schema.columns 
        WHERE table_schema = 'public'
    """)
    for r in rows:
        tbl = r["table_name"]
        col = r["column_name"]
        dtype = r["data_type"].lower()
        if tbl not in target_columns:
            target_columns[tbl] = {}
        target_columns[tbl][col] = dtype

    # 2. Check and ensure alembic_version table exists
    await p_conn.execute("""
        CREATE TABLE IF NOT EXISTS public.alembic_version (
            version_num VARCHAR(32) NOT NULL PRIMARY KEY
        );
    """)

    # 3. Ensure candidate_profiles has the location FK columns in Supabase
    await p_conn.execute("""
        ALTER TABLE public.candidate_profiles 
        ADD COLUMN IF NOT EXISTS country_id INTEGER REFERENCES public.countries(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS state_id INTEGER REFERENCES public.states_provinces(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS district_id INTEGER REFERENCES public.districts(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS city_id INTEGER REFERENCES public.cities_towns(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS mandal_id INTEGER REFERENCES public.mandals_tehsils(id) ON DELETE SET NULL,
        ADD COLUMN IF NOT EXISTS postal_code_id INTEGER REFERENCES public.postal_codes(id) ON DELETE SET NULL;
    """)

    # 4. Clean up any leftover test records from previous partial attempts in tables with strict unique user constraints
    await p_conn.execute("""
        DELETE FROM public.candidate_profiles;
        DELETE FROM public.email_verification_tokens;
        DELETE FROM public.audit_logs;
    """)

    # Refresh column metadata for candidate_profiles
    cp_cols = await p_conn.fetch("""
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_schema = 'public' AND table_name = 'candidate_profiles'
    """)
    target_columns["candidate_profiles"] = {r["column_name"]: r["data_type"].lower() for r in cp_cols}

    migrated_total = 0

    # 4. Process each table in strict order
    for tbl in TABLE_MIGRATION_ORDER:
        if tbl not in target_columns:
            print(f"Skipping {tbl}: Not present in Supabase schema.")
            continue

        s_cur.execute(f"PRAGMA table_info('{tbl}')")
        sqlite_cols = [c[1] for c in s_cur.fetchall()]
        if not sqlite_cols:
            print(f"Skipping {tbl}: Not present in SQLite.")
            continue

        # Match common columns
        matched_cols = [c for c in sqlite_cols if c in target_columns[tbl]]
        if not matched_cols:
            continue

        cols_query = ", ".join(f'"{c}"' for c in matched_cols)
        s_cur.execute(f'SELECT {cols_query} FROM "{tbl}"')
        records = s_cur.fetchall()
        count = len(records)
        if count == 0:
            print(f"[-] {tbl:<30}: 0 records in SQLite.")
            continue

        # Build ON CONFLICT clause
        col_names = ", ".join(f'"{c}"' for c in matched_cols)
        placeholders = ", ".join(f"${i+1}" for i in range(len(matched_cols)))

        if "id" in matched_cols:
            update_assignments = ", ".join(
                f'"{c}" = EXCLUDED."{c}"' for c in matched_cols if c != "id"
            )
            if update_assignments:
                sql = f'INSERT INTO public."{tbl}" ({col_names}) VALUES ({placeholders}) ON CONFLICT ("id") DO UPDATE SET {update_assignments}'
            else:
                sql = f'INSERT INTO public."{tbl}" ({col_names}) VALUES ({placeholders}) ON CONFLICT ("id") DO NOTHING'
        else:
            sql = f'INSERT INTO public."{tbl}" ({col_names}) VALUES ({placeholders}) ON CONFLICT DO NOTHING'

        # Execute inserts in a single transaction per table
        async with p_conn.transaction():
            batch_data = []
            for row in records:
                row_vals = []
                for c in matched_cols:
                    raw_val = row[c]
                    dtype = target_columns[tbl][c]
                    parsed = parse_val(raw_val, dtype)
                    row_vals.append(parsed)
                batch_data.append(tuple(row_vals))

            await p_conn.executemany(sql, batch_data)

        # Synchronize auto-increment sequence if id exists
        if "id" in matched_cols:
            try:
                await p_conn.execute(f"""
                    SELECT setval(
                        pg_get_serial_sequence('public."{tbl}"', 'id'),
                        COALESCE((SELECT MAX("id") FROM public."{tbl}"), 1),
                        true
                    );
                """)
            except Exception as seq_err:
                pass

        print(f"[+] {tbl:<30}: Reconciled {count} records successfully.")
        migrated_total += count

    # 5. Stamp alembic_version to c1d2e3f4a5b6
    await p_conn.execute("""
        DELETE FROM public.alembic_version;
        INSERT INTO public.alembic_version (version_num) VALUES ('c1d2e3f4a5b6');
    """)
    print("-" * 80)
    print(f"Total SQLite records processed: {migrated_total}")
    print("Alembic migration version stamped to 'c1d2e3f4a5b6'.")
    print("=" * 80)

    await p_conn.close()
    s_conn.close()

if __name__ == "__main__":
    asyncio.run(run_reconciliation())
