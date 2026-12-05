"""
Read-only database audit and PDF vacancy import preview.
Does NOT modify any database records.
"""
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func

from app.core.database import async_session_maker
from app.models.user import User, AuditLog, Notification
from app.models.company import Company, RecruiterProfile
from app.models.job import Job
from app.models.application import Application, Interview
from app.models.candidate import SavedJob
from app.models.finance import Invoice
from app.models.taxonomy import JobCategory


# 17 Roles extracted directly from the supplied 4-page PDF
# Each role produces 2 listings: Fresher (0-1 yrs) and Experienced (2-5+ yrs) -> 34 listings total.
PDF_ROLES = [
    # 1. IT & Software Career Tracks
    {
        "section": "IT & Software Career Tracks",
        "title": "Software Developer",
        "job_type": "IT",
        "category_slugs": ["software-development", "full-stack-development"],
        "description": "Design, build, test and maintain applications and digital platforms. Core technologies: Python, Java, JavaScript, HTML, CSS, React, Node.js, databases, APIs, problem-solving.",
        "skills": ["Python", "Java", "JavaScript", "HTML", "CSS", "React", "Node.js", "APIs"],
        "fresher_salary": (350000.0, 700000.0),
        "exp_salary": (700000.0, 2500000.0),
    },
    {
        "section": "IT & Software Career Tracks",
        "title": "Full Stack Developer",
        "job_type": "IT",
        "category_slugs": ["full-stack-development", "software-development"],
        "description": "Frontend and backend development; build complete web apps, connect databases, develop APIs, ensure performance.",
        "skills": ["Frontend", "Backend", "Databases", "APIs", "Web Development"],
        "fresher_salary": (400000.0, 700000.0),
        "exp_salary": (800000.0, 2500000.0),
    },
    {
        "section": "IT & Software Career Tracks",
        "title": "Artificial Intelligence Engineer",
        "job_type": "IT",
        "category_slugs": ["artificial-intelligence"],
        "description": "Develop intelligent applications using machine learning, NLP and automation technologies.",
        "skills": ["Machine Learning", "NLP", "Automation", "Python", "Artificial Intelligence"],
        "fresher_salary": (500000.0, 1200000.0),
        "exp_salary": (1200000.0, 3500000.0),
    },
    {
        "section": "IT & Software Career Tracks",
        "title": "Cloud Engineer",
        "job_type": "IT",
        "category_slugs": ["devops-and-cloud"],
        "description": "Manage cloud infrastructure, deployment, security and scalability using AWS, Azure and Google Cloud.",
        "skills": ["AWS", "Azure", "Google Cloud", "Cloud Infrastructure", "Security"],
        "fresher_salary": (400000.0, 900000.0),
        "exp_salary": (1000000.0, 3000000.0),
    },
    {
        "section": "IT & Software Career Tracks",
        "title": "Cybersecurity Analyst",
        "job_type": "IT",
        "category_slugs": ["cybersecurity"],
        "description": "Protect systems, applications and information against digital threats.",
        "skills": ["Cybersecurity", "Application Security", "Threat Analysis", "Network Security"],
        "fresher_salary": (450000.0, 800000.0),
        "exp_salary": (800000.0, 2400000.0),
    },
    {
        "section": "IT & Software Career Tracks",
        "title": "Data Analyst",
        "job_type": "IT",
        "category_slugs": ["data-science-and-analytics"],
        "description": "Turn business data into reports and insights for decision-making.",
        "skills": ["Data Analysis", "Reporting", "SQL", "Business Intelligence"],
        "fresher_salary": (400000.0, 750000.0),
        "exp_salary": (700000.0, 1800000.0),
    },
    # 2. Non-IT Career Tracks
    {
        "section": "Non-IT Career Tracks",
        "title": "Business Development Executive",
        "job_type": "NON_IT",
        "category_slugs": ["sales-and-business-development"],
        "description": "Identify customers, communicate services, generate leads, build relationships. Key skills: Communication, negotiation, presentation, CRM.",
        "skills": ["Communication", "Negotiation", "Presentation", "CRM", "Lead Generation"],
        "fresher_salary": (240000.0, 420000.0),
        "exp_salary": (450000.0, 1000000.0),
    },
    {
        "section": "Non-IT Career Tracks",
        "title": "Human Resources Executive",
        "job_type": "NON_IT",
        "category_slugs": ["human-resources"],
        "description": "Recruitment, employee records, onboarding, attendance, engagement.",
        "skills": ["Recruitment", "Onboarding", "Employee Engagement", "HR Operations"],
        "fresher_salary": (240000.0, 480000.0),
        "exp_salary": (450000.0, 900000.0),
    },
    {
        "section": "Non-IT Career Tracks",
        "title": "Digital Marketing Executive",
        "job_type": "NON_IT",
        "category_slugs": ["digital-marketing"],
        "description": "Online growth via SEO, social media, advertising, content marketing.",
        "skills": ["SEO", "Social Media", "Advertising", "Content Marketing"],
        "fresher_salary": (240000.0, 420000.0),
        "exp_salary": (450000.0, 1000000.0),
    },
    {
        "section": "Non-IT Career Tracks",
        "title": "Customer Support Executive",
        "job_type": "NON_IT",
        "category_slugs": ["customer-support-and-operations"],
        "description": "Answer customer questions, resolve issues, maintain satisfaction via email, chat and support channels.",
        "skills": ["Customer Support", "Email Support", "Chat Support", "Issue Resolution"],
        "fresher_salary": (180000.0, 350000.0),
        "exp_salary": (350000.0, 650000.0),
    },
    {
        "section": "Non-IT Career Tracks",
        "title": "Operations Executive",
        "job_type": "NON_IT",
        "category_slugs": ["customer-support-and-operations"],
        "description": "Coordinate daily activities, maintain records, monitor workflows.",
        "skills": ["Operations", "Record Management", "Workflow Monitoring", "Coordination"],
        "fresher_salary": (250000.0, 480000.0),
        "exp_salary": (500000.0, 1000000.0),
    },
    {
        "section": "Non-IT Career Tracks",
        "title": "Lead Generation Executive",
        "job_type": "NON_IT",
        "category_slugs": ["sales-and-business-development"],
        "description": "Identify prospects through research, online platforms, databases and business communication.",
        "skills": ["Lead Generation", "Prospect Research", "Databases", "Business Communication"],
        "fresher_salary": (200000.0, 360000.0),
        "exp_salary": (360000.0, 700000.0),
    },
    # 3. Artificial Intelligence & Automation Roles
    {
        "section": "Artificial Intelligence & Automation Roles",
        "title": "AI Engineer",
        "job_type": "IT",
        "category_slugs": ["artificial-intelligence"],
        "description": "Develop intelligent systems and integrate AI into business applications.",
        "skills": ["Artificial Intelligence", "AI Integration", "Python", "System Design"],
        "fresher_salary": (500000.0, 1200000.0),
        "exp_salary": (1200000.0, 3500000.0),
    },
    {
        "section": "Artificial Intelligence & Automation Roles",
        "title": "Machine Learning Engineer",
        "job_type": "IT",
        "category_slugs": ["artificial-intelligence"],
        "description": "Build ML models that identify patterns and generate predictions.",
        "skills": ["Machine Learning", "Python", "Predictive Modeling", "Data Science"],
        "fresher_salary": (600000.0, 1200000.0),
        "exp_salary": (1200000.0, 3500000.0),
    },
    {
        "section": "Artificial Intelligence & Automation Roles",
        "title": "Data Scientist",
        "job_type": "IT",
        "category_slugs": ["data-science-and-analytics", "artificial-intelligence"],
        "description": "Apply statistics, programming and data analysis to complex business problems.",
        "skills": ["Statistics", "Python", "Data Analysis", "Machine Learning"],
        "fresher_salary": (500000.0, 1000000.0),
        "exp_salary": (1200000.0, 3000000.0),
    },
    {
        "section": "Artificial Intelligence & Automation Roles",
        "title": "AI Automation Specialist",
        "job_type": "IT",
        "category_slugs": ["artificial-intelligence"],
        "description": "Create workflows automating repetitive business activities with AI tools and integrations.",
        "skills": ["AI Tools", "Workflow Automation", "API Integrations"],
        "fresher_salary": (350000.0, 650000.0),
        "exp_salary": (700000.0, 1800000.0),
    },
    {
        "section": "Artificial Intelligence & Automation Roles",
        "title": "NLP Engineer",
        "job_type": "IT",
        "category_slugs": ["artificial-intelligence"],
        "description": "Develop technologies that let computers understand and process human language.",
        "skills": ["NLP", "Python", "Machine Learning", "Language Models"],
        "fresher_salary": (600000.0, 1100000.0),
        "exp_salary": (1200000.0, 3000000.0),
    },
]


