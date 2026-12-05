"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Search,
  MapPin,
  Briefcase,
  ArrowRight,
  Sparkles,
  CheckCircle,
  Building,
  TrendingUp,
  ShieldCheck,
  Send,
  Zap
} from "lucide-react";
import JobCard from "@/components/jobs/JobCard";
import { API_BASE_URL } from "@/lib/api";

export default function HomePageClient() {
  const router = useRouter();
  const [keyword, setKeyword] = useState("");
  const [category, setCategory] = useState("");
  const [location, setLocation] = useState("");

  const [featuredJobs, setFeaturedJobs] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Employer hiring request modal
  const [empModalOpen, setEmpModalOpen] = useState(false);
  const [empForm, setEmpForm] = useState({
    company_name: "",
    contact_person: "",
    contact_email: "",
    phone: "",
    job_title: "",
    vacancies_count: 1,
    job_description: "",
  });
  const [empSuccess, setEmpSuccess] = useState(false);
  const [empSubmitting, setEmpSubmitting] = useState(false);

  // useEffect(() => {
  //   async function loadData() {
  //     try {
  //       const [jobsRes, catsRes] = await Promise.all([
  //         fetch(`${API_BASE_URL}/jobs?is_featured=true&page_size=6`),
  //         fetch(`${API_BASE_URL}/categories`),
  //       ]);

  //       if (jobsRes.ok) {
  //         const jobsData = await jobsRes.json();
  //         setFeaturedJobs(jobsData.items || []);
  //       }

  //       if (catsRes.ok) {
  //         const catsData = await catsRes.json();
  //         setCategories(catsData || []);
  //       }
  //     } catch (err) {
  //       console.error("Error fetching homepage data:", err);
  //     } finally {
  //       setLoading(false);
  //     }
  //   }
  //   loadData();
  // }, []);


useEffect(() => {
  async function loadData() {
    setLoading(true);

    try {
      // Prefer explicitly featured jobs, then fall back to the same published,
      // active job list used by Browse Jobs when none are marked featured.
      try {
        const featuredRes = await fetch(`${API_BASE_URL}/jobs?is_featured=true&page_size=6`);

        if (!featuredRes.ok) {
          throw new Error(`Jobs API failed: ${featuredRes.status}`);
        }

        const featuredData = await featuredRes.json();
        const featured = Array.isArray(featuredData?.items) ? featuredData.items : [];

        if (featured.length > 0) {
          setFeaturedJobs(featured);
        } else {
          const jobsRes = await fetch(`${API_BASE_URL}/jobs?page=1&page_size=6&sort_by=latest`);
          if (!jobsRes.ok) throw new Error(`Jobs API failed: ${jobsRes.status}`);
          const jobsData = await jobsRes.json();
          setFeaturedJobs(Array.isArray(jobsData?.items) ? jobsData.items : []);
        }

      } catch (error) {
        console.error("Featured jobs loading failed:", error);
        setFeaturedJobs([]);
      }

      // Load categories independently
      try {
        const catsRes = await fetch(
          `${API_BASE_URL}/categories`
        );

        if (!catsRes.ok) {
          throw new Error(`Categories API failed: ${catsRes.status}`);
        }

        const catsData = await catsRes.json();

        setCategories(
          Array.isArray(catsData) ? catsData : []
        );

        console.log("Categories loaded:", catsData);
      } catch (error) {
        console.error("Categories loading failed:", error);
        setCategories([]);
      }
    } finally {
      setLoading(false);
    }
  }

  loadData();
}, []);


  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (keyword) params.set("q", keyword);
    if (category) params.set("category_id", category);
    if (location) params.set("city", location);
    router.push(`/jobs?${params.toString()}`);
  };

  const handleEmployerSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setEmpSubmitting(true);
    try {
      const res = await fetch(`${API_BASE_URL}/employer-requests`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(empForm),
      });
      if (res.ok) {
        setEmpSuccess(true);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setEmpSubmitting(false);
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-[#030308] text-[#F8FAFC]">
      {/* 1. HERO SECTION (Dark shade: #030308) */}
      <section className="relative bg-[#030308] text-white py-20 lg:py-28 overflow-hidden border-b border-white/5">
        <div className="absolute inset-0 opacity-15 bg-[radial-gradient(#FACC15_1px,transparent_1px)] [background-size:28px_28px]" />
        <div className="absolute top-1/4 -right-20 w-96 h-96 bg-[#FACC15]/5 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute -bottom-10 -left-10 w-80 h-80 bg-blue-500/5 rounded-full blur-3xl pointer-events-none" />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-[#0D1016] border border-[#FACC15]/30 text-[#FACC15] text-xs font-semibold mb-6 shadow-sm">
            <Sparkles className="w-3.5 h-3.5 text-[#FACC15]" />
            <span>AI-Driven Recruitment & Career Development Platform</span>
          </div>

          <h1 className="text-4xl sm:text-4xl lg:text-5xl font-black tracking-tight text-white max-w-4xl mx-auto leading-tight">
            Find Your Dream Job with the{" "}
            <span className="text-[#FACC15] ">
              Right Career Opportunities
            </span>
          </h1>

          <p className="mt-5 text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            Discover verified IT and Non-IT career opportunities, internships, and global vacancies. Connect directly with hiring managers and build your future today.
          </p>

          {/* Interactive Search Box Form */}
          <div className="mt-10 max-w-4xl mx-auto">
            <form
              onSubmit={handleSearch}
              className="bg-[#0D1016] p-3 rounded-2xl shadow-2xl border border-white/10 flex flex-col md:flex-row gap-2.5 text-white"
            >
              <div className="flex-1 flex items-center gap-2.5 px-3 py-2 border-b md:border-b-0 md:border-r border-white/10">
                <Search className="w-5 h-5 text-slate-400 flex-shrink-0" />
                <input
                  type="text"
                  placeholder="Job title, keywords, or skills..."
                  value={keyword}
                  onChange={(e) => setKeyword(e.target.value)}
                  className="w-full bg-transparent focus:outline-none text-sm font-medium text-white placeholder:text-slate-500"
                />
              </div>

              <div className="flex-1 flex items-center gap-2.5 px-3 py-2 border-b md:border-b-0 md:border-r border-white/10">
                <Briefcase className="w-5 h-5 text-slate-400 flex-shrink-0" />
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full bg-transparent focus:outline-none text-sm font-medium text-slate-300 [&>option]:bg-[#0D1016] [&>option]:text-white"
                >
                  <option value="">All Categories</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex-1 flex items-center gap-2.5 px-3 py-2">
                <MapPin className="w-5 h-5 text-slate-400 flex-shrink-0" />
                <input
                  type="text"
                  placeholder="Location or remote..."
                  value={location}
                  onChange={(e) => setLocation(e.target.value)}
                  className="w-full bg-transparent focus:outline-none text-sm font-medium text-white placeholder:text-slate-500"
                />
              </div>

              <button
                type="submit"
                className="px-7 py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold text-sm rounded-xl transition-all shadow-md flex items-center justify-center gap-2 transform active:scale-95"
              >
                <span>Search Jobs</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </form>
          </div>

          {/* Quick Search Links */}
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4 text-xs text-slate-400">
            <span className="font-semibold text-slate-300">Popular Searches:</span>
            <Link href="/it-jobs" className="hover:text-[#FACC15] transition-colors underline">
              Full-Stack Developer
            </Link>
            <Link href="/it-jobs" className="hover:text-[#FACC15] transition-colors underline">
              Artificial Intelligence
            </Link>
            <Link href="/it-jobs" className="hover:text-[#FACC15] transition-colors underline">
              Cloud Engineer
            </Link>
            <Link href="/non-it-jobs" className="hover:text-[#FACC15] transition-colors underline">
              Human Resources
            </Link>
            <Link href="/non-it-jobs" className="hover:text-[#FACC15] transition-colors underline">
              Digital Marketing
            </Link>
          </div>
        </div>
      </section>

      {/* 2. FEATURED JOBS SECTION (Dark shade: #0A0A0A) */}
      <section className="py-16 bg-[#0A0A0A] border-b border-white/5 w-full">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-end justify-between mb-10">
            <div>
              <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
                Verified Hiring
              </span>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
                Featured Opportunities
              </h2>
              <p className="text-sm text-slate-400 mt-1">
                Hand-picked openings from VELVORAX and certified hiring partners.
              </p>
            </div>
            <Link
              href="/jobs"
              className="mt-4 sm:mt-0 inline-flex items-center gap-1.5 text-sm font-bold text-[#FACC15] hover:text-[#FFD700] transition-colors group"
            >
              <span>View All Jobs</span>
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </Link>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="h-64 bg-[#0D1016] border border-white/5 animate-pulse rounded-2xl" />
              ))}
            </div>
          ) : featuredJobs.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {featuredJobs.map((job) => (
                <JobCard
                  key={job.id}
                  id={job.id}
                  title={job.title}
                  slug={job.slug}
                  companyName={job.company?.name || "VELVORAX Software Solutions"}
                  companyLogo={job.company?.logo_url}
                  isVerified={job.company?.is_verified}
                  location={`${job.city || ""}, ${job.country}`}
                  employmentType={job.employment_type}
                  workArrangement={job.work_arrangement}
                  experienceLevel={job.experience_level}
                  salary={
                    job.salary_min
                      ? `${job.salary_currency} ${job.salary_min.toLocaleString()} - ${
                          job.salary_max ? job.salary_max.toLocaleString() : ""
                        }`
                      : "Competitive"
                  }
                  skills={job.skills?.map((s: any) => s.skill_name) || []}
                  postedDate={new Date(job.created_at).toLocaleDateString()}
                  descriptionPreview={job.description}
                />
              ))}
            </div>
          ) : (
            <div className="text-center py-12 bg-[#0D1016] rounded-2xl border border-white/10">
              <p className="text-slate-400">No featured jobs found at the moment.</p>
            </div>
          )}
        </div>
      </section>

      {/* 3. DYNAMIC JOB CATEGORIES (Dark shade: #0D1016) */}
      <section className="py-16 bg-[#0D1016] border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
              Comprehensive Directory
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
              Explore by Department & Category
            </h2>
            <p className="text-sm text-slate-400 mt-2">
              Browse dynamically managed career opportunities across specialized IT and enterprise Non-IT domains.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {categories.slice(0, 8).map((cat) => (
              <Link
                key={cat.id}
                href={`/job-categories/${cat.slug}`}
                className="group p-5 rounded-2xl border border-white/10 hover:border-[#FACC15]/60 hover:shadow-xl transition-all bg-[#030308] hover:bg-[#131822] flex flex-col justify-between"
              >
                <div>
                  <div className="w-10 h-10 rounded-xl bg-[#0D1016] border border-white/10 flex items-center justify-center text-[#FACC15] group-hover:bg-[#FACC15] group-hover:text-[#030308] transition-colors mb-3">
                    <Briefcase className="w-5 h-5" />
                  </div>
                  <h3 className="font-bold text-sm text-white group-hover:text-[#FACC15] transition-colors">
                    {cat.name}
                  </h3>
                  <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                    {cat.description || "Explore specialized positions and career paths."}
                  </p>
                </div>
                <div className="mt-4 pt-3 border-t border-white/10 flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-300">
                    {cat.active_jobs_count} Open Jobs
                  </span>
                  <ArrowRight className="w-3.5 h-3.5 text-slate-500 group-hover:text-[#FACC15] group-hover:translate-x-0.5 transition-all" />
                </div>
              </Link>
            ))}
          </div>

          <div className="mt-8 text-center">
            <Link
              href="/job-categories"
              className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl border border-white/15 text-xs font-bold text-slate-200 hover:text-[#FACC15] hover:border-[#FACC15]/40 hover:bg-white/5 transition-colors"
            >
              <span>Explore All Categories</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
        </div>
      </section>

      {/* 4. WHY CHOOSE VELVORAX & CANDIDATE JOURNEY (Dark shade: #0A0A0A) */}
      <section className="py-20 bg-[#0A0A0A] border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div>
              <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
                The VELVORAX Advantage
              </span>
              <h2 className="text-3xl font-extrabold text-white mt-1 leading-snug">
                Why Professionals Choose VELVORAX Careers
              </h2>
              <p className="text-sm text-slate-300 mt-3 leading-relaxed">
                We connect ambitious professionals directly with vetted hiring partners through verified salary disclosures, transparent interview scheduling, and intelligent skill matchmaking.
              </p>

              <div className="mt-8 space-y-4">
                {[
                  {
                    title: "Direct Access to Verified Partners",
                    desc: "Zero spam recruiters. Only authenticated corporate entities and verified enterprise hiring managers.",
                  },
                  {
                    title: "Transparent Recruitment Pipeline",
                    desc: "Real-time application status tracking from submission to technical interview and offer release.",
                  },
                  {
                    title: "Global & Domestic Opportunities",
                    desc: "From local Hyderabad innovation hubs to remote worldwide engineering opportunities.",
                  },
                  {
                    title: "Strict Candidate Privacy Vault",
                    desc: "Your resumes and credentials are secure in private object storage, never leaked to third parties.",
                  },
                ].map((item, idx) => (
                  <div key={idx} className="flex items-start gap-3.5">
                    <div className="w-6 h-6 rounded-full bg-[#FACC15]/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <CheckCircle className="w-4 h-4 text-[#FACC15]" />
                    </div>
                    <div>
                      <h4 className="text-sm font-bold text-white">{item.title}</h4>
                      <p className="text-xs text-slate-400 mt-0.5">{item.desc}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-[#0D1016] p-8 rounded-3xl border border-white/10 shadow-2xl">
              <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
                Candidate Journey
              </span>
              <h3 className="text-xl font-bold text-white mt-1 mb-6">
                How It Works
              </h3>

              <div className="space-y-6">
                {[
                  { step: "01", title: "Create Your Unified Account", text: "Register in under 60 seconds with candidate profile details." },
                  { step: "02", title: "Upload Verified Resume", text: "Securely upload your PDF or DOCX resume to our private vault." },
                  { step: "03", title: "Discover & Apply", text: "Filter by location, role, and salary, then apply with one click." },
                  { step: "04", title: "Track & Interview", text: "Receive real interview invites and status updates directly in your dashboard." },
                ].map((s, idx) => (
                  <div key={idx} className="flex items-start gap-4">
                    <span className="text-lg font-black text-[#030308] bg-[#FACC15] px-3 py-1 rounded-xl">
                      {s.step}
                    </span>
                    <div>
                      <h4 className="text-sm font-bold text-white">{s.title}</h4>
                      <p className="text-xs text-slate-400 mt-0.5">{s.text}</p>
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-8 pt-6 border-t border-white/10 flex items-center justify-between">
                <Link
                  href="/register"
                  className="w-full text-center py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold text-sm rounded-xl transition-all shadow-md"
                >
                  Start Your Career Journey
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 5. EMPLOYER HIRING REQUEST CTA BANNER (Dark shade: #030308) */}
      <section className="bg-[#030308] text-white py-16 border-t border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white">
            Are You an Employer Looking for Top Talent?
          </h2>
          <p className="text-sm text-slate-300 max-w-2xl mx-auto mt-2 leading-relaxed">
            Submit your hiring requirements directly to VELVORAX Talent Acquisition. Our specialized recruiters evaluate and match pre-screened engineering and corporate professionals.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <button
              onClick={() => setEmpModalOpen(true)}
              className="px-6 py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold text-sm rounded-xl shadow-md transition-all flex items-center gap-2 transform active:scale-95"
            >
              <Send className="w-4 h-4" />
              <span>Submit Hiring Requirement</span>
            </button>
            <Link
              href="/register"
              className="px-6 py-3 border border-white/20 hover:bg-white/10 text-white font-semibold text-sm rounded-xl transition-colors"
            >
              Recruiter Registration
            </Link>
          </div>
        </div>
      </section>

      {/* EMPLOYER REQUIREMENT MODAL */}
      {empModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
          <div className="bg-[#0D1016] text-white rounded-3xl max-w-lg w-full p-6 sm:p-8 shadow-2xl border border-white/15 animate-scaleIn max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <h3 className="text-lg font-bold text-white">
                Submit Hiring Requirement
              </h3>
              <button
                onClick={() => {
                  setEmpModalOpen(false);
                  setEmpSuccess(false);
                }}
                className="text-slate-400 hover:text-white text-xl p-1"
              >
                ✕
              </button>
            </div>

            {empSuccess ? (
              <div className="py-8 text-center">
                <CheckCircle className="w-12 h-12 text-emerald-400 mx-auto mb-3" />
                <h4 className="text-lg font-bold text-white">Request Received!</h4>
                <p className="text-xs text-slate-400 mt-2">
                  Our talent acquisition team has received your hiring requirement and will review it promptly.
                </p>
                <button
                  onClick={() => {
                    setEmpModalOpen(false);
                    setEmpSuccess(false);
                  }}
                  className="mt-6 px-6 py-2 bg-[#FACC15] text-[#030308] rounded-xl text-xs font-extrabold hover:bg-[#FFD700]"
                >
                  Close
                </button>
              </div>
            ) : (
              <form onSubmit={handleEmployerSubmit} className="mt-5 space-y-4 text-xs">
                <div>
                  <label className="block font-semibold text-slate-200 mb-1">Company Name</label>
                  <input
                    type="text"
                    required
                    value={empForm.company_name}
                    onChange={(e) => setEmpForm({ ...empForm, company_name: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                    placeholder="e.g. Acme Corporation"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-semibold text-slate-200 mb-1">Contact Person</label>
                    <input
                      type="text"
                      required
                      value={empForm.contact_person}
                      onChange={(e) => setEmpForm({ ...empForm, contact_person: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                      placeholder="Your Name"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-200 mb-1">Work Email</label>
                    <input
                      type="email"
                      required
                      value={empForm.contact_email}
                      onChange={(e) => setEmpForm({ ...empForm, contact_email: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                      placeholder="hr@company.com"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block font-semibold text-slate-200 mb-1">Job Title</label>
                    <input
                      type="text"
                      required
                      value={empForm.job_title}
                      onChange={(e) => setEmpForm({ ...empForm, job_title: e.target.value })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                      placeholder="e.g. Lead Python Engineer"
                    />
                  </div>
                  <div>
                    <label className="block font-semibold text-slate-200 mb-1">Number of Vacancies</label>
                    <input
                      type="number"
                      min={1}
                      value={empForm.vacancies_count}
                      onChange={(e) => setEmpForm({ ...empForm, vacancies_count: parseInt(e.target.value) || 1 })}
                      className="w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                    />
                  </div>
                </div>
                <div>
                  <label className="block font-semibold text-slate-200 mb-1">Requirement Overview</label>
                  <textarea
                    rows={3}
                    required
                    value={empForm.job_description}
                    onChange={(e) => setEmpForm({ ...empForm, job_description: e.target.value })}
                    className="w-full px-3.5 py-2 rounded-xl border border-white/10 bg-[#030308] text-white focus:outline-[#FACC15]"
                    placeholder="Describe key responsibilities, experience range, and compensation..."
                  />
                </div>
                <div className="pt-2">
                  <button
                    type="submit"
                    disabled={empSubmitting}
                    className="w-full py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold rounded-xl shadow-xs transition-all text-sm"
                  >
                    {empSubmitting ? "Submitting..." : "Send Hiring Request"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
