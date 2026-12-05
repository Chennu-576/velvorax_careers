import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { Sparkles } from "lucide-react";
import { getAllBlogPosts } from "@/lib/blog-data";
import BlogListClient from "./BlogListClient";

const SITE_URL = "https://velvorax-careers.vercel.app";

export const metadata: Metadata = {
  title: "Career Guidance, Job Search & Skills Blog | VELVORAX Careers",
  description:
    "Explore expert career guidance, IT and non-IT job opportunities, AI careers, resume writing, interview preparation, remote jobs, internships, and professional skills.",
  keywords: [
    "VELVORAX Careers Blog",
    "Career Guidance",
    "IT Jobs in India",
    "Non-IT Jobs for Freshers",
    "Artificial Intelligence Careers",
    "Professional Resume Tips",
    "Interview Preparation Tips",
    "Remote Job Opportunities",
    "Internships for Freshers",
    "Digital Marketing Skills",
    "Employability Skills",
  ],
  alternates: {
    canonical: `${SITE_URL}/blog`,
  },
  openGraph: {
    title: "Career Guidance, Job Search & Skills Blog | VELVORAX Careers",
    description:
      "Discover practical career advice, IT and non-IT opportunities, resume tips, interview strategies, remote careers, internships, and essential professional skills.",
    url: `${SITE_URL}/blog`,
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Career Guidance, Job Search & Skills Blog | VELVORAX Careers",
    description:
      "Explore career opportunities, job search strategies, resume advice, interview tips, and professional skills with VELVORAX Careers.",
  },
};

export default function BlogPage() {
  const posts = getAllBlogPosts();

  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Blog",
    name: "VELVORAX Careers Blog",
    description:
      "Career guidance, job opportunities, professional development, and recruitment insights from VELVORAX Careers.",
    url: `${SITE_URL}/blog`,
    inLanguage: "en-IN",
    publisher: {
      "@type": "Organization",
      name: "VELVORAX Careers",
      url: SITE_URL,
    },
    blogPost: posts.map((post) => ({
      "@type": "BlogPosting",
      headline: post.title,
      description: post.description,
      datePublished: post.publishedAt,
      url: `${SITE_URL}/blog/${post.slug}`,
      author: {
        "@type": "Organization",
        name: post.author.name,
      },
    })),
  };

  return (
    <div className="bg-[#030308] min-h-screen py-10 sm:py-14 text-[#F8FAFC]">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c"),
        }}
      />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        <nav
          aria-label="Breadcrumb"
          className="flex items-center gap-2 text-xs font-semibold text-slate-400"
        >
          <Link
            href="/"
            className="hover:text-[#FACC15] transition-colors"
          >
            Home
          </Link>
          <span>/</span>
          <span className="text-[#FACC15] font-bold">Blog</span>
        </nav>

        <div className="text-center max-w-3xl mx-auto space-y-3">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#0D1016] text-[#FACC15] text-xs font-semibold border border-[#FACC15]/30">
            <Sparkles className="w-3.5 h-3.5 text-[#FACC15]" />
            <span>Career Knowledge & Guidance</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-black tracking-tight text-[#F8FAFC]">
            VELVORAX Careers Editorial Compendium
          </h1>

          <p className="text-sm sm:text-base text-[#94A3B8] leading-relaxed">
            Practical articles on IT and Non-IT career pathways, interview preparation, resume formatting, AI workflows, and global job search strategies.
          </p>
        </div>

        <BlogListClient posts={posts} />
      </div>
    </div>
  );
}
