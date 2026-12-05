"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { Globe2, MapPin, Search, Plane, ShieldCheck, ArrowRight, Building2 } from "lucide-react";
import JobCard from "@/components/jobs/JobCard";
import { API_BASE_URL } from "@/lib/api";

export default function GlobalJobsClient() {
  const [countries, setCountries] = useState<any[]>([]);
  const [selectedRegion, setSelectedRegion] = useState<string>("ALL");
  const [selectedCountry, setSelectedCountry] = useState<string>("");
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const regions = ["ALL", "India", "USA", "Canada", "New York", "UK"];

  useEffect(() => {
    async function loadData() {
      try {
        const [cRes, jRes] = await Promise.all([
          fetch(`${API_BASE_URL}/locations/countries`),
          fetch(`${API_BASE_URL}/jobs?page_size=12`),
        ]);

        if (cRes.ok) {
          const cData = await cRes.json();
          setCountries(cData || []);
        }
        if (jRes.ok) {
          const jData = await jRes.json();
          setJobs(jData.items || []);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const handleCountryFilter = async (countryName: string) => {
    setSelectedCountry(countryName);
    setLoading(true);
    try {
      const url = countryName
        ? `${API_BASE_URL}/jobs?country=${encodeURIComponent(countryName)}`
        : `${API_BASE_URL}/jobs`;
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

  const filteredCountries = countries.filter((c) =>
    selectedRegion === "ALL" ? true : c.region === selectedRegion
  );

  return (
    <div className="flex flex-col min-h-screen bg-[#030308] text-[#F8FAFC]">
      {/* Hero Banner */}
      <section className="bg-[#030308] text-white py-16 border-b border-white/10 relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#FACC15]/10 via-transparent to-transparent pointer-events-none" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#0D1016] text-[#FACC15] text-xs font-semibold mb-4 border border-[#FACC15]/30">
            <Globe2 className="w-3.5 h-3.5 text-[#FACC15]" />
            <span>Worldwide Career Discovery</span>
          </div>
          <h1 className="text-3xl sm:text-5xl font-black text-[#F8FAFC]">
            Global Opportunities & International Roles
          </h1>
          <p className="mt-3 text-sm sm:text-base text-[#94A3B8] max-w-2xl leading-relaxed">
            Discover verified tech, corporate, and executive opportunities across India, North America, Europe, Asia-Pacific, and the Middle East.
          </p>
        </div>
      </section>

      {/* Country Directory & Region Tabs */}
      <section className="py-12 bg-[#0A0A0A] border-b border-white/10 w-full">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
            <div>
              <h2 className="text-xl font-bold text-[#F8FAFC]">
                Global Country Directory
              </h2>
              <p className="text-xs text-[#94A3B8] mt-1">
                Select a destination to filter open positions backed by our geographic database.
              </p>
            </div>

            {/* Region Tabs */}
            <div className="flex flex-wrap gap-1 p-1 bg-[#0D1016] border border-white/10 rounded-xl">
              {regions.map((reg) => (
                <button
                  key={reg}
                  onClick={() => setSelectedRegion(reg)}
                  className={`px-3.5 py-1.5 text-xs font-bold rounded-lg transition-all ${
                    selectedRegion === reg
                      ? "bg-[#FACC15] text-black shadow-sm font-extrabold"
                      : "text-[#94A3B8] hover:text-white"
                  }`}
                >
                  {reg}
                </button>
              ))}
            </div>
          </div>

          {/* Countries Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-3.5">
            {filteredCountries.map((c) => {
              const isSelected = selectedCountry === c.name;
              return (
                <button
                  key={c.id}
                  onClick={() => handleCountryFilter(isSelected ? "" : c.name)}
                  className={`p-4 rounded-2xl border text-left transition-all ${
                    isSelected
                      ? "bg-[#FACC15] text-black border-[#FACC15] shadow-lg"
                      : "bg-[#0D1016] text-[#F8FAFC] border-white/10 hover:border-[#FACC15]/50 hover:bg-[#131822]"
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-2xl">{c.flag_emoji || "🌐"}</span>
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded ${
                        isSelected ? "bg-black/20 text-black font-extrabold" : "bg-[#030308] text-[#FACC15] border border-white/10"
                      }`}
                    >
                      {c.iso2}
                    </span>
                  </div>
                  <h4 className="font-bold text-xs line-clamp-1">{c.name}</h4>
                  <div
                    className={`text-[11px] font-semibold mt-1 ${
                      isSelected ? "text-black/80 font-bold" : "text-[#94A3B8]"
                    }`}
                  >
                    {c.active_jobs_count} open jobs
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* Global Jobs Feed */}
      <section className="py-12 bg-[#030308] flex-1">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-8 pb-3 border-b border-white/10">
            <div className="flex items-center gap-2">
              <span className="font-bold text-sm text-[#F8FAFC]">
                Positions {selectedCountry ? `in ${selectedCountry}` : "Worldwide"} ({jobs.length})
              </span>
              {selectedCountry && (
                <button
                  onClick={() => handleCountryFilter("")}
                  className="text-xs text-[#FACC15] font-bold hover:underline"
                >
                  (Clear filter)
                </button>
              )}
            </div>
            <Link
              href="/jobs"
              className="text-xs font-bold text-[#FACC15] hover:text-[#FFD700] flex items-center gap-1.5 transition-colors"
            >
              <span>All Global Filters</span>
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
                No positions matching this location at present.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
