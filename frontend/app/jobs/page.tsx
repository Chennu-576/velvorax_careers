import { Metadata } from "next";
import BrowseJobsClient from "./BrowseJobsClient";

export const metadata: Metadata = {
  title: "Browse All Jobs | Latest IT, Non-IT & Fresher Jobs",
  description:
    "Browse all the latest job openings across IT and Non-IT industries. Filter vacancies by location, experience, salary, job type, and category.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/jobs",
  },
  openGraph: {
    title: "Browse All Jobs | Latest IT, Non-IT & Fresher Jobs",
    description:
      "Browse all the latest job openings across IT and Non-IT industries. Filter vacancies by location, experience, salary, job type, and category.",
    url: "https://velvorax-careers.vercel.app/jobs",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Browse All Jobs | Latest IT, Non-IT & Fresher Jobs",
    description:
      "Browse all the latest job openings across IT and Non-IT industries. Filter vacancies by location, experience, salary, job type, and category.",
  },
};

export default function BrowseJobsPage() {
  return <BrowseJobsClient />;
}
