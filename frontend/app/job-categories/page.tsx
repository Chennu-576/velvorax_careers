import { Metadata } from "next";
import JobCategoriesClient from "./JobCategoriesClient";

export const metadata: Metadata = {
  title: "Job Categories | Explore Jobs Across Multiple Industries",
  description:
    "Explore job opportunities by industry and career category. Find IT, Non-IT, software development, HR, sales, finance, healthcare, education, and more.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/job-categories",
  },
  openGraph: {
    title: "Job Categories | Explore Jobs Across Multiple Industries",
    description:
      "Explore job opportunities by industry and career category. Find IT, Non-IT, software development, HR, sales, finance, healthcare, education, and more.",
    url: "https://velvorax-careers.vercel.app/job-categories",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Job Categories | Explore Jobs Across Multiple Industries",
    description:
      "Explore job opportunities by industry and career category. Find IT, Non-IT, software development, HR, sales, finance, healthcare, education, and more.",
  },
};

export default function JobCategoriesPage() {
  return <JobCategoriesClient />;
}
