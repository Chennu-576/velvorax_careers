import { Metadata } from "next";
import ITJobsClient from "./ITJobsClient";

export const metadata: Metadata = {
  title: "IT Jobs | Software Developer, Testing, Cloud & IT Careers",
  description:
    "Find the latest IT jobs in software development, web development, testing, networking, cybersecurity, cloud computing, data science, and other technology fields.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/it-jobs",
  },
  openGraph: {
    title: "IT Jobs | Software Developer, Testing, Cloud & IT Careers",
    description:
      "Find the latest IT jobs in software development, web development, testing, networking, cybersecurity, cloud computing, data science, and other technology fields.",
    url: "https://velvorax-careers.vercel.app/it-jobs",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "IT Jobs | Software Developer, Testing, Cloud & IT Careers",
    description:
      "Find the latest IT jobs in software development, web development, testing, networking, cybersecurity, cloud computing, data science, and other technology fields.",
  },
};

export default function ITJobsPage() {
  return <ITJobsClient />;
}
