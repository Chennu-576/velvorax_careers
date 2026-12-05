import { Metadata } from "next";
import JobDetailsClient from "./JobDetailsClient";
import { API_BASE_URL } from "@/lib/api";

interface PageProps {
  params: Promise<{
    jobSlug: string;
  }>;
}

async function fetchJobData(jobSlug: string) {
  try {
    const res = await fetch(`${API_BASE_URL}/jobs/${jobSlug}`, {
      next: { revalidate: 60 },
    });
    if (res.ok) {
      return await res.json();
    }
  } catch (err) {
    console.error("Failed to fetch job for metadata:", err);
  }
  return null;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { jobSlug } = await params;
  const job = await fetchJobData(jobSlug);

  if (!job) {
    const formattedTitle = jobSlug
      .split("-")
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(" ");
    return {
      title: `${formattedTitle} | VELVORAX Careers`,
      description: "Explore career opportunities on VELVORAX Careers.",
    };
  }

  const title = `${job.title} | ${job.company?.name || "VELVORAX Careers"}`;
  const description = `Apply for ${job.title} in ${job.city ? `${job.city}, ${job.country}` : job.country}. Work mode: ${job.work_arrangement}. Explore salary, qualifications, and submit your application on VELVORAX Careers.`;
  const canonical = `https://velvorax-careers.vercel.app/jobs/${jobSlug}`;

  return {
    title,
    description,
    alternates: {
      canonical,
    },
    openGraph: {
      title,
      description,
      url: canonical,
      siteName: "VELVORAX Careers",
      type: "website",
      images: job.company?.logo_url ? [{ url: job.company.logo_url }] : undefined,
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
    },
  };
}

export default async function JobDetailsPage({ params }: PageProps) {
  const { jobSlug } = await params;
  const job = await fetchJobData(jobSlug);

  // Generate Google JobPosting JSON-LD Structured Data
  let jsonLd = null;
  if (job) {
    jsonLd = {
      "@context": "https://schema.org",
      "@type": "JobPosting",
      title: job.title,
      description: job.description || job.title,
      datePosted: job.created_at,
      employmentType:
        job.employment_type === "Full-time"
          ? "FULL_TIME"
          : job.employment_type === "Part-time"
          ? "PART_TIME"
          : job.employment_type === "Contract"
          ? "CONTRACTOR"
          : job.employment_type === "Internship"
          ? "INTERN"
          : "OTHER",
      hiringOrganization: {
        "@type": "Organization",
        name: job.company?.name || "VELVORAX Software Solutions",
        sameAs: job.company?.website || "https://velvorax.tech",
        logo: job.company?.logo_url || "https://velvorax-careers.vercel.app/logo.png",
      },
      jobLocation: {
        "@type": "Place",
        address: {
          "@type": "PostalAddress",
          addressLocality: job.city || "Hyderabad",
          addressCountry: job.country || "India",
        },
      },
      ...(job.salary_min && {
        baseSalary: {
          "@type": "MonetaryAmount",
          currency: job.salary_currency || "INR",
          value: {
            "@type": "QuantitativeValue",
            minValue: job.salary_min,
            maxValue: job.salary_max || job.salary_min,
            unitText: "YEAR",
          },
        },
      }),
    };
  }

  return (
    <>
      {jsonLd && (
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
        />
      )}
      <JobDetailsClient jobSlug={jobSlug} initialJob={job} />
    </>
  );
}
