import { Metadata } from "next";
import AboutClient from "./AboutClient";

export const metadata: Metadata = {
  title: "About Us | Your Trusted IT & Non-IT Career Portal",
  description:
    "Learn about our career portal and our mission to connect job seekers with IT, Non-IT, fresher, experienced, and global employment opportunities.",
  alternates: {
    canonical: "https://velvorax-careers.vercel.app/about",
  },
  openGraph: {
    title: "About Us | Your Trusted IT & Non-IT Career Portal",
    description:
      "Learn about our career portal and our mission to connect job seekers with IT, Non-IT, fresher, experienced, and global employment opportunities.",
    url: "https://velvorax-careers.vercel.app/about",
    siteName: "VELVORAX Careers",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "About Us | Your Trusted IT & Non-IT Career Portal",
    description:
      "Learn about our career portal and our mission to connect job seekers with IT, Non-IT, fresher, experienced, and global employment opportunities.",
  },
};

export default function AboutPage() {
  return <AboutClient />;
}
