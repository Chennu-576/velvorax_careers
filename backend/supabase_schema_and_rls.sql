

-- 1. Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ==============================================================================
-- DOMAIN 1: AUTHENTICATION, USERS & AUDIT LOGS
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.users (
    id SERIAL PRIMARY KEY,
    supabase_uid VARCHAR(36) UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    role VARCHAR(50) NOT NULL DEFAULT 'CANDIDATE',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_users_id ON public.users(id);
CREATE INDEX IF NOT EXISTS ix_users_email ON public.users(email);
CREATE INDEX IF NOT EXISTS ix_users_role ON public.users(role);
CREATE INDEX IF NOT EXISTS ix_users_supabase_uid ON public.users(supabase_uid);

CREATE TABLE IF NOT EXISTS public.audit_logs (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    resource VARCHAR(100) NOT NULL,
    details TEXT,
    ip_address VARCHAR(50),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_audit_logs_id ON public.audit_logs(id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON public.audit_logs(action);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON public.audit_logs(created_at);

CREATE TABLE IF NOT EXISTS public.notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    type VARCHAR(50) NOT NULL DEFAULT 'INFO',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    action_url VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_notifications_id ON public.notifications(id);
CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON public.notifications(user_id);

CREATE TABLE IF NOT EXISTS public.email_verification_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    token_hash VARCHAR(128) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    is_used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_email_verification_tokens_id ON public.email_verification_tokens(id);
CREATE INDEX IF NOT EXISTS ix_email_verification_tokens_user_id ON public.email_verification_tokens(user_id);
CREATE INDEX IF NOT EXISTS ix_email_verification_tokens_token_hash ON public.email_verification_tokens(token_hash);
CREATE INDEX IF NOT EXISTS ix_email_verification_tokens_is_used ON public.email_verification_tokens(is_used);

CREATE TABLE IF NOT EXISTS public.password_reset_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    token_hash VARCHAR(128) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    is_used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_id ON public.password_reset_tokens(id);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_user_id ON public.password_reset_tokens(user_id);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_token_hash ON public.password_reset_tokens(token_hash);
CREATE INDEX IF NOT EXISTS ix_password_reset_tokens_is_used ON public.password_reset_tokens(is_used);

-- ==============================================================================
-- DOMAIN 2: COMPANIES & RECRUITER PROFILES
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    slug VARCHAR(255) NOT NULL UNIQUE,
    logo_url VARCHAR(500),
    website VARCHAR(255),
    gstin VARCHAR(15),
    cin VARCHAR(21),
    registration_number VARCHAR(100),
    industry VARCHAR(100),
    company_size VARCHAR(50),
    headquarters VARCHAR(255),
    country VARCHAR(100),
    state VARCHAR(100),
    city VARCHAR(100),
    address TEXT,
    description TEXT,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_hiring_partner BOOLEAN NOT NULL DEFAULT FALSE,
    verification_notes TEXT,
    verified_at TIMESTAMPTZ,
    verified_by_user_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_companies_id ON public.companies(id);
CREATE INDEX IF NOT EXISTS ix_companies_name ON public.companies(name);
CREATE INDEX IF NOT EXISTS ix_companies_slug ON public.companies(slug);
CREATE INDEX IF NOT EXISTS ix_companies_is_verified ON public.companies(is_verified);
CREATE INDEX IF NOT EXISTS ix_companies_is_hiring_partner ON public.companies(is_hiring_partner);

CREATE TABLE IF NOT EXISTS public.recruiter_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES public.users(id) ON DELETE CASCADE,
    company_id INTEGER REFERENCES public.companies(id) ON DELETE SET NULL,
    designation VARCHAR(100),
    work_email VARCHAR(255),
    phone VARCHAR(50),
    is_approved BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_recruiter_profiles_id ON public.recruiter_profiles(id);
CREATE INDEX IF NOT EXISTS ix_recruiter_profiles_user_id ON public.recruiter_profiles(user_id);
CREATE INDEX IF NOT EXISTS ix_recruiter_profiles_is_approved ON public.recruiter_profiles(is_approved);

-- ==============================================================================
-- DOMAIN 3: CANDIDATE PROFILES, RESUMES & PORTFOLIO
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.candidate_profiles (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES public.users(id) ON DELETE CASCADE,
    avatar_url VARCHAR(500),
    headline VARCHAR(255),
    summary TEXT,
    country VARCHAR(100),
    state VARCHAR(100),
    city VARCHAR(100),
    address TEXT,
    pin_code VARCHAR(20),
    country_id INTEGER REFERENCES public.countries(id) ON DELETE SET NULL,
    state_id INTEGER REFERENCES public.states_provinces(id) ON DELETE SET NULL,
    district_id INTEGER REFERENCES public.districts(id) ON DELETE SET NULL,
    city_id INTEGER REFERENCES public.cities_towns(id) ON DELETE SET NULL,
    mandal_id INTEGER REFERENCES public.mandals_tehsils(id) ON DELETE SET NULL,
    postal_code_id INTEGER REFERENCES public.postal_codes(id) ON DELETE SET NULL,
    preferred_location VARCHAR(255),
    preferred_job_type VARCHAR(50),
    expected_salary DOUBLE PRECISION,
    salary_currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    experience_years DOUBLE PRECISION DEFAULT 0.0,
    notice_period_days INTEGER DEFAULT 30,
    linkedin_url VARCHAR(255),
    github_url VARCHAR(255),
    portfolio_url VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_candidate_profiles_id ON public.candidate_profiles(id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_user_id ON public.candidate_profiles(user_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_country_id ON public.candidate_profiles(country_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_state_id ON public.candidate_profiles(state_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_district_id ON public.candidate_profiles(district_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_city_id ON public.candidate_profiles(city_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_mandal_id ON public.candidate_profiles(mandal_id);
CREATE INDEX IF NOT EXISTS ix_candidate_profiles_postal_code_id ON public.candidate_profiles(postal_code_id);

CREATE TABLE IF NOT EXISTS public.candidate_resumes (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    original_filename VARCHAR(255) NOT NULL,
    blob_pathname VARCHAR(500) NOT NULL UNIQUE,
    blob_url VARCHAR(1000),
    file_size_bytes INTEGER NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    is_scanned_safe BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_candidate_resumes_id ON public.candidate_resumes(id);
CREATE INDEX IF NOT EXISTS ix_candidate_resumes_candidate_id ON public.candidate_resumes(candidate_id);

CREATE TABLE IF NOT EXISTS public.candidate_educations (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    institution VARCHAR(255) NOT NULL,
    degree VARCHAR(100) NOT NULL,
    field_of_study VARCHAR(150),
    start_date VARCHAR(20),
    end_date VARCHAR(20),
    grade VARCHAR(50),
    description TEXT
);

CREATE INDEX IF NOT EXISTS ix_candidate_educations_id ON public.candidate_educations(id);
CREATE INDEX IF NOT EXISTS ix_candidate_educations_candidate_id ON public.candidate_educations(candidate_id);

CREATE TABLE IF NOT EXISTS public.candidate_experiences (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    company VARCHAR(255) NOT NULL,
    job_title VARCHAR(150) NOT NULL,
    employment_type VARCHAR(50) DEFAULT 'Full-time',
    location VARCHAR(150),
    start_date VARCHAR(20),
    end_date VARCHAR(20),
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    description TEXT
);

CREATE INDEX IF NOT EXISTS ix_candidate_experiences_id ON public.candidate_experiences(id);
CREATE INDEX IF NOT EXISTS ix_candidate_experiences_candidate_id ON public.candidate_experiences(candidate_id);

CREATE TABLE IF NOT EXISTS public.skills (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(100)
);

CREATE INDEX IF NOT EXISTS ix_skills_id ON public.skills(id);
CREATE INDEX IF NOT EXISTS ix_skills_name ON public.skills(name);

CREATE TABLE IF NOT EXISTS public.candidate_skills (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    skill_name VARCHAR(100) NOT NULL,
    proficiency VARCHAR(50) DEFAULT 'Intermediate',
    years_of_experience DOUBLE PRECISION DEFAULT 1.0
);

CREATE INDEX IF NOT EXISTS ix_candidate_skills_id ON public.candidate_skills(id);
CREATE INDEX IF NOT EXISTS ix_candidate_skills_candidate_id ON public.candidate_skills(candidate_id);

CREATE TABLE IF NOT EXISTS public.candidate_certifications (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    issuing_organization VARCHAR(255) NOT NULL,
    issue_date VARCHAR(20),
    expiration_date VARCHAR(20),
    credential_id VARCHAR(100),
    credential_url VARCHAR(500)
);

CREATE INDEX IF NOT EXISTS ix_candidate_certifications_id ON public.candidate_certifications(id);
CREATE INDEX IF NOT EXISTS ix_candidate_certifications_candidate_id ON public.candidate_certifications(candidate_id);

-- ==============================================================================
-- DOMAIN 4: TAXONOMY & GEOGRAPHY
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.job_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL UNIQUE,
    slug VARCHAR(150) NOT NULL UNIQUE,
    category_type VARCHAR(20) NOT NULL DEFAULT 'IT',
    description TEXT,
    icon VARCHAR(100) DEFAULT 'Briefcase',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_job_categories_id ON public.job_categories(id);
CREATE INDEX IF NOT EXISTS ix_job_categories_name ON public.job_categories(name);
CREATE INDEX IF NOT EXISTS ix_job_categories_slug ON public.job_categories(slug);
CREATE INDEX IF NOT EXISTS ix_job_categories_category_type ON public.job_categories(category_type);
CREATE INDEX IF NOT EXISTS ix_job_categories_is_active ON public.job_categories(is_active);

CREATE TABLE IF NOT EXISTS public.job_subcategories (
    id SERIAL PRIMARY KEY,
    category_id INTEGER NOT NULL REFERENCES public.job_categories(id) ON DELETE CASCADE,
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(150) NOT NULL,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    display_order INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_job_subcategories_id ON public.job_subcategories(id);
CREATE INDEX IF NOT EXISTS ix_job_subcategories_category_id ON public.job_subcategories(category_id);
CREATE INDEX IF NOT EXISTS ix_job_subcategories_slug ON public.job_subcategories(slug);
CREATE INDEX IF NOT EXISTS ix_job_subcategories_is_active ON public.job_subcategories(is_active);

CREATE TABLE IF NOT EXISTS public.countries (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    iso2 VARCHAR(2) NOT NULL UNIQUE,
    iso3 VARCHAR(3) NOT NULL UNIQUE,
    phone_code VARCHAR(20) NOT NULL,
    region VARCHAR(50) NOT NULL,
    currency_code VARCHAR(10) NOT NULL DEFAULT 'USD',
    flag_emoji VARCHAR(10),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_countries_id ON public.countries(id);
CREATE INDEX IF NOT EXISTS ix_countries_name ON public.countries(name);
CREATE INDEX IF NOT EXISTS ix_countries_iso2 ON public.countries(iso2);
CREATE INDEX IF NOT EXISTS ix_countries_iso3 ON public.countries(iso3);
CREATE INDEX IF NOT EXISTS ix_countries_region ON public.countries(region);
CREATE INDEX IF NOT EXISTS ix_countries_is_active ON public.countries(is_active);

CREATE TABLE IF NOT EXISTS public.states_provinces (
    id SERIAL PRIMARY KEY,
    country_id INTEGER NOT NULL REFERENCES public.countries(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_states_provinces_id ON public.states_provinces(id);
CREATE INDEX IF NOT EXISTS ix_states_provinces_country_id ON public.states_provinces(country_id);
CREATE INDEX IF NOT EXISTS ix_states_provinces_name ON public.states_provinces(name);

CREATE TABLE IF NOT EXISTS public.districts (
    id SERIAL PRIMARY KEY,
    state_id INTEGER NOT NULL REFERENCES public.states_provinces(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_districts_id ON public.districts(id);
CREATE INDEX IF NOT EXISTS ix_districts_state_id ON public.districts(state_id);
CREATE INDEX IF NOT EXISTS ix_districts_name ON public.districts(name);

CREATE TABLE IF NOT EXISTS public.mandals_tehsils (
    id SERIAL PRIMARY KEY,
    district_id INTEGER NOT NULL REFERENCES public.districts(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_mandals_tehsils_id ON public.mandals_tehsils(id);
CREATE INDEX IF NOT EXISTS ix_mandals_tehsils_district_id ON public.mandals_tehsils(district_id);
CREATE INDEX IF NOT EXISTS ix_mandals_tehsils_name ON public.mandals_tehsils(name);

CREATE TABLE IF NOT EXISTS public.cities_towns (
    id SERIAL PRIMARY KEY,
    state_id INTEGER NOT NULL REFERENCES public.states_provinces(id) ON DELETE CASCADE,
    district_id INTEGER REFERENCES public.districts(id) ON DELETE SET NULL,
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_cities_towns_id ON public.cities_towns(id);
CREATE INDEX IF NOT EXISTS ix_cities_towns_state_id ON public.cities_towns(state_id);
CREATE INDEX IF NOT EXISTS ix_cities_towns_name ON public.cities_towns(name);

CREATE TABLE IF NOT EXISTS public.postal_codes (
    id SERIAL PRIMARY KEY,
    city_id INTEGER REFERENCES public.cities_towns(id) ON DELETE CASCADE,
    district_id INTEGER REFERENCES public.districts(id) ON DELETE SET NULL,
    mandal_id INTEGER REFERENCES public.mandals_tehsils(id) ON DELETE SET NULL,
    pin_code VARCHAR(20) NOT NULL,
    locality_name VARCHAR(150)
);

CREATE INDEX IF NOT EXISTS ix_postal_codes_id ON public.postal_codes(id);
CREATE INDEX IF NOT EXISTS ix_postal_codes_pin_code ON public.postal_codes(pin_code);

-- ==============================================================================
-- DOMAIN 5: JOBS & RECRUITMENT WORKFLOW
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.jobs (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    slug VARCHAR(300) NOT NULL UNIQUE,
    company_id INTEGER NOT NULL REFERENCES public.companies(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL REFERENCES public.job_categories(id) ON DELETE RESTRICT,
    subcategory_id INTEGER REFERENCES public.job_subcategories(id) ON DELETE SET NULL,
    created_by_recruiter_id INTEGER REFERENCES public.recruiter_profiles(id) ON DELETE SET NULL,
    job_type VARCHAR(20) NOT NULL DEFAULT 'IT',
    employment_type VARCHAR(50) NOT NULL DEFAULT 'Full-time',
    work_arrangement VARCHAR(50) NOT NULL DEFAULT 'Remote',
    experience_level VARCHAR(50) NOT NULL DEFAULT 'Mid-level',
    experience_min_years DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    experience_max_years DOUBLE PRECISION,
    salary_min DOUBLE PRECISION,
    salary_max DOUBLE PRECISION,
    salary_currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    is_salary_negotiable BOOLEAN NOT NULL DEFAULT FALSE,
    country VARCHAR(100) NOT NULL DEFAULT 'India',
    state VARCHAR(100),
    city VARCHAR(100),
    address VARCHAR(255),
    pin_code VARCHAR(20),
    remote_eligibility VARCHAR(100) DEFAULT 'Worldwide',
    visa_sponsorship BOOLEAN NOT NULL DEFAULT FALSE,
    description TEXT NOT NULL,
    responsibilities TEXT,
    qualifications TEXT,
    benefits TEXT,
    openings INTEGER NOT NULL DEFAULT 1,
    application_deadline TIMESTAMPTZ,
    status VARCHAR(50) NOT NULL DEFAULT 'PENDING_APPROVAL',
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    rejection_reason TEXT,
    approved_by_admin_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    approved_at TIMESTAMPTZ,
    views_count INTEGER NOT NULL DEFAULT 0,
    applications_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_jobs_id ON public.jobs(id);
CREATE INDEX IF NOT EXISTS ix_jobs_title ON public.jobs(title);
CREATE INDEX IF NOT EXISTS ix_jobs_slug ON public.jobs(slug);
CREATE INDEX IF NOT EXISTS ix_jobs_company_id ON public.jobs(company_id);
CREATE INDEX IF NOT EXISTS ix_jobs_category_id ON public.jobs(category_id);
CREATE INDEX IF NOT EXISTS ix_jobs_subcategory_id ON public.jobs(subcategory_id);
CREATE INDEX IF NOT EXISTS ix_jobs_job_type ON public.jobs(job_type);
CREATE INDEX IF NOT EXISTS ix_jobs_employment_type ON public.jobs(employment_type);
CREATE INDEX IF NOT EXISTS ix_jobs_work_arrangement ON public.jobs(work_arrangement);
CREATE INDEX IF NOT EXISTS ix_jobs_experience_level ON public.jobs(experience_level);
CREATE INDEX IF NOT EXISTS ix_jobs_status ON public.jobs(status);
CREATE INDEX IF NOT EXISTS ix_jobs_is_featured ON public.jobs(is_featured);
CREATE INDEX IF NOT EXISTS ix_jobs_created_at ON public.jobs(created_at);

CREATE TABLE IF NOT EXISTS public.job_skills (
    id SERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
    skill_name VARCHAR(100) NOT NULL,
    is_required BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS ix_job_skills_id ON public.job_skills(id);
CREATE INDEX IF NOT EXISTS ix_job_skills_job_id ON public.job_skills(job_id);

CREATE TABLE IF NOT EXISTS public.saved_jobs (
    id SERIAL PRIMARY KEY,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    job_id INTEGER NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_saved_jobs_candidate_job UNIQUE (candidate_id, job_id)
);

CREATE INDEX IF NOT EXISTS ix_saved_jobs_id ON public.saved_jobs(id);
CREATE INDEX IF NOT EXISTS ix_saved_jobs_candidate_id ON public.saved_jobs(candidate_id);
CREATE INDEX IF NOT EXISTS ix_saved_jobs_job_id ON public.saved_jobs(job_id);

-- ==============================================================================
-- DOMAIN 6: APPLICATIONS, ATS, INTERVIEWS & NOTES
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.applications (
    id SERIAL PRIMARY KEY,
    job_id INTEGER NOT NULL REFERENCES public.jobs(id) ON DELETE CASCADE,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    resume_id INTEGER REFERENCES public.candidate_resumes(id) ON DELETE SET NULL,
    cover_letter TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'APPLIED',
    recruiter_rating INTEGER,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    CONSTRAINT uq_applications_job_candidate UNIQUE (job_id, candidate_id)
);

CREATE INDEX IF NOT EXISTS ix_applications_id ON public.applications(id);
CREATE INDEX IF NOT EXISTS ix_applications_job_id ON public.applications(job_id);
CREATE INDEX IF NOT EXISTS ix_applications_candidate_id ON public.applications(candidate_id);
CREATE INDEX IF NOT EXISTS ix_applications_status ON public.applications(status);
CREATE INDEX IF NOT EXISTS ix_applications_applied_at ON public.applications(applied_at);

CREATE TABLE IF NOT EXISTS public.application_status_history (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES public.applications(id) ON DELETE CASCADE,
    previous_status VARCHAR(50),
    new_status VARCHAR(50) NOT NULL,
    changed_by_user_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_application_status_history_id ON public.application_status_history(id);
CREATE INDEX IF NOT EXISTS ix_application_status_history_application_id ON public.application_status_history(application_id);

CREATE TABLE IF NOT EXISTS public.recruiter_notes (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES public.applications(id) ON DELETE CASCADE,
    recruiter_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_recruiter_notes_id ON public.recruiter_notes(id);
CREATE INDEX IF NOT EXISTS ix_recruiter_notes_application_id ON public.recruiter_notes(application_id);

CREATE TABLE IF NOT EXISTS public.interviews (
    id SERIAL PRIMARY KEY,
    application_id INTEGER NOT NULL REFERENCES public.applications(id) ON DELETE CASCADE,
    scheduled_by_recruiter_id INTEGER NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    interview_type VARCHAR(50) NOT NULL DEFAULT 'Video',
    scheduled_time TIMESTAMPTZ NOT NULL,
    timezone_str VARCHAR(50) NOT NULL DEFAULT 'Asia/Kolkata',
    meeting_link VARCHAR(500),
    location_details VARCHAR(255),
    status VARCHAR(50) NOT NULL DEFAULT 'SCHEDULED',
    feedback TEXT,
    rating INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_interviews_id ON public.interviews(id);
CREATE INDEX IF NOT EXISTS ix_interviews_application_id ON public.interviews(application_id);
CREATE INDEX IF NOT EXISTS ix_interviews_status ON public.interviews(status);

-- ==============================================================================
-- DOMAIN 7: ENTERPRISE REQUESTS, TRAINING, BILLING & CMS
-- ==============================================================================

CREATE TABLE IF NOT EXISTS public.employer_hiring_requests (
    id SERIAL PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    contact_person VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255) NOT NULL,
    phone VARCHAR(50),
    job_title VARCHAR(255) NOT NULL,
    job_category VARCHAR(100),
    vacancies_count INTEGER NOT NULL DEFAULT 1,
    required_skills TEXT,
    experience_range VARCHAR(50),
    job_location VARCHAR(255),
    employment_type VARCHAR(50) DEFAULT 'Full-time',
    salary_range VARCHAR(100),
    job_description TEXT NOT NULL,
    expected_hiring_date VARCHAR(50),
    additional_requirements TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'SUBMITTED',
    converted_job_id INTEGER REFERENCES public.jobs(id) ON DELETE SET NULL,
    admin_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_employer_hiring_requests_id ON public.employer_hiring_requests(id);
CREATE INDEX IF NOT EXISTS ix_employer_hiring_requests_contact_email ON public.employer_hiring_requests(contact_email);
CREATE INDEX IF NOT EXISTS ix_employer_hiring_requests_status ON public.employer_hiring_requests(status);

CREATE TABLE IF NOT EXISTS public.hiring_request_status_history (
    id SERIAL PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES public.employer_hiring_requests(id) ON DELETE CASCADE,
    previous_status VARCHAR(50),
    new_status VARCHAR(50) NOT NULL,
    changed_by_user_id INTEGER REFERENCES public.users(id) ON DELETE SET NULL,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_hiring_request_status_history_id ON public.hiring_request_status_history(id);
CREATE INDEX IF NOT EXISTS ix_hiring_request_status_history_request_id ON public.hiring_request_status_history(request_id);

CREATE TABLE IF NOT EXISTS public.training_programs (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    slug VARCHAR(255) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    category VARCHAR(100),
    skills_covered TEXT,
    training_provider VARCHAR(255) NOT NULL DEFAULT 'VELVORAX Academy',
    instructor VARCHAR(150),
    start_date VARCHAR(50),
    end_date VARCHAR(50),
    duration VARCHAR(100),
    mode VARCHAR(50) NOT NULL DEFAULT 'Online',
    eligibility VARCHAR(255),
    fees DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    available_seats INTEGER NOT NULL DEFAULT 50,
    enrolled_count INTEGER NOT NULL DEFAULT 0,
    enrollment_deadline VARCHAR(50),
    status VARCHAR(50) NOT NULL DEFAULT 'UPCOMING',
    is_published BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_training_programs_id ON public.training_programs(id);
CREATE INDEX IF NOT EXISTS ix_training_programs_slug ON public.training_programs(slug);

CREATE TABLE IF NOT EXISTS public.training_enrollments (
    id SERIAL PRIMARY KEY,
    program_id INTEGER NOT NULL REFERENCES public.training_programs(id) ON DELETE CASCADE,
    candidate_id INTEGER NOT NULL REFERENCES public.candidate_profiles(id) ON DELETE CASCADE,
    enrollment_date TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    status VARCHAR(50) NOT NULL DEFAULT 'ENROLLED',
    progress_percentage INTEGER NOT NULL DEFAULT 0,
    certificate_url VARCHAR(500),
    certificate_number VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_training_enrollments_id ON public.training_enrollments(id);
CREATE INDEX IF NOT EXISTS ix_training_enrollments_program_id ON public.training_enrollments(program_id);
CREATE INDEX IF NOT EXISTS ix_training_enrollments_candidate_id ON public.training_enrollments(candidate_id);

CREATE TABLE IF NOT EXISTS public.invoices (
    id SERIAL PRIMARY KEY,
    invoice_number VARCHAR(50) NOT NULL UNIQUE,
    company_id INTEGER REFERENCES public.companies(id) ON DELETE SET NULL,
    customer_name VARCHAR(255) NOT NULL,
    customer_email VARCHAR(255) NOT NULL,
    billing_address TEXT,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    subtotal DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    tax_amount DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    total_amount DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    status VARCHAR(50) NOT NULL DEFAULT 'DRAFT',
    due_date VARCHAR(50),
    issued_at TIMESTAMPTZ,
    paid_at TIMESTAMPTZ,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now()),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_invoices_id ON public.invoices(id);
CREATE INDEX IF NOT EXISTS ix_invoices_invoice_number ON public.invoices(invoice_number);
CREATE INDEX IF NOT EXISTS ix_invoices_status ON public.invoices(status);

CREATE TABLE IF NOT EXISTS public.invoice_items (
    id SERIAL PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES public.invoices(id) ON DELETE CASCADE,
    description VARCHAR(255) NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    line_total DOUBLE PRECISION NOT NULL DEFAULT 0.0
);

CREATE INDEX IF NOT EXISTS ix_invoice_items_id ON public.invoice_items(id);
CREATE INDEX IF NOT EXISTS ix_invoice_items_invoice_id ON public.invoice_items(invoice_id);

CREATE TABLE IF NOT EXISTS public.payments (
    id SERIAL PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES public.invoices(id) ON DELETE CASCADE,
    transaction_ref VARCHAR(100) NOT NULL UNIQUE,
    payment_provider VARCHAR(50) NOT NULL DEFAULT 'Manual/Wire',
    amount DOUBLE PRECISION NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    status VARCHAR(50) NOT NULL DEFAULT 'SUCCESSFUL',
    payment_method VARCHAR(50),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_payments_id ON public.payments(id);
CREATE INDEX IF NOT EXISTS ix_payments_transaction_ref ON public.payments(transaction_ref);
CREATE INDEX IF NOT EXISTS ix_payments_status ON public.payments(status);

CREATE TABLE IF NOT EXISTS public.cms_contents (
    id SERIAL PRIMARY KEY,
    section_key VARCHAR(100) NOT NULL UNIQUE,
    title VARCHAR(255),
    subtitle VARCHAR(500),
    body TEXT,
    metadata_json TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_cms_contents_id ON public.cms_contents(id);
CREATE INDEX IF NOT EXISTS ix_cms_contents_section_key ON public.cms_contents(section_key);

CREATE TABLE IF NOT EXISTS public.announcements (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    announcement_type VARCHAR(50) NOT NULL DEFAULT 'INFO',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT timezone('utc', now())
);

CREATE INDEX IF NOT EXISTS ix_announcements_id ON public.announcements(id);

CREATE TABLE IF NOT EXISTS public.platform_settings (
    id SERIAL PRIMARY KEY,
    setting_key VARCHAR(100) NOT NULL UNIQUE,
    setting_value TEXT NOT NULL,
    description VARCHAR(255),
    is_public BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS ix_platform_settings_id ON public.platform_settings(id);
CREATE INDEX IF NOT EXISTS ix_platform_settings_setting_key ON public.platform_settings(setting_key);

-- ==============================================================================
-- DOMAIN 8: ROW LEVEL SECURITY (RLS) POLICIES
-- ==============================================================================

-- Enable RLS across all application tables
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_resumes ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_educations ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_experiences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.candidate_certifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.recruiter_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.job_skills ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.job_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.job_subcategories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.saved_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cms_contents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.announcements ENABLE ROW LEVEL SECURITY;

-- 1. Public Reading of Active Taxonomy, Categories, Locations & Announcements
CREATE POLICY p_public_read_job_categories ON public.job_categories FOR SELECT USING (is_active = TRUE);
CREATE POLICY p_public_read_job_subcategories ON public.job_subcategories FOR SELECT USING (is_active = TRUE);
CREATE POLICY p_public_read_cms ON public.cms_contents FOR SELECT USING (is_active = TRUE);
CREATE POLICY p_public_read_announcements ON public.announcements FOR SELECT USING (is_active = TRUE);

-- 2. Public Reading of Published Jobs
CREATE POLICY p_public_read_published_jobs ON public.jobs FOR SELECT USING (status = 'PUBLISHED');
CREATE POLICY p_public_read_job_skills ON public.job_skills FOR SELECT USING (
    EXISTS (SELECT 1 FROM public.jobs WHERE jobs.id = job_skills.job_id AND jobs.status = 'PUBLISHED')
);

-- 3. Users Table Policy (Authenticated user can view their own record)
CREATE POLICY p_users_select_self ON public.users FOR SELECT TO authenticated
USING (supabase_uid = auth.uid()::text OR email = auth.email());

-- 4. Candidate Profiles Policy
CREATE POLICY p_candidate_profile_self ON public.candidate_profiles FOR ALL TO authenticated
USING (user_id IN (SELECT id FROM public.users WHERE supabase_uid = auth.uid()::text OR email = auth.email()));

-- 5. Candidate Resumes Policy (Candidate owns their resume; Recruiter can view only if candidate applied to company job)
CREATE POLICY p_candidate_resumes_owner ON public.candidate_resumes FOR ALL TO authenticated
USING (
    candidate_id IN (
        SELECT id FROM public.candidate_profiles
        WHERE user_id IN (SELECT id FROM public.users WHERE supabase_uid = auth.uid()::text OR email = auth.email())
    )
);

CREATE POLICY p_candidate_resumes_recruiter_read ON public.candidate_resumes FOR SELECT TO authenticated
USING (
    EXISTS (
        SELECT 1 FROM public.applications app
        JOIN public.jobs j ON app.job_id = j.id
        JOIN public.recruiter_profiles rp ON rp.company_id = j.company_id
        JOIN public.users u ON rp.user_id = u.id
        WHERE app.resume_id = candidate_resumes.id
        AND (u.supabase_uid = auth.uid()::text OR u.email = auth.email())
    )
);

-- 6. Applications Policy (Candidate views their own; Recruiter views their company's applications)
CREATE POLICY p_applications_candidate_self ON public.applications FOR ALL TO authenticated
USING (
    candidate_id IN (
        SELECT id FROM public.candidate_profiles
        WHERE user_id IN (SELECT id FROM public.users WHERE supabase_uid = auth.uid()::text OR email = auth.email())
    )
);

CREATE POLICY p_applications_recruiter_company ON public.applications FOR SELECT TO authenticated
USING (
    EXISTS (
        SELECT 1 FROM public.jobs j
        JOIN public.recruiter_profiles rp ON rp.company_id = j.company_id
        JOIN public.users u ON rp.user_id = u.id
        WHERE j.id = applications.job_id
        AND (u.supabase_uid = auth.uid()::text OR u.email = auth.email())
    )
);

-- 7. Saved Jobs Policy (Candidate owns their saved jobs)
CREATE POLICY p_saved_jobs_self ON public.saved_jobs FOR ALL TO authenticated
USING (
    candidate_id IN (
        SELECT id FROM public.candidate_profiles
        WHERE user_id IN (SELECT id FROM public.users WHERE supabase_uid = auth.uid()::text OR email = auth.email())
    )
);

-- 8. Notifications Policy (User owns their notifications)
CREATE POLICY p_notifications_self ON public.notifications FOR ALL TO authenticated
USING (
    user_id IN (SELECT id FROM public.users WHERE supabase_uid = auth.uid()::text OR email = auth.email())
);

-- ==============================================================================
-- DOMAIN 9: SUPABASE STORAGE BUCKET CONFIGURATION
-- ==============================================================================

-- Create private bucket 'resumes' with 1 MB (1,048,576 bytes) limit and PDF/DOCX allowed MIME types
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
    'resumes',
    'resumes',
    FALSE,
    1048576,
    ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/octet-stream']::text[]
)
ON CONFLICT (id) DO UPDATE SET
    public = FALSE,
    file_size_limit = 1048576,
    allowed_mime_types = ARRAY['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/octet-stream']::text[];
