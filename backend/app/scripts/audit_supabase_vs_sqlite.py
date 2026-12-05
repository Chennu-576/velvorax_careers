import os
import sys
import asyncio
import sqlite3
import asyncpg

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../velvorax_careers.db"))
SUPABASE_URL = "postgresql://postgres.owlrakjcebkorztzerwn:Chensupa%40123@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres"

def print_table(headers, rows):
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, val in enumerate(row):
            col_widths[i] = max(col_widths[i], len(str(val)))
    header_str = " | ".join(f"{h:<{col_widths[i]}}" for i, h in enumerate(headers))
    sep_str = "-+-".join("-" * col_widths[i] for i in range(len(headers)))
    print(header_str)
    print(sep_str)
    for row in rows:
        print(" | ".join(f"{str(val):<{col_widths[i]}}" for i, val in enumerate(row)))

async def audit():
    s_conn = sqlite3.connect(SQLITE_PATH)
    s_cur = s_conn.cursor()
    s_cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    sqlite_tables = sorted([r[0] for r in s_cur.fetchall()])

    p_conn = await asyncpg.connect(SUPABASE_URL, timeout=15)
    pg_table_rows = await p_conn.fetch("SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
    pg_tables = set([r["table_name"] for r in pg_table_rows])

    all_tables = sorted(list(set(sqlite_tables).union(pg_tables)))

    report_rows = []
    total_sqlite = 0
    total_pg = 0

    for tbl in all_tables:
        s_count = 0
        if tbl in sqlite_tables:
            try:
                s_count = s_cur.execute(f'SELECT count(*) FROM "{tbl}"').fetchone()[0]
                if tbl != "alembic_version":
                    total_sqlite += s_count
            except Exception:
                s_count = "ERR"

        p_count = 0
        if tbl in pg_tables:
            try:
                p_count = await p_conn.fetchval(f'SELECT count(*) FROM "{tbl}"')
                if tbl != "alembic_version":
                    total_pg += p_count
            except Exception as e:
                p_count = f"ERR"

        missing = 0
        extra = 0
        status = "MATCH"
        if isinstance(s_count, int) and isinstance(p_count, int):
            if s_count > p_count:
                missing = s_count - p_count
                status = "MISSING_DATA" if p_count > 0 else "NOT_MIGRATED"
            elif p_count > s_count:
                extra = p_count - s_count
                status = "EXTRA_DATA"
            elif s_count == 0 and p_count == 0:
                status = "EMPTY"
        elif tbl not in pg_tables:
            status = "TABLE_MISSING_IN_PG"
        elif tbl not in sqlite_tables:
            status = "TABLE_ONLY_IN_PG"

        schema_status = "EXISTS" if tbl in pg_tables else "MISSING"

        report_rows.append([
            tbl,
            s_count,
            p_count,
            missing,
            extra,
            schema_status,
            status
        ])

    print("=" * 105)
    print("VELVORAX CAREERS: SQLITE VS SUPABASE POSTGRESQL AUDIT REPORT")
    print("=" * 105)
    headers = ["Table Name", "SQLite Count", "Supabase Count", "Missing Records", "Extra Records", "Schema Status", "Migration Status"]
    print_table(headers, report_rows)
    print("-" * 105)
    print(f"Total SQLite Tables: {len(sqlite_tables)} | Total Supabase Tables: {len(pg_tables)}")
    print(f"Total SQLite Records (excl alembic): {total_sqlite} | Total Supabase Records (excl alembic): {total_pg}")
    print("=" * 105)

    await p_conn.close()
    s_conn.close()

if __name__ == "__main__":
    asyncio.run(audit())
