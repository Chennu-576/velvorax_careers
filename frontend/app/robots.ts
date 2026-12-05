import { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/admin/", "/recruiter/", "/candidate/"],
    },
    sitemap: "https://velvorax-careers.vercel.app/sitemap.xml",
  };
}
