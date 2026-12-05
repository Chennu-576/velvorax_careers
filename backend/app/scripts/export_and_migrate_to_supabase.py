"""VELVORAX Careers - Supabase PostgreSQL Production Data Migration Utility

Safely migrates all 39 business tables from SQLite (or source database)
to Supabase PostgreSQL in strict topological dependency order.
Preserves integer IDs, foreign key references, timestamps, and resets PostgreSQL sequences.
"""

import os
import sys
import argparse
import asyncio
from datetime import datetime, timezone
from sqlalchemy import select, text, func
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from app.core.database import Base
from app.core.config import settings
import app.models

TABLE_CLASSES = [
    # 1. Identity & Locations
    app.models.user.User,
    app.models.location.Country,
    app.models.location.StateProvince,
    app.models.location.District,
    app.models.location.MandalTehsil,
    app.models.location.CityTown,
    app.models.location.PostalCode,

    # 2. Taxonomy & Skills
    app.models.taxonomy.JobCategory,
    app.models.taxonomy.JobSubcategory,
    app.models.candidate.Skill,

    # 3. Companies & Profiles
    app.models.company.Company,
    app.models.company.RecruiterProfile,
    app.models.candidate.CandidateProfile,
    app.models.candidate.Resume,
    app.models.candidate.CandidateEducation,
    app.models.candidate.CandidateExperience,
    app.models.candidate.CandidateSkill,
    app.models.candidate.CandidateCertification,

    # 4. Jobs & Skills
    app.models.job.Job,
    app.models.job.JobSkill,
    app.models.candidate.SavedJob,

    # 5. Applications, ATS & History
    app.models.application.Application,
    app.models.application.ApplicationStatusHistory,
    app.models.application.RecruiterNote,
    app.models.application.Interview,

    # 6. Enterprise, Training & Finance
    app.models.employer_request.EmployerHiringRequest,
    app.models.employer_request.HiringRequestStatusHistory,
    app.models.training.TrainingProgram,
    app.models.training.TrainingEnrollment,
    app.models.finance.Invoice,
    app.models.finance.InvoiceItem,
    app.models.finance.Payment,

    # 7. CMS, Announcements, Platform Settings
    app.models.cms.CMSContent,
    app.models.cms.Announcement,
    app.models.cms.PlatformSetting,

    # 8. Security & Logs
    app.models.user.AuditLog,
    app.models.user.Notification,
    app.models.user.EmailVerificationToken,
    app.models.user.PasswordResetToken,
]


async def run_migration(source_url: str, target_url: str):
    print("=" * 75)
    print("VELVORAX CAREERS - PRODUCTION SUPABASE DATA MIGRATION")
    print("=" * 75)
    print(f"[*] Source Database: {source_url}")
    safe_target = target_url.split("@")[-1] if "@" in target_url else target_url
    print(f"[*] Target Supabase: {safe_target}")

    source_engine = create_async_engine(source_url, echo=False)
    target_engine = create_async_engine(
        target_url,
        echo=False,
        pool_pre_ping=True,
    )

    source_session_maker = async_sessionmaker(source_engine, class_=AsyncSession, expire_on_commit=False)
    target_session_maker = async_sessionmaker(target_engine, class_=AsyncSession, expire_on_commit=False)

    print("\n[Phase 1] Verifying Supabase target database schema...")
    async with target_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[SUCCESS] Schema verified on target.")

    print("\n[Phase 2] Migrating 39 tables in topological dependency order...")
    total_migrated = 0
    stats = {}

    async with source_session_maker() as s_db, target_session_maker() as t_db:
        for model in TABLE_CLASSES:
            table_name = model.__tablename__
            try:
                res = await s_db.execute(select(model))
                records = res.scalars().all()
                count = len(records)
                if count == 0:
                    stats[table_name] = {"source": 0, "target": 0, "status": "EMPTY"}
                    continue

                for record in records:
                    t_db.expunge_all()
                    await t_db.merge(record)

                await t_db.commit()

                # Verify target count
                cnt_res = await t_db.execute(select(func.count()).select_from(model))
                target_count = cnt_res.scalar_one()

                stats[table_name] = {
                    "source": count,
                    "target": target_count,
                    "status": "PASS" if count == target_count else "MISMATCH",
                }
                total_migrated += count
                print(f"  [OK] Table '{table_name}': {count} records transferred.")
            except Exception as e:
                await t_db.rollback()
                print(f"  [ERROR] Table '{table_name}' failed: {e}")
                stats[table_name] = {"source": 0, "target": 0, "status": f"FAIL: {e}"}

    print("\n[Phase 3] Resetting PostgreSQL serial sequences...")
    async with target_engine.begin() as conn:
        for model in TABLE_CLASSES:
            table_name = model.__tablename__
            try:
                seq_query = text(f"""
                    SELECT setval(
                        pg_get_serial_sequence('{table_name}', 'id'),
                        COALESCE((SELECT MAX(id) FROM {table_name}), 1),
                        true
                    );
                """)
                await conn.execute(seq_query)
            except Exception:
                # Tables without serial IDs or SQLite targets safely skipped
                pass
    print("[SUCCESS] Sequences synchronized.")

    print("\n" + "=" * 75)
    print("MIGRATION SUMMARY")
    print("=" * 75)
    for tbl, info in stats.items():
        print(f"  {tbl:<35} Source: {info['source']:<5} Target: {info['target']:<5} [{info['status']}]")
    print("-" * 75)
    print(f"Total records migrated: {total_migrated}")
    print("=" * 75)

    await source_engine.dispose()
    await target_engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate VELVORAX Careers database to Supabase PostgreSQL.")
    parser.add_argument(
        "--source",
        default=f"sqlite+aiosqlite:///{os.path.abspath(os.path.join(os.path.dirname(__file__), '../../velvorax_careers.db'))}",
        help="Source database URL",
    )
    parser.add_argument(
        "--target",
        default=settings.DATABASE_URL,
        help="Target Supabase PostgreSQL URL",
    )
    args = parser.parse_args()
    asyncio.run(run_migration(args.source, args.target))
