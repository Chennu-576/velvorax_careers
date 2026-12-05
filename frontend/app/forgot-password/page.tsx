"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { Mail, ArrowLeft, AlertCircle, CheckCircle2 } from "lucide-react";
import Logo from "@/components/layout/Logo";
import { API_BASE_URL } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setLoading(true);
    setMessage(null);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Unable to submit the password reset request.");
      setMessage(data.message);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to submit the password reset request."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#030308] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <div className="flex justify-center mb-3">
            <Logo />
          </div>
        </div>

        <form
          onSubmit={handleSubmit}
          className="bg-[#0D1016] rounded-3xl border border-white/10 p-8 shadow-2xl"
        >
          <h1 className="text-2xl font-extrabold text-[#F8FAFC]">Forgot Password</h1>
          <p className="mt-2 text-sm text-[#94A3B8]">
            Enter your account email to receive a password reset link.
          </p>

          {error && (
            <div className="mt-5 p-3.5 bg-red-950/60 border border-red-500/40 text-red-400 rounded-xl text-xs flex items-start gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
          {message && (
            <div className="mt-5 p-3.5 bg-emerald-950/60 border border-emerald-500/40 text-emerald-400 rounded-xl text-xs flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{message}</span>
            </div>
          )}

          <label htmlFor="reset-email" className="mt-5 block text-xs font-bold text-[#F8FAFC]">
            Email address
          </label>
          <div className="relative mt-1">
            <Mail className="w-4 h-4 text-[#94A3B8] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              id="reset-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@company.com"
              className="w-full pl-10 pr-3.5 py-3 rounded-xl bg-[#0A0A0A] border border-white/10 text-[#F8FAFC] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#FACC15]/60 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="mt-5 w-full rounded-xl bg-[#FACC15] hover:bg-[#FFD700] px-5 py-3 text-sm font-extrabold text-[#030308] transition-all disabled:opacity-60"
          >
            {loading ? "Submitting..." : "Request reset link"}
          </button>

          <Link
            href="/login"
            className="mt-4 flex items-center justify-center gap-1.5 text-xs font-bold text-[#FACC15] hover:underline"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Back to login
          </Link>
        </form>
      </div>
    </div>
  );
}
