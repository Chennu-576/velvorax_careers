import { Metadata } from "next";
import NonITJobsClient from "./NonITJobsClient";

export const metadata: Metadata = {
  title: "Non-IT Jobs | HR, Sales, Finance, Marketing & Other Careers",
  description:
    "Explore the latest Non-IT job vacancies in HR, recruitment, sales, marketing, finance, administration, customer support, healthcare, education, and more.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/non-it-jobs",
  },
  openGraph: {
    title: "Non-IT Jobs | HR, Sales, Finance, Marketing & Other Careers",
    description:
      "Explore the latest Non-IT job vacancies in HR, recruitment, sales, marketing, finance, administration, customer support, healthcare, education, and more.",
    url: "https://velvorax-careers.vercel.app/non-it-jobs",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Non-IT Jobs | HR, Sales, Finance, Marketing & Other Careers",
    description:
      "Explore the latest Non-IT job vacancies in HR, recruitment, sales, marketing, finance, administration, customer support, healthcare, education, and more.",
  },
};

export default function NonITJobsPage() {
  return <NonITJobsClient />;
}
