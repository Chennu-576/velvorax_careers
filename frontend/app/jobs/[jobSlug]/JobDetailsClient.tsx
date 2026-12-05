"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  MapPin,
  Briefcase,
  DollarSign,
  Calendar,
  Building2,
  CheckCircle2,
  Share2,
  Bookmark,
  Send,
  AlertCircle,
  FileText,
  Clock,
  ArrowLeft,
  Check,
  X
} from "lucide-react";
import { API_BASE_URL, getAuthToken, getAuthUser } from "@/lib/api";
import { loadRazorpayCheckout, openRazorpayCheckout, RazorpayOrder } from "@/lib/razorpay";

interface JobDetailsClientProps {
  jobSlug: string;
  initialJob?: any;
}

export default function JobDetailsClient({ jobSlug, initialJob }: JobDetailsClientProps) {
  const router = useRouter();

  const [job, setJob] = useState<any>(initialJob || null);
  const [loading, setLoading] = useState(!initialJob);
  const [error, setError] = useState<string | null>(null);

  // Application Modal state
  const [applyModalOpen, setApplyModalOpen] = useState(false);
  const [resumes, setResumes] = useState<any[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [coverLetter, setCoverLetter] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [appliedSuccess, setAppliedSuccess] = useState(false);
  const [applyError, setApplyError] = useState<string | null>(null);
  const [availableCredits, setAvailableCredits] = useState<number | null>(null);
  const [purchasingCredits, setPurchasingCredits] = useState(false);

  // Saved job state
  const [isSaved, setIsSaved] = useState(false);

  useEffect(() => {
    if (!initialJob) {
      const loadJob = async () => {
        try {
          const res = await fetch(`${API_BASE_URL}/jobs/${jobSlug}`);
          if (!res.ok) {
            throw new Error("Job not found.");
          }
          const data = await res.json();
          setJob(data);
        } catch (err: any) {
          setError(err.message || "Failed to load job details.");
        } finally {
          setLoading(false);
        }
      };
      if (jobSlug) {
        loadJob();
      }
    }
  }, [jobSlug, initialJob]);

  // Load candidate resumes if logged in
  const handleOpenApplyModal = async () => {
    const token = getAuthToken();
    const user = getAuthUser();

    if (!token || !user) {
      // Redirect to unified login with return URL
      router.push(`/login?redirect=/jobs/${jobSlug}`);
      return;
    }

    if (user.role !== "CANDIDATE") {
      alert("Only registered candidate accounts can apply for job postings.");
      return;
    }

    setApplyModalOpen(true);
    setApplyError(null);
    setAvailableCredits(null);

    try {
      const [res, creditsRes] = await Promise.all([
        fetch(`${API_BASE_URL}/candidates/me/resumes`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`${API_BASE_URL}/payments/candidate/credits`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);
      if (res.ok) {
        const data = await res.json();
        setResumes(data);
        const def = data.find((r: any) => r.is_default);
        if (def) setSelectedResumeId(def.id);
        else if (data.length > 0) setSelectedResumeId(data[0].id);
      }
      if (creditsRes.ok) {
        const creditData = await creditsRes.json();
        setAvailableCredits(creditData.available_credits ?? 0);
      }
    } catch (err) {
      console.error("Error loading resumes:", err);
    }
  };

  const handlePurchaseCredits = async () => {
    const token = getAuthToken();
    if (!token) {
      router.push(`/login?redirect=/jobs/${jobSlug}`);
      return;
    }

    setPurchasingCredits(true);
    setApplyError(null);
    try {
      const scriptLoaded = await loadRazorpayCheckout();
      if (!scriptLoaded) throw new Error("Payment checkout could not be loaded. Please try again.");

      const orderResponse = await fetch(`${API_BASE_URL}/payments/candidate/orders`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const orderData = await orderResponse.json();
      if (!orderResponse.ok) throw new Error(orderData.detail || "Could not create payment order.");
      const order = orderData as RazorpayOrder;

      openRazorpayCheckout({
        key: order.key_id,
        amount: order.amount,
        currency: order.currency,
        name: "VELVORAX Careers",
        image: `${window.location.origin}/images/logos/logo_velvorax.jpeg`,
        description: "3 job application credits",
        order_id: order.order_id,
        prefill: { name: getAuthUser()?.full_name, email: getAuthUser()?.email },
        theme: { color: "#FACC15" },
        handler: async (payment) => {
          try {
            const verifyResponse = await fetch(`${API_BASE_URL}/payments/candidate/verify`, {
              method: "POST",
              headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
              body: JSON.stringify(payment),
            });
            const verifyData = await verifyResponse.json();
            if (!verifyResponse.ok) throw new Error(verifyData.detail || "Payment verification failed.");
            const creditsResponse = await fetch(`${API_BASE_URL}/payments/candidate/credits`, {
              headers: { Authorization: `Bearer ${token}` },
            });
            if (creditsResponse.ok) {
              const creditsData = await creditsResponse.json();
              setAvailableCredits(creditsData.available_credits ?? 0);
            }
            setApplyError("Payment confirmed. Your application credits are ready.");
          } catch (error) {
            setApplyError(error instanceof Error ? error.message : "Payment verification is pending.");
          } finally {
            setPurchasingCredits(false);
          }
        },
        onPaymentFailed: () => setApplyError("Payment failed. No credits were added; you can retry."),
        modal: { ondismiss: () => setPurchasingCredits(false) },
      });
    } catch (error) {
      setApplyError(error instanceof Error ? error.message : "Could not start payment.");
      setPurchasingCredits(false);
    }
  };

  const handleApplySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setApplyError(null);

    const token = getAuthToken();
    try {
      const res = await fetch(`${API_BASE_URL}/applications`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          job_id: job.id,
          resume_id: selectedResumeId,
          cover_letter: coverLetter,
        }),
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        if (res.status === 402) setAvailableCredits(0);
        throw new Error(errJson.detail || "Application submission failed.");
      }

      setAppliedSuccess(true);
      setAvailableCredits((credits) => credits === null ? null : Math.max(0, credits - 1));
    } catch (err: any) {
      setApplyError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveJobToggle = async () => {
    const token = getAuthToken();
    if (!token) {
      router.push(`/login?redirect=/jobs/${jobSlug}`);
      return;
    }

    try {
      if (isSaved) {
        await fetch(`${API_BASE_URL}/candidates/me/saved-jobs/${job.id}`, {
          method: "DELETE",
          headers: { Authorization: `Bearer ${token}` },
        });
        setIsSaved(false);
      } else {
        await fetch(`${API_BASE_URL}/candidates/me/saved-jobs/${job.id}`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        });
        setIsSaved(true);
      }
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#030308] text-[#94A3B8] flex items-center justify-center">
        <p className="text-sm font-semibold">Loading position details...</p>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="min-h-screen bg-[#030308] text-[#F8FAFC] flex flex-col items-center justify-center p-6 text-center">
        <AlertCircle className="w-12 h-12 text-rose-500 mx-auto mb-3" />
        <h2 className="text-2xl font-bold">Position Unavailable</h2>
        <p className="text-xs text-[#94A3B8] mt-1">{error}</p>
        <Link
          href="/jobs"
          className="mt-6 inline-flex items-center gap-2 px-6 py-3 bg-[#FACC15] font-bold text-xs text-black rounded-xl hover:bg-[#FFD700] transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Browse Active Jobs</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#030308] text-[#F8FAFC]">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        {/* Back button */}
        <Link
          href="/jobs"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-[#94A3B8] hover:text-[#FACC15] mb-6 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          <span>Back to Opportunities</span>
        </Link>

        {/* Main Header Card */}
        <div className="bg-[#0D1016] rounded-3xl border border-white/10 p-6 sm:p-8 shadow-xl mb-8">
          <div className="flex flex-col md:flex-row md:items-start justify-between gap-6 pb-6 border-b border-white/10">
            <div className="flex items-start gap-4">
              <div className="w-16 h-16 rounded-2xl bg-[#030308] border border-white/10 flex items-center justify-center overflow-hidden flex-shrink-0">
                {job.company?.logo_url ? (
                  <img
                    src={job.company.logo_url}
                    alt={job.company.name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <Building2 className="w-8 h-8 text-[#FACC15]" />
                )}
              </div>

              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-[#94A3B8]">
                    {job.company?.name || "VELVORAX Software Solutions"}
                  </span>
                  {job.company?.is_verified && (
                    <span title="Verified Hiring Partner">
                      <CheckCircle2 className="w-4 h-4 text-[#FACC15]" />
                    </span>
                  )}
                </div>
                <h1 className="text-2xl sm:text-3xl font-black text-[#F8FAFC] mt-1">
                  {job.title}
                </h1>
                <div className="flex flex-wrap items-center gap-4 text-xs text-[#94A3B8] mt-2">
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5 text-slate-500" />
                    {job.city ? `${job.city}, ${job.country}` : job.country}
                  </span>
                  <span className="flex items-center gap-1">
                    <Briefcase className="w-3.5 h-3.5 text-slate-500" />
                    {job.employment_type} • {job.work_arrangement}
                  </span>
                  <span className="flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5 text-slate-500" />
                    Posted {new Date(job.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>
            </div>

            {/* Action CTAs */}
            <div className="flex items-center gap-3 flex-shrink-0">
              <button
                onClick={handleSaveJobToggle}
                className={`p-3 rounded-xl border transition-all ${
                  isSaved
                    ? "bg-[#FACC15]/20 text-[#FACC15] border-[#FACC15]"
                    : "bg-[#030308] text-[#94A3B8] border-white/10 hover:text-white hover:border-white/20"
                }`}
                title={isSaved ? "Saved" : "Save Job"}
              >
                <Bookmark className="w-5 h-5" />
              </button>
              <button
                onClick={handleOpenApplyModal}
                className="px-7 py-3 bg-[#FACC15] hover:bg-[#FFD700] text-black font-extrabold text-sm rounded-xl shadow-md transition-all active:scale-95"
              >
                Apply for this Position
              </button>
            </div>
          </div>

          {/* Highlight Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-6 text-xs">
            <div className="p-4 bg-[#030308] rounded-xl border border-white/10">
              <span className="text-[#94A3B8] block">Experience Level</span>
              <span className="font-bold text-[#F8FAFC] text-sm mt-1 block">
                {job.experience_level} ({job.experience_min_years || 0}+ yrs)
              </span>
            </div>

            <div className="p-4 bg-[#030308] rounded-xl border border-white/10">
              <span className="text-[#94A3B8] block">Offered Compensation</span>
              <span className="font-bold text-[#FACC15] text-sm mt-1 block">
                {job.salary_min
                  ? `${job.salary_currency} ${job.salary_min.toLocaleString()} - ${
                      job.salary_max ? job.salary_max.toLocaleString() : ""
                    }`
                  : "Negotiable / Standard"}
              </span>
            </div>

            <div className="p-4 bg-[#030308] rounded-xl border border-white/10">
              <span className="text-[#94A3B8] block">Work Arrangement</span>
              <span className="font-bold text-[#F8FAFC] text-sm mt-1 block">
                {job.work_arrangement}
              </span>
            </div>

            <div className="p-4 bg-[#030308] rounded-xl border border-white/10">
              <span className="text-[#94A3B8] block">Vacancies</span>
              <span className="font-bold text-[#F8FAFC] text-sm mt-1 block">
                {job.openings} Openings
              </span>
            </div>
          </div>
        </div>

        {/* Main Content Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Left Column: Job Description & Qualifications */}
          <div className="lg:col-span-2 space-y-8 bg-[#0D1016] p-8 rounded-3xl border border-white/10 shadow-lg">
            <div>
              <h3 className="text-xs font-bold text-[#FACC15] uppercase tracking-wider mb-3">
                Role Overview
              </h3>
              <p className="text-sm text-[#94A3B8] leading-relaxed whitespace-pre-line">
                {job.description}
              </p>
            </div>

            {job.responsibilities && (
              <div>
                <h3 className="text-xs font-bold text-[#FACC15] uppercase tracking-wider mb-3">
                  Key Responsibilities
                </h3>
                <p className="text-sm text-[#94A3B8] leading-relaxed whitespace-pre-line">
                  {job.responsibilities}
                </p>
              </div>
            )}

            {job.qualifications && (
              <div>
                <h3 className="text-xs font-bold text-[#FACC15] uppercase tracking-wider mb-3">
                  Required Qualifications & Skills
                </h3>
                <p className="text-sm text-[#94A3B8] leading-relaxed whitespace-pre-line">
                  {job.qualifications}
                </p>
              </div>
            )}

            {job.benefits && (
              <div>
                <h3 className="text-xs font-bold text-[#FACC15] uppercase tracking-wider mb-3">
                  Compensation & Perks
                </h3>
                <p className="text-sm text-[#94A3B8] leading-relaxed whitespace-pre-line">
                  {job.benefits}
                </p>
              </div>
            )}
          </div>

          {/* Right Column: Company Info & Required Skills */}
          <div className="space-y-6">
            {/* Skills Pill Box */}
            <div className="bg-[#0D1016] p-6 rounded-2xl border border-white/10 shadow-md">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[#FACC15] mb-3">
                Core Technologies & Skills
              </h4>
              <div className="flex flex-wrap gap-2">
                {job.skills && job.skills.length > 0 ? (
                  job.skills.map((s: any, idx: number) => (
                    <span
                      key={idx}
                      className="px-3 py-1 rounded-lg text-xs font-semibold bg-[#030308] text-[#F8FAFC] border border-white/10"
                    >
                      {s.skill_name}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-[#94A3B8]">Standard domain skills</span>
                )}
              </div>
            </div>

            {/* Hiring Company Details */}
            <div className="bg-[#0D1016] p-6 rounded-2xl border border-white/10 shadow-md space-y-4">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[#FACC15]">
                About the Organization
              </h4>
              <div>
                <h5 className="font-bold text-sm text-[#F8FAFC]">
                  {job.company?.name || "VELVORAX Software Solutions"}
                </h5>
                <p className="text-xs text-[#94A3B8] mt-1 leading-relaxed">
                  {job.company?.description ||
                    "AI-powered automation and CRM enterprise technology solutions."}
                </p>
              </div>
              {job.company?.website && (
                <a
                  href={job.company.website}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-block text-xs font-bold text-[#FACC15] hover:text-[#FFD700] hover:underline transition-colors"
                >
                  Visit Company Website →
                </a>
              )}
            </div>
          </div>
        </div>

        {/* APPLICATION MODAL WORKFLOW */}
        {applyModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm">
            <div className="bg-[#0D1016] rounded-3xl max-w-lg w-full p-6 sm:p-8 shadow-2xl border border-white/10">
              <div className="flex items-center justify-between pb-4 border-b border-white/10">
                <div>
                  <h3 className="text-lg font-bold text-[#F8FAFC]">
                    Apply for {job.title}
                  </h3>
                  <span className="text-xs text-[#94A3B8]">
                    {job.company?.name} • {job.city || job.country}
                  </span>
                </div>
                <button
                  onClick={() => setApplyModalOpen(false)}
                  className="text-slate-400 hover:text-white text-xl"
                >
                  ✕
                </button>
              </div>

              {appliedSuccess ? (
                <div className="py-8 text-center space-y-3">
                  <CheckCircle2 className="w-14 h-14 text-[#FACC15] mx-auto" />
                  <h4 className="text-lg font-bold text-[#F8FAFC]">Application Submitted!</h4>
                  <p className="text-xs text-[#94A3B8] max-w-xs mx-auto">
                    Your profile and resume were saved in the PostgreSQL database. The hiring team has been notified.
                  </p>
                  <div className="pt-4 flex gap-3 justify-center">
                    <Link
                      href="/candidate/dashboard"
                      className="px-5 py-2.5 bg-[#FACC15] text-black font-extrabold text-xs rounded-xl hover:bg-[#FFD700] transition-colors"
                    >
                      View My Applications
                    </Link>
                    <button
                      onClick={() => {
                        setApplyModalOpen(false);
                        setAppliedSuccess(false);
                      }}
                      className="px-4 py-2.5 border border-white/10 text-[#F8FAFC] font-semibold text-xs rounded-xl hover:bg-[#030308] transition-colors"
                    >
                      Close
                    </button>
                  </div>
                </div>
              ) : (
                <form onSubmit={handleApplySubmit} className="mt-5 space-y-4 text-xs">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 rounded-xl border border-white/10 bg-[#030308] p-3">
                    <span className="text-[#CBD5E1]">
                      {availableCredits === null ? "Application credits" : `${availableCredits} application credit${availableCredits === 1 ? "" : "s"} available`}
                    </span>
                    {(availableCredits ?? 0) < 1 && (
                      <button
                        type="button"
                        onClick={handlePurchaseCredits}
                        disabled={purchasingCredits}
                        className="w-full sm:w-auto rounded-lg bg-[#FACC15] px-3 py-2 font-extrabold text-[#030308] disabled:opacity-60"
                      >
                        {purchasingCredits ? "Opening checkout…" : "Buy ₹10 · 3 credits"}
                      </button>
                    )}
                  </div>
                  {applyError && (
                    <div className="p-3 bg-slate-900 border border-white/10 text-slate-200 rounded-xl font-medium">
                      {applyError}
                    </div>
                  )}

                  {/* Resume Selection */}
                  <div>
                    <label className="block font-bold text-[#F8FAFC] mb-2">
                      Select Resume from Vault
                    </label>
                    {resumes.length > 0 ? (
                      <div className="space-y-2">
                        {resumes.map((r) => (
                          <label
                            key={r.id}
                            className={`flex items-center justify-between p-3 rounded-xl border cursor-pointer transition-all ${
                              selectedResumeId === r.id
                                ? "bg-[#FACC15]/15 border-[#FACC15] font-bold text-[#FACC15]"
                                : "border-white/10 bg-[#030308] hover:border-white/20 text-[#F8FAFC]"
                            }`}
                          >
                            <div className="flex items-center gap-2">
                              <input
                                type="radio"
                                name="selectedResume"
                                checked={selectedResumeId === r.id}
                                onChange={() => setSelectedResumeId(r.id)}
                                className="accent-[#FACC15]"
                              />
                              <FileText className="w-4 h-4 text-[#FACC15]" />
                              <span className="truncate max-w-[200px]">{r.original_filename}</span>
                            </div>
                            <span className="text-[11px] text-[#94A3B8]">
                              {(r.file_size_bytes / 1024).toFixed(1)} KB
                            </span>
                          </label>
                        ))}
                      </div>
                    ) : (
                      <div className="p-4 bg-[#030308] rounded-xl border border-white/10 text-center">
                        <p className="text-[#94A3B8] mb-2">
                          No resumes found in your vault.
                        </p>
                        <Link
                          href="/candidate/dashboard"
                          className="text-[#FACC15] font-bold underline"
                        >
                          Upload a Resume in Candidate Dashboard
                        </Link>
                      </div>
                    )}
                  </div>

                  {/* Cover letter */}
                  <div>
                    <label className="block font-bold text-[#F8FAFC] mb-1">
                      Cover Letter or Note to Recruiter (Optional)
                    </label>
                    <textarea
                      rows={4}
                      value={coverLetter}
                      onChange={(e) => setCoverLetter(e.target.value)}
                      placeholder="Highlight your relevant experience, project links, or availability..."
                      className="w-full p-3 rounded-xl border border-white/10 bg-[#030308] text-[#F8FAFC] placeholder-slate-500 focus:outline-none focus:border-[#FACC15]"
                    />
                  </div>

                  <div className="pt-2">
                    <button
                      type="submit"
                      disabled={submitting || availableCredits === 0}
                      className="w-full py-3 bg-[#FACC15] hover:bg-[#FFD700] text-black font-extrabold rounded-xl shadow-md transition-all text-sm disabled:opacity-50"
                    >
                      {submitting ? "Transmitting Application..." : "Confirm & Submit Application"}
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
