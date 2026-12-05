import asyncio
from sqlalchemy import select, update, func

from app.core.database import async_session_maker
from app.models.job import Job
from app.models.application import Application, Interview
from app.models.candidate import SavedJob


async def archive_all_job_postings() -> None:
    async with async_session_maker() as db:
        jobs_count = (await db.execute(select(func.count(Job.id)))).scalar_one()
        active_count = (
            await db.execute(
                select(func.count(Job.id)).where(Job.status != "ARCHIVED")
            )
        ).scalar_one()
        applications_count = (
            await db.execute(select(func.count(Application.id)))
        ).scalar_one()
        interviews_count = (
            await db.execute(select(func.count(Interview.id)))
        ).scalar_one()
        saved_jobs_count = (
            await db.execute(select(func.count(SavedJob.id)))
        ).scalar_one()

        if active_count:
            await db.execute(
                update(Job)
                .where(Job.status != "ARCHIVED")
                .values(status="ARCHIVED", is_featured=False)
            )
            await db.commit()

        remaining_active = (
            await db.execute(
                select(func.count(Job.id)).where(Job.status != "ARCHIVED")
            )
        ).scalar_one()

        print("VELVORAX job posting cleanup:")
        print(f"  - Jobs found: {jobs_count}")
        print(f"  - Postings changed to ARCHIVED: {active_count}")
        print(f"  - Remaining non-archived postings: {remaining_active}")
        print(f"  - Applications preserved: {applications_count}")
        print(f"  - Interviews preserved: {interviews_count}")
        print(f"  - Saved jobs preserved: {saved_jobs_count}")


if __name__ == "__main__":
    asyncio.run(archive_all_job_postings())
