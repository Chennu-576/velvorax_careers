import os
import sqlite3
import asyncio
import asyncpg

SQLITE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../velvorax_careers.db"))
SUPABASE_URL = "postgresql://postgres.owlrakjcebkorztzerwn:Chensupa%40123@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres"

async def check_columns():
    p_conn = await asyncpg.connect(SUPABASE_URL, timeout=15)
    cols = await p_conn.fetch("SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns WHERE table_schema='public' AND table_name='users' ORDER BY ordinal_position")
    print("Columns in Supabase public.users:")
    for c in cols:
        print(f"  {c['column_name']} | {c['data_type']} | null={c['is_nullable']} | def={c['column_default']}")

    records = await p_conn.fetch("SELECT * FROM public.users LIMIT 5")
    print(f"Sample records count in Supabase public.users: {len(records)}")
    for r in records:
        print("  ", dict(r))

    await p_conn.close()

if __name__ == "__main__":
    asyncio.run(check_columns())
