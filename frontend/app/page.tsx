import type { Metadata } from "next";
import HomePageClient from "./HomePageClient";

export const metadata: Metadata = {
  title: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
  description:
    "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities. Find your next job today.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app",
  },
  openGraph: {
    title: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
    description:
      "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities. Find your next job today.",
    url: "https://velvorax-careers.vercel.app",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
    description:
      "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities. Find your next job today.",
  },
};

export default function HomePage() {
  return <HomePageClient />;
}
