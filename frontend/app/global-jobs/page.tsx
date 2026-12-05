import { Metadata } from "next";
import GlobalJobsClient from "./GlobalJobsClient";

export const metadata: Metadata = {
  title: "Global Job Opportunities | International Jobs & Overseas Careers",
  description:
    "Discover international job opportunities across the USA, UK, Canada, Australia, UAE, Germany, and other countries. Explore global IT and Non-IT careers.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/global-jobs",
  },
  openGraph: {
    title: "Global Job Opportunities | International Jobs & Overseas Careers",
    description:
      "Discover international job opportunities across the USA, UK, Canada, Australia, UAE, Germany, and other countries. Explore global IT and Non-IT careers.",
    url: "https://velvorax-careers.vercel.app/global-jobs",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Global Job Opportunities | International Jobs & Overseas Careers",
    description:
      "Discover international job opportunities across the USA, UK, Canada, Australia, UAE, Germany, and other countries. Explore global IT and Non-IT careers.",
  },
};

export default function GlobalJobsPage() {
  return <GlobalJobsClient />;
}