def build_pdf_vacancies_preview(deadline: datetime):
    items = []
    for role in PDF_ROLES:
        for tier in ("Fresher", "Experienced"):
            is_fresher = tier == "Fresher"
            sal_min, sal_max = role["fresher_salary"] if is_fresher else role["exp_salary"]
            items.append(
                {
                    "title": f"{role['title']} ({tier})",
                    "job_type": role["job_type"],
                    "employment_type": "Full-time",
                    "work_arrangement": "Remote",
                    "country": "India",
                    "experience_level": "Fresher" if is_fresher else "Mid-level",
                    "experience_min_years": 0.0 if is_fresher else 2.0,
                    "experience_max_years": 1.0 if is_fresher else 5.0,
                    "salary_min": sal_min,
                    "salary_max": sal_max,
                    "salary_currency": "INR",
                    "openings": 1,
                    "application_deadline": deadline.isoformat(),
                    "status": "PENDING_APPROVAL",
                    "category_slugs": role["category_slugs"],
                    "skills": role["skills"],
                    "description": role["description"],
                }
            )
    return items


async def run_audit_and_preview():
    now = datetime.now(timezone.utc)
    deadline = now + timedelta(days=182)
    preview = build_pdf_vacancies_preview(deadline)

    async with async_session_maker() as db:
        job_status_rows = (
            await db.execute(select(Job.status, func.count(Job.id)).group_by(Job.status))
        ).all()
        total_jobs = sum(c for _, c in job_status_rows)
        non_archived_jobs = sum(c for st, c in job_status_rows if st != "ARCHIVED")
        apps_count = (await db.execute(select(func.count(Application.id)))).scalar_one()
        interviews_count = (await db.execute(select(func.count(Interview.id)))).scalar_one()
        saved_count = (await db.execute(select(func.count(SavedJob.id)))).scalar_one()
        users_count = (await db.execute(select(func.count(User.id)))).scalar_one()
        companies_count = (await db.execute(select(func.count(Company.id)))).scalar_one()
        recruiters_count = (await db.execute(select(func.count(RecruiterProfile.id)))).scalar_one()
        invoices_count = (await db.execute(select(func.count(Invoice.id)))).scalar_one()
        notifications_count = (await db.execute(select(func.count(Notification.id)))).scalar_one()
        audit_count = (await db.execute(select(func.count(AuditLog.id)))).scalar_one()
        velvorax_co = (
            await db.execute(select(Company.id, Company.name).where(Company.slug == "velvorax-software-solutions"))
        ).first()
        categories = (await db.execute(select(JobCategory))).scalars().all()

    print("=== READ-ONLY DATABASE AUDIT ===")
    print(f"Users: {users_count} | Companies: {companies_count} | Recruiters: {recruiters_count}")
    print(f"Total Jobs: {total_jobs} | To Archive (non-ARCHIVED): {non_archived_jobs}")
    for st, c in job_status_rows:
        print(f"  - Job status {st}: {c}")
    print(f"Preserved Historical Records: Applications={apps_count}, Interviews={interviews_count}, SavedJobs={saved_count}, Invoices={invoices_count}, Notifications={notifications_count}, AuditLogs={audit_count}")
    print(f"Target Company: {velvorax_co.name if velvorax_co else 'MISSING (velvorax-software-solutions)'}")
    print(f"Categories in DB: {len(categories)}")
    print(f"\n=== PDF IMPORT PREVIEW ({len(preview)} listings, all PENDING_APPROVAL, Remote - India, 1 opening each, deadline {deadline.date().isoformat()}) ===")
    for idx, item in enumerate(preview, 1):
        print(
            f"{idx:02d}. {item['title']} | {item['job_type']} | "
            f"INR {int(item['salary_min']):,}-{int(item['salary_max']):,} | "
            f"{item['experience_min_years']}-{item['experience_max_years']} yrs | "
            f"Cats={item['category_slugs']} | Status={item['status']}"
        )


if __name__ == "__main__":
    asyncio.run(run_audit_and_preview())
