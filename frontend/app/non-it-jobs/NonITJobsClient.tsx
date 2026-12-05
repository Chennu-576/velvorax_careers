"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { Briefcase, Users, DollarSign, TrendingUp, Headphones, Scale, ArrowRight } from "lucide-react";
import JobCard from "@/components/jobs/JobCard";
import { API_BASE_URL } from "@/lib/api";

export default function NonITJobsClient() {
  const [categories, setCategories] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [selectedCat, setSelectedCat] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const [catsRes, jobsRes] = await Promise.all([
          fetch(`${API_BASE_URL}/categories?category_type=NON_IT`),
          fetch(`${API_BASE_URL}/jobs?job_type=NON_IT&page_size=12`),
        ]);

        if (catsRes.ok) {
          const catsData = await catsRes.json();
          setCategories(catsData || []);
        }
        if (jobsRes.ok) {
          const jobsData = await jobsRes.json();
          setJobs(jobsData.items || []);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const handleCategoryFilter = async (catSlug: string) => {
    setSelectedCat(catSlug);
    setLoading(true);
    try {
      const url = catSlug
        ? `${API_BASE_URL}/jobs?job_type=NON_IT&category_slug=${catSlug}`
        : `${API_BASE_URL}/jobs?job_type=NON_IT`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        setJobs(data.items || []);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-[#030308] text-[#F8FAFC]">
      {/* Header Banner */}
      <section className="bg-[#030308] text-white py-16 border-b border-white/10 relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#FACC15]/10 via-transparent to-transparent pointer-events-none" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#0D1016] text-[#FACC15] text-xs font-semibold mb-4 border border-[#FACC15]/30">
            <Briefcase className="w-3.5 h-3.5 text-[#FACC15]" />
            <span>Corporate, Business & Operations Division</span>
          </div>
          <h1 className="text-3xl sm:text-5xl font-black text-[#F8FAFC]">
            Non-IT & Corporate Management Opportunities
          </h1>
          <p className="mt-3 text-sm sm:text-base text-[#94A3B8] max-w-2xl leading-relaxed">
            Discover roles in Human Resources, Talent Acquisition, Finance & Accounting, Enterprise B2B Sales, Performance Marketing, and Global Operations.
          </p>
        </div>
      </section>

      {/* Categories Grid */}
      <section className="py-12 bg-[#0A0A0A] border-b border-white/10 w-full">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-bold text-[#F8FAFC]">
              Business & Operational Domains
            </h2>
            {selectedCat && (
              <button
                onClick={() => handleCategoryFilter("")}
                className="text-xs font-bold text-[#FACC15] hover:underline"
              >
                Clear filter ({selectedCat})
              </button>
            )}
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3.5">
            {categories.map((cat) => {
              const isSelected = selectedCat === cat.slug;
              return (
                <button
                  key={cat.id}
                  onClick={() => handleCategoryFilter(isSelected ? "" : cat.slug)}
                  className={`p-4 rounded-2xl border text-left transition-all ${
                    isSelected
                      ? "bg-[#FACC15] text-black border-[#FACC15] shadow-lg"
                      : "bg-[#0D1016] text-[#F8FAFC] border-white/10 hover:border-[#FACC15]/50 hover:bg-[#131822]"
                  }`}
                >
                  <div
                    className={`w-9 h-9 rounded-xl flex items-center justify-center mb-3 ${
                      isSelected ? "bg-black text-[#FACC15]" : "bg-[#030308] text-[#FACC15] border border-white/10"
                    }`}
                  >
                    <Briefcase className="w-4 h-4" />
                  </div>
                  <h4 className="font-bold text-xs line-clamp-1">{cat.name}</h4>
                  <span
                    className={`text-[11px] font-semibold mt-1 inline-block ${
                      isSelected ? "text-black/80 font-bold" : "text-[#94A3B8]"
                    }`}
                  >
                    {cat.active_jobs_count} open jobs
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* Jobs Feed */}
      <section className="py-12 bg-[#030308] flex-1">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-8 pb-3 border-b border-white/10">
            <span className="font-bold text-sm text-[#F8FAFC]">
              Available Positions ({jobs.length})
            </span>
            <Link
              href="/jobs?job_type=NON_IT"
              className="text-xs font-bold text-[#FACC15] hover:text-[#FFD700] flex items-center gap-1.5 transition-colors"
            >
              <span>Advanced Filters</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-56 bg-[#0D1016] border border-white/10 animate-pulse rounded-2xl" />
              ))}
            </div>
          ) : jobs.length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {jobs.map((job) => (
                <JobCard
                  key={job.id}
                  id={job.id}
                  title={job.title}
                  slug={job.slug}
                  companyName={job.company?.name || "VELVORAX"}
                  companyLogo={job.company?.logo_url}
                  isVerified={job.company?.is_verified}
                  location={`${job.city || ""}${job.city && job.country ? ", " : ""}${job.country || ""}`}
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
            <div className="bg-[#0D1016] p-12 text-center rounded-3xl border border-white/10">
              <p className="text-sm text-[#94A3B8]">
                No Non-IT positions matching this filter right now.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
