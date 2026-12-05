"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { CheckCircle2, XCircle, Loader2, ArrowRight } from "lucide-react";
import Logo from "@/components/layout/Logo";
import { API_BASE_URL } from "@/lib/api";

function VerifyEmailForm() {
  const searchParams = useSearchParams();
  const token = searchParams.get("token");
  const [status, setStatus] = useState<"loading" | "success" | "error">(token ? "loading" : "error");
  const [message, setMessage] = useState(token ? "Verifying your email address..." : "Invalid verification link.");

  useEffect(() => {
    if (!token) return;

    const verify = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/verify-email`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Verification failed.");
        setStatus("success");
        setMessage(data.message || "Email verified successfully.");
      } catch (error: any) {
        setStatus("error");
        setMessage(error.message);
      }
    };

    verify();
  }, [token]);

  return (
    <div className="min-h-screen bg-[#030308] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md bg-[#0D1016] rounded-3xl border border-white/10 p-8 shadow-2xl text-center">
        <div className="flex justify-center mb-5">
          <Logo />
        </div>

        {status === "loading" && (
          <div className="flex flex-col items-center gap-3">
            <Loader2 className="w-10 h-10 text-[#FACC15] animate-spin" />
            <p className="text-sm text-[#94A3B8]">{message}</p>
          </div>
        )}

        {status === "success" && (
          <div className="flex flex-col items-center gap-3">
            <div className="w-14 h-14 rounded-full bg-emerald-950/60 border border-emerald-500/40 flex items-center justify-center">
              <CheckCircle2 className="w-7 h-7 text-emerald-400" />
            </div>
            <h1 className="text-2xl font-extrabold text-[#F8FAFC]">Email Verified!</h1>
            <p className="text-sm text-emerald-400">{message}</p>
            <Link
              href="/login"
              className="mt-3 inline-flex items-center gap-2 rounded-xl bg-[#FACC15] hover:bg-[#FFD700] px-6 py-3 text-sm font-extrabold text-[#030308] transition-all"
            >
              Continue to Login
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        )}

        {status === "error" && (
          <div className="flex flex-col items-center gap-3">
            <div className="w-14 h-14 rounded-full bg-red-950/60 border border-red-500/40 flex items-center justify-center">
              <XCircle className="w-7 h-7 text-red-400" />
            </div>
            <h1 className="text-2xl font-extrabold text-[#F8FAFC]">Verification Failed</h1>
            <p className="text-sm text-red-400">{message}</p>
            <Link
              href="/login"
              className="mt-3 inline-flex items-center gap-2 rounded-xl bg-[#FACC15] hover:bg-[#FFD700] px-6 py-3 text-sm font-extrabold text-[#030308] transition-all"
            >
              Back to Login
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-[#030308] flex items-center justify-center text-[#94A3B8] text-sm">
        Verifying email...
      </div>
    }>
      <VerifyEmailForm />
    </Suspense>
  );
}
