"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Menu, X, UserCircle, LogOut, LayoutDashboard, ArrowRight } from "lucide-react";
import Logo from "./Logo";
import { API_BASE_URL, getAuthToken, getAuthUser, clearAuth, User } from "@/lib/api";

export default function Header() {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    setUser(getAuthUser());
  }, [pathname]);

  const handleLogout = () => {
    void fetch(`${API_BASE_URL}/auth/logout`, {
      method: "POST",
      credentials: "include",
      headers: {
        ...(getAuthToken()
          ? { Authorization: `Bearer ${getAuthToken()}` }
          : {}),
      },
    }).then((response) => {
      if (!response.ok) {
        console.error(`Logout request failed with HTTP ${response.status}.`);
      }
    }).catch((error: unknown) => {
      console.error("Logout request failed.", error);
    });
    clearAuth();
    setUser(null);
    router.push("/login");
  };

  const navLinks = [
    { label: "Home", href: "/" },
    { label: "About", href: "/about" },
    { label: "Browse Jobs", href: "/jobs" },
    { label: "IT Jobs", href: "/it-jobs" },
    { label: "Non-IT Jobs", href: "/non-it-jobs" },
    { label: "Job Categories", href: "/job-categories" },
    { label: "Global Opportunities", href: "/global-jobs" },
    { label: "Blog", href: "/blog" },
  ];

  const getDashboardUrl = () => {
    if (!user) return "/login";
    if (user.role === "ADMIN" || user.role === "SUPER_ADMIN") return "/admin/dashboard";
    if (user.role === "RECRUITER") return "/recruiter/dashboard";
    return "/candidate/dashboard";
  };

  return (
    <header className="sticky top-0 z-50 w-full bg-[#030308]/95 backdrop-blur-md border-b border-white/10 shadow-lg transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
        {/* Left Side: VELVORAX Logo */}
        <div className="flex-shrink-0">
          <Logo variant="light" />
        </div>

        {/* Center / Right Nav Links (Desktop) */}
        <nav className="hidden lg:flex items-center gap-1 xl:gap-2">
          {navLinks.map((link) => {
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`relative px-3 py-2 text-sm font-semibold transition-colors rounded-lg ${
                  isActive
                    ? "text-[#FACC15] font-bold"
                    : "text-slate-300 hover:text-[#FACC15] hover:bg-white/5"
                }`}
              >
                {link.label}
                {isActive && (
                  <span className="absolute bottom-0 left-3 right-3 h-0.5 bg-[#FACC15] rounded-full shadow-[0_0_8px_rgba(250,204,21,0.6)]" />
                )}
              </Link>
            );
          })}
        </nav>

        {/* Right-side Actions */}
        <div className="hidden lg:flex items-center gap-3">
          {user ? (
            <div className="flex items-center gap-3">
              <Link
                href={getDashboardUrl()}
                className="flex items-center gap-2 px-4 py-2 text-sm font-semibold bg-[#0D1016] text-[#F8FAFC] border border-white/10 rounded-xl shadow-xs hover:border-[#FACC15]/50 hover:bg-[#131822] transition-all"
              >
                <LayoutDashboard className="w-4 h-4 text-[#FACC15]" />
                <span>
                  {user.role === "ADMIN" || user.role === "SUPER_ADMIN"
                    ? "Admin Portal"
                    : user.role === "RECRUITER"
                    ? "Recruiter Portal"
                    : "My Dashboard"}
                </span>
              </Link>
              <button
                onClick={handleLogout}
                className="p-2 text-slate-400 hover:text-red-400 hover:bg-white/5 rounded-lg transition-colors"
                title="Logout"
              >
                <LogOut className="w-5 h-5" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3">
              <Link
                href="/login"
                className="px-4 py-2 text-sm font-semibold text-slate-300 hover:text-[#FACC15] transition-colors"
              >
                Login
              </Link>
              <Link
                href="/register"
                className="flex items-center gap-1.5 px-4 py-2 text-sm font-extrabold bg-[#FACC15] text-[#030308] rounded-xl shadow-xs hover:bg-[#FFD700] transition-all transform active:scale-95"
              >
                <span>Get Started</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          )}
        </div>

        {/* Mobile Menu Hamburger */}
        <div className="lg:hidden flex items-center">
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2.5 rounded-xl text-slate-200 hover:bg-white/10 transition-colors"
            aria-label="Toggle mobile menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6 text-[#FACC15]" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="lg:hidden border-b border-white/10 bg-[#0D1016] px-4 pt-3 pb-6 space-y-2 animate-fadeIn shadow-2xl">
          {navLinks.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              onClick={() => setMobileMenuOpen(false)}
              className={`block px-4 py-3 rounded-xl text-sm font-semibold min-h-[44px] flex items-center transition-colors ${
                pathname === link.href
                  ? "bg-[#FACC15]/15 text-[#FACC15] font-bold border border-[#FACC15]/30"
                  : "text-slate-300 hover:bg-white/5 hover:text-[#FACC15]"
              }`}
            >
              {link.label}
            </Link>
          ))}
          <div className="pt-4 border-t border-white/10 flex flex-col gap-2.5">
            {user ? (
              <>
                <Link
                  href={getDashboardUrl()}
                  onClick={() => setMobileMenuOpen(false)}
                  className="w-full flex items-center justify-center gap-2 px-4 py-3 text-sm font-bold bg-[#030308] text-white border border-white/15 rounded-xl shadow-xs"
                >
                  <LayoutDashboard className="w-4 h-4 text-[#FACC15]" />
                  <span>Enter Dashboard</span>
                </Link>
                <button
                  onClick={() => {
                    setMobileMenuOpen(false);
                    handleLogout();
                  }}
                  className="w-full flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-medium text-red-400 hover:bg-red-500/10 rounded-xl"
                >
                  <LogOut className="w-4 h-4" />
                  <span>Logout</span>
                </button>
              </>
            ) : (
              <>
                <Link
                  href="/login"
                  onClick={() => setMobileMenuOpen(false)}
                  className="w-full text-center px-4 py-3 text-sm font-semibold border border-white/15 text-slate-200 hover:text-white rounded-xl bg-white/5"
                >
                  Login
                </Link>
                <Link
                  href="/register"
                  onClick={() => setMobileMenuOpen(false)}
                  className="w-full text-center px-4 py-3 text-sm font-extrabold bg-[#FACC15] text-[#030308] hover:bg-[#FFD700] rounded-xl shadow-xs"
                >
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
