import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Header from "@/components/layout/Header";
import Footer from "@/components/layout/Footer";

const inter = Inter({
  subsets: ["latin"],
  display: "swap",
  variable: "--font-inter",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://velvorax-careers.vercel.app"),
  title: {
    default: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
    template: "%s | VELVORAX Careers",
  },
  description:
    "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities. Find your next job today.",
  keywords: [
    "VELVORAX Careers",
    "IT Jobs India",
    "Non-IT Jobs",
    "Software Developer Jobs",
    "AI Careers",
    "Remote Jobs",
    "Hyderabad IT Recruitment",
  ],
  alternates: {
    canonical: "https://velvorax-careers.vercel.app",
  },
  openGraph: {
    title: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
    description:
      "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities.",
    url: "https://velvorax-careers.vercel.app",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Find IT & Non-IT Jobs | Latest Jobs & Career Opportunities",
    description:
      "Explore the latest IT and Non-IT job opportunities, fresher jobs, experienced vacancies, internships, and global career opportunities.",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={`min-h-screen flex flex-col antialiased bg-[#030308] text-[#F8FAFC] selection:bg-brand-yellow/30 selection:text-[#FACC15] ${inter.variable}`}>
        <Header />
        <main className="flex-grow">{children}</main>
        <Footer />
      </body>
    </html>
  );
}



