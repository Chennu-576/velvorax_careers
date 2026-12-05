import { MetadataRoute } from "next";
import { getAllBlogPosts } from "@/lib/blog-data";

export default function sitemap(): MetadataRoute.Sitemap {
  const baseUrl = "https://velvorax-careers.vercel.app";
  const now = new Date();

  // Static core routes
  const staticRoutes = [
    "",
    "/about",
    "/jobs",
    "/it-jobs",
    "/non-it-jobs",
    "/job-categories",
    "/global-jobs",
    "/blog",
    "/login",
    "/register",
  ].map((route) => ({
    url: `${baseUrl}${route}`,
    lastModified: now,
    changeFrequency: "daily" as const,
    priority: route === "" ? 1.0 : 0.8,
  }));

  // Dynamic blog articles
  const blogRoutes = getAllBlogPosts().map((post) => ({
    url: `${baseUrl}/blog/${post.slug}`,
    lastModified: new Date(post.publishedAt),
    changeFrequency: "weekly" as const,
    priority: 0.7,
  }));

  return [...staticRoutes, ...blogRoutes];
}
