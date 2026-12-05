import { Metadata } from "next";
import CategoryDetailsClient from "./CategoryDetailsClient";

interface PageProps {
  params: Promise<{
    categorySlug: string;
  }>;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { categorySlug } = await params;
  const formattedTitle = categorySlug
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");

  const title = `${formattedTitle} Jobs | Career Opportunities | VELVORAX Careers`;
  const description = `Explore the latest ${formattedTitle} job openings and career opportunities at VELVORAX Careers. Apply to verified vacancies across top employers.`;
  const canonical = `https://velvorax-careers.vercel.app/job-categories/${categorySlug}`;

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
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
    },
  };
}

export default async function SubcategoryDetailsPage({ params }: PageProps) {
  const { categorySlug } = await params;
  return <CategoryDetailsClient categorySlug={categorySlug} />;
}
