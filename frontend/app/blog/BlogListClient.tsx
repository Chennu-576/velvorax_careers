
"use client";

import React, { useState, useMemo } from "react";
import Link from "next/link";
import {
  Search,
  Calendar,
  Clock,
  ArrowRight,
  Tag,
  BookOpen,
  Sparkles,
  X,
  MoveUpRight,
} from "lucide-react";
import { BlogPost, getBlogCategories } from "@/lib/blog-data";

interface BlogListClientProps {
  posts: BlogPost[];
}

export default function BlogListClient({ posts }: BlogListClientProps) {
  const [selectedCategory, setSelectedCategory] = useState("All");
  const [searchQuery, setSearchQuery] = useState("");

  const categories = getBlogCategories();

  const filteredPosts = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();

    return posts.filter((post) => {
      const matchesCategory =
        selectedCategory === "All" || post.category === selectedCategory;

      const matchesQuery =
        !query ||
        post.title.toLowerCase().includes(query) ||
        post.description.toLowerCase().includes(query) ||
        post.tags.some((tag) => tag.toLowerCase().includes(query));

      return matchesCategory && matchesQuery;
    });
  }, [posts, selectedCategory, searchQuery]);

  const featuredPost = useMemo(() => {
    return posts.find((post) => post.featured) || posts[0];
  }, [posts]);

  const showFeatured =
    selectedCategory === "All" &&
    !searchQuery.trim() &&
    Boolean(featuredPost);

  const formatDate = (date: string) => {
    return new Date(`${date}T00:00:00`).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "UTC",
    });
  };

  const resetFilters = () => {
    setSelectedCategory("All");
    setSearchQuery("");
  };

  return (
    <div className="space-y-14">

      {/* FEATURED EDITORIAL */}

      {showFeatured && featuredPost && (
        <section className="relative isolate overflow-hidden rounded-[28px] border border-white/10 bg-gradient-to-br from-[#14243B] via-[#0D192A] to-[#101827] shadow-2xl">

          {/* Decorative background elements */}

          <div className="pointer-events-none absolute -right-24 -top-32 h-96 w-96 rounded-full bg-[#FACC15]/10 blur-[100px]" />
          <div className="pointer-events-none absolute -bottom-32 -left-20 h-80 w-80 rounded-full bg-blue-500/10 blur-[100px]" />

          <div className="pointer-events-none absolute inset-0 opacity-[0.035]">
            <div
              className="h-full w-full"
              style={{
                backgroundImage:
                  "linear-gradient(rgba(255,255,255,0.5) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.5) 1px, transparent 1px)",
                backgroundSize: "42px 42px",
              }}
            />
          </div>

          <div className="relative z-10 grid items-center gap-10 p-7 sm:p-10 lg:grid-cols-[1fr_230px] lg:p-14">

            <div className="max-w-3xl space-y-6">

              <div className="inline-flex items-center gap-2 rounded-full border border-[#FACC15]/30 bg-[#FACC15]/10 px-4 py-2 text-[10px] font-extrabold uppercase tracking-[0.2em] text-[#FACC15]">
                <Sparkles className="h-3.5 w-3.5" />
                Featured Editorial
              </div>

              <div className="space-y-4">
                <p className="text-[11px] font-bold uppercase tracking-[0.24em] text-slate-400">
                  VELVORAX CAREERS · EDITOR'S PICK
                </p>

                <h2 className="max-w-3xl text-3xl font-black leading-[1.16] tracking-tight text-white sm:text-4xl lg:text-[46px]">
                  <Link
                    href={`/blog/${featuredPost.slug}`}
                    className="transition-colors duration-300 hover:text-[#FACC15]"
                  >
                    {featuredPost.title}
                  </Link>
                </h2>

                <p className="max-w-2xl text-sm leading-7 text-slate-300 sm:text-base">
                  {featuredPost.description}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-x-5 gap-y-3 border-t border-white/10 pt-5 text-xs font-medium text-slate-400">

                <span className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-[#FACC15]" />
                  {formatDate(featuredPost.publishedAt)}
                </span>

                <span className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-[#FACC15]" />
                  {featuredPost.readingTime}
                </span>

                <span className="rounded-full border border-[#FACC15]/20 bg-[#FACC15]/10 px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-[#FACC15]">
                  {featuredPost.category}
                </span>
              </div>

              <div className="pt-1">
                <Link
                  href={`/blog/${featuredPost.slug}`}
                  className="group inline-flex items-center gap-3 rounded-xl bg-[#FACC15] px-6 py-3.5 text-xs font-black text-[#111827] shadow-lg shadow-yellow-500/10 transition-all duration-300 hover:-translate-y-1 hover:bg-yellow-300 hover:shadow-yellow-400/20"
                >
                  Read Featured Article
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </Link>
              </div>
            </div>

            {/* Editorial visual panel */}

            <div className="hidden lg:flex lg:justify-end">
              <div className="relative flex h-52 w-52 items-center justify-center rounded-full border border-[#FACC15]/20 bg-[#FACC15]/[0.04]">
                <div className="absolute inset-4 rounded-full border border-white/10" />
                <div className="absolute inset-9 rounded-full border border-[#FACC15]/20" />

                <div className="relative flex h-24 w-24 items-center justify-center rounded-3xl border border-[#FACC15]/30 bg-[#FACC15]/10 shadow-2xl shadow-yellow-500/10">
                  <BookOpen className="h-11 w-11 text-[#FACC15]" />
                </div>

                <Sparkles className="absolute right-7 top-7 h-6 w-6 text-[#FACC15]" />
                <span className="absolute bottom-7 left-4 text-[9px] font-black uppercase tracking-[0.3em] text-slate-500">
                  INSIGHTS
                </span>
              </div>
            </div>

          </div>
        </section>
      )}

      {/* SEARCH AND CATEGORY FILTERS */}

      <section className="relative overflow-hidden rounded-[24px] border border-white/10 bg-gradient-to-br from-[#142238] to-[#101A2A] p-5 shadow-xl sm:p-7">

        <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-blue-500/[0.07] blur-3xl" />

        <div className="relative z-10 space-y-6">

          <div className="space-y-1">
            <p className="text-[10px] font-extrabold uppercase tracking-[0.24em] text-[#FACC15]">
              Explore the collection
            </p>

            <h3 className="text-xl font-extrabold tracking-tight text-white sm:text-2xl">
              Find your next career insight.
            </h3>

            <p className="text-xs leading-6 text-slate-400 sm:text-sm">
              Discover practical guidance, industry knowledge, and ideas to move your career forward.
            </p>
          </div>

          {/* Search input */}

          <div className="relative">
            <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-[#FACC15]" />

            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search career insights, interview tips, resume guidance..."
              aria-label="Search blog articles"
              className="h-13 w-full rounded-xl border border-white/10 bg-[#0B1422]/80 py-3.5 pl-11 pr-12 text-sm text-white outline-none transition-all placeholder:text-slate-500 focus:border-[#FACC15]/60 focus:ring-2 focus:ring-[#FACC15]/10"
            />

            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label="Clear search"
                className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 transition-colors hover:text-[#FACC15]"
              >
                <X className="h-4 w-4" />
              </button>
            )}
          </div>

          {/* Category filters */}

          <div className="space-y-3">
            <div className="flex items-center gap-2 text-[10px] font-extrabold uppercase tracking-[0.2em] text-slate-500">
              <Tag className="h-3.5 w-3.5 text-[#FACC15]" />
              Browse by category
            </div>

            <div className="flex items-center gap-2 overflow-x-auto pb-2 scrollbar-none">

              {categories.map((category) => {
                const isActive = selectedCategory === category;

                return (
                  <button
                    key={category}
                    type="button"
                    onClick={() => setSelectedCategory(category)}
                    aria-pressed={isActive}
                    className={`shrink-0 rounded-lg border px-4 py-2.5 text-[11px] font-bold transition-all duration-200 ${
                      isActive
                        ? "border-[#FACC15] bg-[#FACC15] text-[#111827] shadow-md shadow-yellow-500/10"
                        : "border-white/10 bg-white/[0.035] text-slate-300 hover:border-[#FACC15]/40 hover:bg-[#FACC15]/[0.07] hover:text-[#FACC15]"
                    }`}
                  >
                    {category}
                  </button>
                );
              })}

            </div>
          </div>
        </div>
      </section>

      {/* LATEST ARTICLES */}

      <section className="space-y-7">

        <div className="flex flex-col justify-between gap-4 border-b border-white/10 pb-5 sm:flex-row sm:items-end">

          <div className="space-y-2">
            <div className="flex items-center gap-2 text-[10px] font-extrabold uppercase tracking-[0.22em] text-[#FACC15]">
              <span className="h-px w-6 bg-[#FACC15]" />
              The knowledge journal
            </div>

            <h3 className="flex flex-wrap items-center gap-3 text-2xl font-black tracking-tight text-white sm:text-3xl">
              {selectedCategory === "All"
                ? "Latest Articles"
                : selectedCategory}

              <span className="rounded-full border border-white/10 bg-white/[0.05] px-3 py-1 text-xs font-bold text-slate-400">
                {filteredPosts.length}
              </span>
            </h3>

            <p className="text-xs text-slate-400 sm:text-sm">
              Thoughtful insights for your next professional move.
            </p>
          </div>

          {(selectedCategory !== "All" || searchQuery) && (
            <button
              type="button"
              onClick={resetFilters}
              className="inline-flex items-center gap-2 self-start text-xs font-bold text-[#FACC15] transition-colors hover:text-yellow-200 sm:self-auto"
            >
              <X className="h-3.5 w-3.5" />
              Clear filters
            </button>
          )}
        </div>

        {/* Empty state */}

        {filteredPosts.length === 0 ? (
          <div className="rounded-3xl border border-white/10 bg-gradient-to-br from-[#142238] to-[#101A2A] px-6 py-16 text-center">

            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl border border-white/10 bg-white/[0.04]">
              <Search className="h-7 w-7 text-[#FACC15]" />
            </div>

            <h4 className="mt-5 text-lg font-extrabold text-white">
              No articles found
            </h4>

            <p className="mx-auto mt-2 max-w-md text-sm leading-7 text-slate-400">
              We couldn't find any articles matching your search. Try different keywords or explore another category.
            </p>

            <button
              type="button"
              onClick={resetFilters}
              className="mt-6 inline-flex items-center gap-2 rounded-xl bg-[#FACC15] px-5 py-3 text-xs font-extrabold text-[#111827] transition-all hover:bg-yellow-300"
            >
              Reset Filters
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        ) : (

          /* Article cards */

          <div className="grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">

            {filteredPosts.map((post, index) => (
              <article
                key={post.slug}
                className="group relative flex flex-col overflow-hidden rounded-2xl border border-white/[0.09] bg-gradient-to-br from-[#17263B] via-[#121F32] to-[#101A29] p-6 shadow-lg shadow-black/10 transition-all duration-300 hover:-translate-y-1.5 hover:border-[#FACC15]/35 hover:shadow-xl hover:shadow-black/20"
              >

                {/* Card top accent */}

                <div className="absolute left-0 top-0 h-[2px] w-0 bg-[#FACC15] transition-all duration-500 group-hover:w-full" />

                <div className="flex flex-1 flex-col">

                  {/* Card metadata */}

                  <div className="mb-5 flex items-center justify-between gap-3">

                    <span className="rounded-lg border border-[#FACC15]/20 bg-[#FACC15]/[0.08] px-3 py-1.5 text-[9px] font-extrabold uppercase tracking-wider text-[#FACC15]">
                      {post.category}
                    </span>

                    <span className="flex shrink-0 items-center gap-1.5 text-[10px] font-semibold text-slate-400">
                      <Clock className="h-3.5 w-3.5 text-[#FACC15]" />
                      {post.readingTime}
                    </span>
                  </div>

                  {/* Article number */}

                  <div className="mb-4 flex items-center gap-2">
                    <span className="text-[10px] font-black tracking-[0.2em] text-slate-500">
                      EDITION
                    </span>
                    <span className="text-[10px] font-bold text-[#FACC15]">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                  </div>

                  {/* Article title */}

                  <h4 className="mb-3 text-lg font-extrabold leading-snug tracking-tight text-white transition-colors duration-300 group-hover:text-[#FACC15]">
                    <Link
                      href={`/blog/${post.slug}`}
                      className="focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FACC15]"
                    >
                      {post.title}
                    </Link>
                  </h4>

                  {/* Article description */}

                  <p className="mb-6 line-clamp-3 text-[13px] leading-7 text-slate-300">
                    {post.description}
                  </p>

                  {/* Tags */}

                  {post.tags.length > 0 && (
                    <div className="mb-6 flex flex-wrap gap-2">
                      {post.tags.slice(0, 2).map((tag) => (
                        <span
                          key={tag}
                          className="rounded-md border border-white/[0.07] bg-white/[0.035] px-2.5 py-1 text-[9px] font-semibold text-slate-400"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}

                </div>

                {/* Card footer */}

                <div className="mt-auto flex items-center justify-between border-t border-white/[0.09] pt-5">

                  <div className="flex items-center gap-2 text-[10px] font-medium text-slate-400">
                    <Calendar className="h-3.5 w-3.5 text-[#FACC15]" />
                    {formatDate(post.publishedAt)}
                  </div>

                  <Link
                    href={`/blog/${post.slug}`}
                    className="inline-flex items-center gap-2 text-[11px] font-extrabold text-[#FACC15] transition-all duration-300 hover:gap-3 hover:text-yellow-200"
                  >
                    Read Article
                    <MoveUpRight className="h-3.5 w-3.5" />
                  </Link>

                </div>

              </article>
            ))}

          </div>
        )}

      </section>

      {/* EDITORIAL FOOTER STRIP */}

      <section className="relative overflow-hidden rounded-2xl border border-[#FACC15]/15 bg-gradient-to-r from-[#18283E] via-[#142238] to-[#101A29] px-6 py-7 sm:px-9">

        <div className="pointer-events-none absolute -right-10 -top-20 h-48 w-48 rounded-full bg-[#FACC15]/[0.07] blur-3xl" />

        <div className="relative z-10 flex flex-col justify-between gap-5 sm:flex-row sm:items-center">

          <div className="space-y-2">
            <p className="text-[10px] font-extrabold uppercase tracking-[0.22em] text-[#FACC15]">
              Your next opportunity starts here
            </p>

            <h3 className="text-xl font-black tracking-tight text-white sm:text-2xl">
              Turn career knowledge into career growth.
            </h3>

            <p className="max-w-xl text-xs leading-6 text-slate-400 sm:text-sm">
              Explore opportunities and take the next step in your professional journey with VELVORAX Careers.
            </p>
          </div>

          <Link
            href="/jobs"
            className="group inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-[#FACC15] px-6 py-3.5 text-xs font-black text-[#111827] shadow-lg shadow-yellow-500/10 transition-all duration-300 hover:-translate-y-1 hover:bg-yellow-300"
          >
            Explore Jobs
            <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
          </Link>

        </div>
      </section>

    </div>
  );
}
