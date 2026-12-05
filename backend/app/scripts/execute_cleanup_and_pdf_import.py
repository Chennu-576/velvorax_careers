"""
Execute approved cleanup (archive all old job postings while preserving all
applications, interviews, saved jobs, invoices, notifications, and audit logs)
and import the 34 new PDF vacancies with status=PENDING_APPROVAL.
"""
import asyncio
import re
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, update, func

from app.core.database import async_session_maker
from app.models.user import AuditLog
from app.models.company import Company
from app.models.job import Job, JobSkill
from app.models.application import Application, Interview
from app.models.candidate import SavedJob
from app.models.taxonomy import JobCategory
from app.scripts.audit_and_preview_pdf_import import build_pdf_vacancies_preview


def _slugify(title: str, suffix: str) -> str:
    base = title.lower().replace(" ", "-").replace("/", "-").replace("&", "and")
    base = re.sub(r"[^a-z0-9\-]", "", base)
    base = re.sub(r"-+", "-", base).strip("-")
    return f"{base}-{suffix}"


async def execute_cleanup_and_import() -> None:
    now = datetime.now(timezone.utc)
    deadline = now + timedelta(days=182)
    vacancies = build_pdf_vacancies_preview(deadline)

    async with async_session_maker() as db:
        # 1. Archive old jobs (preserving all historical records)
        non_archived_count = (
            await db.execute(select(func.count(Job.id)).where(Job.status != "ARCHIVED"))
        ).scalar_one()
        if non_archived_count:
            await db.execute(
                update(Job)
                .where(Job.status != "ARCHIVED")
                .values(status="ARCHIVED", is_featured=False, updated_at=now)
            )

        # 2. Resolve target company (VELVORAX Software Solutions)
        company = (
            await db.execute(
                select(Company).where(Company.slug == "velvorax-software-solutions")
            )
        ).scalar_one_or_none()
        if not company:
            company = (await db.execute(select(Company).order_by(Company.id.asc()))).scalars().first()
        if not company:
            raise RuntimeError("No company found in database to associate imported vacancies.")

        # 3. Map categories by slug
        categories = (await db.execute(select(JobCategory))).scalars().all()
        cat_by_slug = {c.slug: c for c in categories}
        default_it_cat = next((c for c in categories if c.category_type == "IT"), None)
        default_non_it_cat = next((c for c in categories if c.category_type == "NON_IT"), None)

        # 4. Insert 34 PDF vacancies (skip duplicates by exact title + non-ARCHIVED status)
        existing_titles = set(
            (
                await db.execute(select(Job.title).where(Job.status != "ARCHIVED"))
            ).scalars().all()
        )

        created_count = 0
        ts_tag = int(now.timestamp())
        for idx, item in enumerate(vacancies, 1):
            if item["title"] in existing_titles:
                continue

            category = None
            for slug in item["category_slugs"]:
                if slug in cat_by_slug:
                    category = cat_by_slug[slug]
                    break
            if not category:
                category = default_it_cat if item["job_type"] == "IT" else default_non_it_cat
            if not category:
                raise RuntimeError(f"No matching category found for {item['title']}")

            job = Job(
                title=item["title"],
                slug=_slugify(item["title"], f"{ts_tag}-{idx}"),
                company_id=company.id,
                category_id=category.id,
                job_type=item["job_type"],
                employment_type=item["employment_type"],
                work_arrangement=item["work_arrangement"],
                experience_level=item["experience_level"],
                experience_min_years=item["experience_min_years"],
                experience_max_years=item["experience_max_years"],
                salary_min=item["salary_min"],
                salary_max=item["salary_max"],
                salary_currency=item["salary_currency"],
                is_salary_negotiable=False,
                country=item["country"],
                description=item["description"],
                openings=item["openings"],
                application_deadline=deadline,
                status="PENDING_APPROVAL",
                is_featured=False,
                views_count=0,
                applications_count=0,
            )
            db.add(job)
            await db.flush()

            for skill_name in item["skills"]:
                db.add(JobSkill(job_id=job.id, skill_name=skill_name, is_required=True))
            created_count += 1

        db.add(
            AuditLog(
                user_id=None,
                action="ARCHIVE_OLD_JOBS_AND_IMPORT_PDF_VACANCIES",
                resource="JOBS",
                details=(
                    f"Archived {non_archived_count} old job postings and imported "
                    f"{created_count} new PDF vacancies (PENDING_APPROVAL)."
                ),
            )
        )
        await db.commit()

        apps_preserved = (await db.execute(select(func.count(Application.id)))).scalar_one()
        interviews_preserved = (await db.execute(select(func.count(Interview.id)))).scalar_one()
        saved_preserved = (await db.execute(select(func.count(SavedJob.id)))).scalar_one()

    print("Cleanup and PDF import completed:")
    print(f"  - Old jobs archived: {non_archived_count}")
    print(f"  - New PDF vacancies created (PENDING_APPROVAL): {created_count}")
    print(f"  - Applications preserved: {apps_preserved}")
    print(f"  - Interviews preserved: {interviews_preserved}")
    print(f"  - Saved jobs preserved: {saved_preserved}")


if __name__ == "__main__":
    asyncio.run(execute_cleanup_and_import())
