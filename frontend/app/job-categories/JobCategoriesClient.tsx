"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { Search, Briefcase, Code, ArrowRight, Layers } from "lucide-react";
import { API_BASE_URL } from "@/lib/api";

export default function JobCategoriesClient() {
  const [categories, setCategories] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [activeTab, setActiveTab] = useState<"ALL" | "IT" | "NON_IT">("ALL");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API_BASE_URL}/categories`)
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setCategories(data || []))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  const filteredCategories = categories.filter((cat) => {
    const matchesTab =
      activeTab === "ALL" ? true : cat.category_type === activeTab;
    const matchesSearch =
      cat.name.toLowerCase().includes(search.toLowerCase()) ||
      (cat.description && cat.description.toLowerCase().includes(search.toLowerCase()));
    return matchesTab && matchesSearch;
  });

  return (
    <div className="min-h-screen bg-[#030308] text-[#F8FAFC]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
            Taxonomy Catalog
          </span>
          <h1 className="text-3xl sm:text-5xl font-black text-[#F8FAFC] mt-2">
            Explore All Job Categories
          </h1>
          <p className="text-sm text-[#94A3B8] mt-3">
            Discover specialized roles organized across Information Technology and Corporate Non-IT divisions.
          </p>

          {/* Search */}
          <div className="mt-8 relative max-w-md mx-auto">
            <Search className="w-4 h-4 text-slate-400 absolute left-4 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search categories or specializations..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-11 pr-4 py-3.5 rounded-2xl border border-white/10 bg-[#0D1016] text-sm text-[#F8FAFC] placeholder-slate-500 focus:outline-none focus:border-[#FACC15] focus:ring-1 focus:ring-[#FACC15] shadow-inner"
            />
          </div>

          {/* Tab Filters */}
          <div className="mt-6 inline-flex p-1 bg-[#0D1016] border border-white/10 rounded-xl shadow-md">
            {(["ALL", "IT", "NON_IT"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-5 py-2 text-xs font-bold rounded-lg transition-all ${
                  activeTab === tab
                    ? "bg-[#FACC15] text-black shadow-sm font-extrabold"
                    : "text-[#94A3B8] hover:text-white"
                }`}
              >
                {tab === "ALL" ? "All Categories" : tab === "IT" ? "IT & Tech" : "Non-IT & Corporate"}
              </button>
            ))}
          </div>
        </div>

        {/* Grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="h-48 bg-[#0D1016] rounded-2xl border border-white/10 animate-pulse" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredCategories.map((cat) => (
              <div
                key={cat.id}
                className="bg-[#0D1016] rounded-2xl border border-white/10 p-6 shadow-lg hover:border-[#FACC15]/50 hover:bg-[#131822] transition-all flex flex-col justify-between group"
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <div className="w-11 h-11 rounded-xl bg-[#030308] border border-white/10 flex items-center justify-center text-[#FACC15] group-hover:scale-105 transition-transform">
                      {cat.category_type === "IT" ? (
                        <Code className="w-5 h-5" />
                      ) : (
                        <Briefcase className="w-5 h-5" />
                      )}
                    </div>
                    <span
                      className={`text-[10px] uppercase font-bold tracking-wider px-2.5 py-1 rounded-full border ${
                        cat.category_type === "IT"
                          ? "bg-blue-500/10 text-blue-400 border-blue-500/20"
                          : "bg-[#FACC15]/10 text-[#FACC15] border-[#FACC15]/20"
                      }`}
                    >
                      {cat.category_type === "IT" ? "IT Tech" : "Non-IT"}
                    </span>
                  </div>

                  <h3 className="font-bold text-base text-[#F8FAFC] mb-2 group-hover:text-[#FACC15] transition-colors">
                    {cat.name}
                  </h3>
                  <p className="text-xs text-[#94A3B8] line-clamp-2 leading-relaxed">
                    {cat.description || "Career opportunities and professional specializations."}
                  </p>

                  {/* Subcategories list preview */}
                  {cat.subcategories && cat.subcategories.length > 0 && (
                    <div className="mt-4 flex flex-wrap gap-1.5">
                      {cat.subcategories.slice(0, 4).map((sub: any) => (
                        <span
                          key={sub.id}
                          className="px-2 py-0.5 rounded-md bg-[#030308] border border-white/10 text-[10px] font-medium text-[#94A3B8]"
                        >
                          {sub.name}
                        </span>
                      ))}
                      {cat.subcategories.length > 4 && (
                        <span className="px-2 py-0.5 rounded-md bg-[#030308] border border-white/10 text-[10px] font-bold text-[#FACC15]">
                          +{cat.subcategories.length - 4} more
                        </span>
                      )}
                    </div>
                  )}
                </div>

                <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between">
                  <span className="text-xs font-bold text-[#F8FAFC]">
                    <span className="text-[#FACC15]">{cat.active_jobs_count}</span> Positions Open
                  </span>
                  <Link
                    href={`/job-categories/${cat.slug}`}
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-[#FACC15] hover:text-[#FFD700] transition-colors"
                  >
                    <span>Explore Subcategories</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
