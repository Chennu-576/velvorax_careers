"use client";

import React, { useState, Suspense } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Shield, Lock, Mail, Eye, EyeOff, AlertCircle, ArrowRight } from "lucide-react";
import Logo from "@/components/layout/Logo";
import { API_BASE_URL, saveAuth } from "@/lib/api";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const returnUrl = searchParams.get("redirect");

  const [selectedRole, setSelectedRole] = useState<"Admin" | "Recruiter/HR" | "Candidate">("Candidate");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  React.useEffect(() => {
    const registeredEmail = searchParams.get("email");
    if (registeredEmail) setEmail(registeredEmail);
    if (searchParams.get("registered") === "1") {
      setNotice(
        searchParams.get("verify") === "1"
          ? searchParams.get("email_sent") === "1"
            ? "Registration successful. Check your email and verify your account before logging in."
            : "Registration successful, but we could not deliver the verification email. Use Resend verification below."
          : "Registration successful. You can log in now."
      );
    }
  }, [searchParams]);

  const handleResendVerification = async () => {
    if (!email) {
      setError("Enter your email address before requesting a verification link.");
      return;
    }
    setError(null);
    setNotice(null);
    setResending(true);
    try {
      const res = await fetch(`${API_BASE_URL}/auth/resend-verification`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Unable to resend the verification link.");
      setNotice(
        data.verification_email_sent
          ? "A verification email was sent. Check your inbox and spam folder."
          : "We could not confirm delivery. If your account is unverified, try again later or check the email address."
      );
    } catch {
      setError("Unable to resend the verification link. Please try again later.");
    } finally {
      setResending(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim(), password, role: selectedRole }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Authentication failed. Please verify credentials and selected portal.");
      saveAuth(data.access_token, data.user);
      const dashboard =
        data.role === "ADMIN" || data.role === "SUPER_ADMIN"
          ? "/admin/dashboard"
          : data.role === "RECRUITER"
          ? "/recruiter/dashboard"
          : "/candidate/dashboard";
      const safeReturnUrl =
        returnUrl && (returnUrl === dashboard || returnUrl.startsWith(`${dashboard}/`))
          ? returnUrl
          : dashboard;
      router.push(safeReturnUrl);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const roles: Array<"Admin" | "Recruiter/HR" | "Candidate"> = ["Candidate", "Recruiter/HR", "Admin"];

  return (
    <div className="min-h-screen bg-[#030308] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md bg-[#0D1016] rounded-3xl border border-white/10 p-8 shadow-2xl">
        {/* Header */}
        <div className="text-center mb-6">
          <div className="flex justify-center mb-3">
            <Logo />
          </div>
          <h1 className="text-2xl font-extrabold text-[#F8FAFC]">Sign In to VELVORAX</h1>
          <p className="text-xs text-[#94A3B8] mt-1">
            One unified portal for candidates, recruiters, and platform administrators.
          </p>
        </div>

        {/* Role Selector */}
        <div className="mb-6">
          <label className="block text-xs font-bold uppercase tracking-widest text-[#94A3B8] mb-2">
            Sign in as
          </label>
          <div className="grid grid-cols-3 gap-1 bg-[#0A0A0A] rounded-2xl p-1 border border-white/10">
            {roles.map((role) => (
              <button
                key={role}
                type="button"
                onClick={() => { setSelectedRole(role); setError(null); }}
                className={`py-2.5 text-xs font-bold rounded-xl transition-all ${
                  selectedRole === role
                    ? "bg-[#FACC15] text-[#030308] shadow-sm"
                    : "text-[#94A3B8] hover:text-[#F8FAFC]"
                }`}
              >
                {role}
              </button>
            ))}
          </div>
          <p className="text-[11px] text-[#94A3B8] mt-1.5 text-center">
            Logging in as: <strong className="text-[#FACC15]">{selectedRole}</strong>
          </p>
        </div>

        {error && (
          <div className="mb-5 p-3.5 bg-red-950/60 border border-red-500/40 text-red-400 rounded-xl text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <span className="leading-snug">{error}</span>
          </div>
        )}
        {notice && (
          <div className="mb-5 p-3.5 bg-emerald-950/60 border border-emerald-500/40 text-emerald-400 rounded-xl text-xs">
            {notice}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div>
            <label className="block font-bold text-[#F8FAFC] mb-1">Email Address</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-[#94A3B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="w-full pl-10 pr-3.5 py-3 rounded-xl bg-[#0A0A0A] border border-white/10 text-[#F8FAFC] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#FACC15]/60 text-sm font-medium"
              />
            </div>
          </div>

          <div>
            <label className="block font-bold text-[#F8FAFC] mb-1">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-[#94A3B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type={showPassword ? "text" : "password"}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full pl-10 pr-10 py-3 rounded-xl bg-[#0A0A0A] border border-white/10 text-[#F8FAFC] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#FACC15]/60 text-sm font-medium"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#94A3B8] hover:text-[#FACC15] transition-colors"
              >
                {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between text-xs pt-1">
            <label className="flex items-center gap-1.5 text-[#94A3B8] cursor-pointer">
              <input type="checkbox" className="accent-[#FACC15]" defaultChecked />
              <span>Remember me</span>
            </label>
            <div className="flex items-center gap-3">
              <button
                type="button"
                disabled={resending}
                onClick={handleResendVerification}
                className="text-[#FACC15] font-semibold hover:underline disabled:opacity-50"
              >
                {resending ? "Sending..." : "Resend verification"}
              </button>
              <Link href="/forgot-password" className="text-[#FACC15] font-semibold hover:underline">
                Forgot password?
              </Link>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold text-sm rounded-xl shadow-sm transition-all active:scale-[0.98] flex items-center justify-center gap-2 mt-2 disabled:opacity-60"
          >
            <span>{loading ? "Verifying Credentials..." : `Login as ${selectedRole}`}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-white/10 text-center text-xs text-[#94A3B8]">
          Don&apos;t have an account yet?{" "}
          <Link href="/register" className="font-bold text-[#FACC15] hover:underline">
            Register Here
          </Link>
        </div>

        {/* Security badge */}
        <div className="mt-4 flex items-center justify-center gap-1.5 text-[10px] text-[#94A3B8]/60">
          <Shield className="w-3 h-3" />
          <span>256-bit SSL encrypted · JWT secured session</span>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#030308] flex items-center justify-center text-[#94A3B8] text-sm">Loading authentication...</div>}>
      <LoginForm />
    </Suspense>
  );
}
