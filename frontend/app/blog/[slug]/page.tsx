import React from "react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import {
  Calendar,
  Clock,
  ArrowLeft,
  Share2,
  Bookmark,
  CheckCircle2,
  Tag,
  ArrowRight,
  BookOpen,
} from "lucide-react";
import {
  getAllBlogPosts,
  getBlogPostBySlug,
  getRelatedBlogPosts,
} from "@/lib/blog-data";

interface Props {
  params: Promise<{
    slug: string;
  }>;
}

export async function generateStaticParams() {
  const posts = getAllBlogPosts();
  return posts.map((post) => ({
    slug: post.slug,
  }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { slug } = await params;
  const post = getBlogPostBySlug(slug);

  if (!post) {
    return {
      title: "Article Not Found | VELVORAX Careers",
      robots: {
        index: false,
        follow: false,
      },
    };
  }

  const articleUrl = `https://velvorax-careers.vercel.app/blog/${post.slug}`;
  const seoTitle = post.seoTitle || `${post.title} | VELVORAX Careers`;
  const metaDescription = post.metaDescription || post.description;
  const seoKeywords = post.seoKeywords || post.tags;

  return {
    title: seoTitle,
    description: metaDescription,
    keywords: [...seoKeywords, "VELVORAX Careers"],
    alternates: {
      canonical: articleUrl,
    },
    openGraph: {
      title: seoTitle,
      description: metaDescription,
      url: articleUrl,
      siteName: "VELVORAX Careers",
      type: "article",
      publishedTime: post.publishedAt,
      authors: [post.author.name],
      tags: seoKeywords,
    },
    twitter: {
      card: "summary_large_image",
      title: seoTitle,
      description: metaDescription,
    },
  };
}

export default async function BlogDetailPage({ params }: Props) {
  const { slug } = await params;
  const post = getBlogPostBySlug(slug);
  if (!post) {
    notFound();
  }

  const relatedPosts = getRelatedBlogPosts(post.slug, post.category, 3);
  const articleUrl = `https://velvorax-careers.vercel.app/blog/${post.slug}`;

  // JSON-LD structured data for article
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "BlogPosting",
    headline: post.title,
    description: post.description,
    datePublished: post.publishedAt,
    dateModified: post.publishedAt,
    url: articleUrl,
    author: {
      "@type": "Organization",
      name: post.author.name,
      jobTitle: post.author.role,
    },
    publisher: {
      "@type": "Organization",
      name: "VELVORAX Careers",
      logo: {
        "@type": "ImageObject",
        url: "https://velvorax-careers.vercel.app/logo.png",
      },
    },
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": articleUrl,
    },
    keywords: post.tags.join(", "),
    articleSection: post.category,
  };

  return (
    <div className="bg-[#030308] min-h-screen py-10 sm:py-14 text-[#F8FAFC]">
      {/* Structured Data */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      <article className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-8">
        {/* Navigation Breadcrumb */}
        <div className="flex items-center justify-between">
          <Link
            href="/blog"
            className="inline-flex items-center gap-2 text-xs font-bold text-[#94A3B8] hover:text-[#FACC15] transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Back to All Articles</span>
          </Link>

          <span className="text-xs font-bold px-3 py-1 rounded-full bg-[#FACC15]/15 border border-[#FACC15]/30 text-[#FACC15]">
            {post.category}
          </span>
        </div>

        {/* Article Header Card */}
        <header className="bg-[#0D1016] rounded-3xl border border-white/10 p-6 sm:p-10 shadow-xl space-y-6">
          <div className="flex flex-wrap items-center gap-4 text-xs font-semibold text-[#94A3B8]">
            <span className="flex items-center gap-1.5">
              <Calendar className="w-4 h-4 text-[#FACC15]" />
              Published on {post.publishedAt}
            </span>
            <span>•</span>
            <span className="flex items-center gap-1.5">
              <Clock className="w-4 h-4 text-[#FACC15]" />
              {post.readingTime}
            </span>
          </div>

          <h1 className="text-2xl sm:text-4xl font-black text-[#F8FAFC] leading-tight tracking-tight">
            {post.title}
          </h1>

          <p className="text-sm sm:text-base text-[#94A3B8] leading-relaxed border-l-4 border-[#FACC15] pl-4 py-1 italic bg-[#030308]/40 rounded-r-xl">
            {post.description}
          </p>

          {/* Author Byline */}
          <div className="flex items-center justify-between pt-4 border-t border-white/10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-[#030308] border border-[#FACC15]/40 text-[#FACC15] font-bold text-sm flex items-center justify-center">
                {post.author.name.charAt(0)}
              </div>
              <div>
                <p className="text-xs font-bold text-[#F8FAFC]">{post.author.name}</p>
                <p className="text-[11px] text-[#94A3B8]">{post.author.role}</p>
              </div>
            </div>

            {/* Tags */}
            <div className="hidden sm:flex items-center gap-1.5 flex-wrap">
              {post.tags.map((tag) => (
                <span
                  key={tag}
                  className="px-2.5 py-1 rounded-lg bg-[#030308] border border-white/10 text-[#94A3B8] text-[11px] font-semibold"
                >
                  #{tag}
                </span>
              ))}
            </div>
          </div>
        </header>

        {/* Article Body Content */}
        <div className="bg-[#0D1016] rounded-3xl border border-white/10 p-6 sm:p-10 shadow-xl space-y-6 text-[#F8FAFC] leading-relaxed">
          {post.content.map((paragraph, index) => {
            if (paragraph.startsWith("### ")) {
              const headingText = paragraph.replace("### ", "");
              return (
                <h2
                  key={index}
                  className="text-lg sm:text-2xl font-black text-[#F8FAFC] pt-6 pb-2 border-b border-white/10 flex items-center gap-2"
                >
                  <span className="w-2 h-2 rounded-full bg-[#FACC15]" />
                  <span>{headingText}</span>
                </h2>
              );
            }

            return (
              <p key={index} className="text-sm sm:text-base text-[#94A3B8] leading-relaxed">
                {paragraph}
              </p>
            );
          })}

          {/* Key Takeaways Callout Box */}
          <div className="mt-8 bg-[#030308] rounded-2xl border border-[#FACC15]/30 p-6 sm:p-8 space-y-3">
            <h3 className="text-sm font-bold text-[#FACC15] flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#FACC15]" />
              <span>Key Takeaway from VELVORAX Careers</span>
            </h3>
            <p className="text-xs sm:text-sm text-[#94A3B8] leading-relaxed">
              Applying to open positions on VELVORAX Careers gives you direct visibility with verified enterprise recruiters. Keep your resume under 1 MB in single-column PDF or DOCX format and update your candidate profile preferences regularly.
            </p>
            <div className="pt-2">
              <Link
                href="/jobs"
                className="inline-flex items-center gap-1.5 text-xs font-bold text-[#FACC15] hover:text-[#FFD700] hover:underline transition-colors"
              >
                <span>Explore Verified Job Openings</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        </div>

        {/* Related Articles */}
        {relatedPosts.length > 0 && (
          <section className="space-y-4 pt-6">
            <h3 className="text-base font-black text-[#F8FAFC] flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-[#FACC15]" />
              <span>Related Career Articles</span>
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {relatedPosts.map((related) => (
                <Link
                  key={related.slug}
                  href={`/blog/${related.slug}`}
                  className="bg-[#0D1016] rounded-2xl border border-white/10 p-5 shadow-lg hover:border-[#FACC15]/50 hover:bg-[#131822] transition-all flex flex-col justify-between group"
                >
                  <div className="space-y-2">
                    <span className="text-[10px] font-bold text-[#FACC15] uppercase tracking-wider">
                      {related.category}
                    </span>
                    <h4 className="text-xs font-bold text-[#F8FAFC] group-hover:text-[#FACC15] transition-colors line-clamp-2">
                      {related.title}
                    </h4>
                  </div>
                  <div className="pt-4 flex items-center justify-between text-[11px] text-[#94A3B8]">
                    <span>{related.readingTime}</span>
                    <span className="font-bold text-[#FACC15] group-hover:translate-x-1 transition-transform">
                      &rarr;
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        )}
      </article>
    </div>
  );
}
