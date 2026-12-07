"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ShieldAlert,
  Users,
  Building,
  Briefcase,
  FileCheck,
  DollarSign,
  TrendingUp,
  CheckCircle2,
  XCircle,
  Eye,
  Send,
  Layers,
  History,
  AlertTriangle
} from "lucide-react";
import { API_BASE_URL, formatISTDate, getAuthToken, getAuthUser } from "@/lib/api";

export default function AdminDashboardPage() {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const [companies, setCompanies] = useState<any[]>([]);
  const [recruiters, setRecruiters] = useState<any[]>([]);
  const [employerRequests, setEmployerRequests] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [commercePayments, setCommercePayments] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [pendingJobs, setPendingJobs] = useState<any[]>([]);
  const [allJobs, setAllJobs] = useState<any[]>([]);
  const [whatsappOverview, setWhatsappOverview] = useState<any>(null);
  const [whatsappConfiguration, setWhatsappConfiguration] = useState<any>(null);
  const [whatsappMessages, setWhatsappMessages] = useState<any[]>([]);
  const [whatsappSection, setWhatsappSection] = useState<"overview" | "history" | "configuration">("overview");
  const [actionError, setActionError] = useState<string | null>(null);
  const [loadErrors, setLoadErrors] = useState<string[]>([]);

  const [activeTab, setActiveTab] = useState<"overview" | "recruiters" | "companies" | "moderation" | "users" | "requests" | "finance" | "audit" | "whatsapp">("overview");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getAuthToken();
    const authUser = getAuthUser();

    if (!token || !authUser) {
      router.push(`/login?redirect=${encodeURIComponent(pathname)}`);
      return;
    }

    if (authUser.role !== "ADMIN" && authUser.role !== "SUPER_ADMIN") {
      router.push("/login");
      return;
    }

    setUser(authUser);
    loadAdminData(token);
  }, []);

  useEffect(() => {
    if (pathname === "/admin/whatsapp") setActiveTab("whatsapp");
  }, [pathname]);

  const loadAdminData = async (token: string) => {
    setLoading(true);
    setLoadErrors([]);

    const loadSection = async <T,>(
      section: string,
      endpoint: string,
      setData: (data: T) => void
    ): Promise<string | null> => {
      try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!response.ok) {
          throw new Error(`Request failed (${response.status} ${response.statusText})`);
        }
        setData(await response.json());
        return null;
      } catch (error) {
        const message = error instanceof Error ? error.message : "Unknown request error";
        console.error(`Unable to load admin ${section}:`, error);
        return `${section}: ${message}`;
      }
    };

    try {
      const errors = await Promise.all([
        loadSection("dashboard statistics", "/admin/dashboard/stats", setStats),
        loadSection("users", "/admin/users", setUsers),
        loadSection("companies", "/admin/companies", setCompanies),
        loadSection("recruiters", "/admin/recruiters", setRecruiters),
        loadSection("employer requests", "/admin/employer-requests", setEmployerRequests),
        loadSection("invoices", "/admin/finance/invoices", setInvoices),
        loadSection("Razorpay transactions", "/payments/admin/transactions", setCommercePayments),
        loadSection("audit logs", "/admin/audit-logs", setAuditLogs),
        loadSection("pending jobs", "/admin/jobs/pending", setPendingJobs),
        loadSection("jobs", "/admin/jobs", setAllJobs),
        loadSection("WhatsApp overview", "/admin/whatsapp/overview", setWhatsappOverview),
        loadSection("WhatsApp configuration", "/admin/whatsapp/configuration", setWhatsappConfiguration),
        loadSection("WhatsApp messages", "/admin/whatsapp/messages", setWhatsappMessages),
      ]);
      setLoadErrors(errors.filter((error): error is string => error !== null));
    } finally {
      setLoading(false);
    }
  };

  const handleToggleUserStatus = async (userId: number, currentActive: boolean) => {
    const token = getAuthToken();
    try {
      const res = await fetch(`${API_BASE_URL}/admin/users/${userId}/status?is_active=${!currentActive}`, {
        method: "PATCH",
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setUsers(users.map((u) => (u.id === userId ? { ...u, is_active: !currentActive } : u)));
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleCompanyDecision = async (companyId: number, action: "APPROVE" | "REJECT" | "REQUEST_INFO") => {
    setActionError(null);
    let reason = "";
    let notes = "";
    if (action === "APPROVE") {
      notes = window.prompt("Optional verification review notes:", "Company details and website verified.") || "";
    } else if (action === "REJECT") {
      reason = window.prompt("Enter mandatory rejection reason for this company:") || "";
      if (reason.trim().length < 3) {
        alert("A rejection reason (at least 3 characters) is required.");
        return;
      }
    } else {
      reason = window.prompt("Specify what additional company information is required:") || "";
      if (reason.trim().length < 3) {
        alert("Please specify the requested information.");
        return;
      }
    }

    const token = getAuthToken();
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE_URL}/admin/companies/${companyId}/verify`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          action,
          reason: reason.trim() || undefined,
          notes: notes.trim() || undefined,
          is_hiring_partner: action === "APPROVE" ? true : false,
        }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "Unable to update company verification.");
      await loadAdminData(token);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Unable to update company verification.");
    }
  };

  const handleRecruiterDecision = async (
    recruiterProfileId: number,
    action: "APPROVE" | "REJECT" | "REQUEST_INFO"
  ) => {
    setActionError(null);
    let reason = "";
    if (action === "REJECT") {
      reason = window.prompt("Enter mandatory rejection reason for this recruiter:") || "";
      if (reason.trim().length < 3) {
        alert("A rejection reason (at least 3 characters) is required.");
        return;
      }
    } else if (action === "REQUEST_INFO") {
      reason = window.prompt("Specify what additional recruiter information is required:") || "";
      if (reason.trim().length < 3) {
        alert("Please specify the requested information.");
        return;
      }
    }

    const token = getAuthToken();
    if (!token) return;
    try {
      const response = await fetch(
        `${API_BASE_URL}/admin/recruiters/${recruiterProfileId}/approval`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            action,
            reason: reason.trim() || undefined,
          }),
        }
      );
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to update recruiter approval.");
      }
      await loadAdminData(token);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Unable to update recruiter approval.");
    }
  };

  const handleUpdateRequestStatus = async (reqId: number, newStatus: string) => {
    const token = getAuthToken();
    try {
      const res = await fetch(`${API_BASE_URL}/admin/employer-requests/${reqId}`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ status: newStatus }),
      });
      if (res.ok) {
        const updated = await res.json();
        setEmployerRequests(employerRequests.map((r) => (r.id === reqId ? updated : r)));
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleApproveJob = async (jobId: number) => {
    setActionError(null);
    const token = getAuthToken();
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE_URL}/admin/jobs/${jobId}/approve`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "Unable to approve vacancy.");
      await loadAdminData(token);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Unable to approve vacancy.");
    }
  };

  const handleRejectJob = async (jobId: number) => {
    setActionError(null);
    const reason = window.prompt("Please enter a mandatory rejection reason for this vacancy:");
    if (!reason || reason.trim().length < 3) {
      alert("A specific rejection reason is required to reject a vacancy.");
      return;
    }
    const token = getAuthToken();
    if (!token) return;
    try {
      const res = await fetch(`${API_BASE_URL}/admin/jobs/${jobId}/reject`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ reason: reason.trim() }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "Unable to reject vacancy.");
      await loadAdminData(token);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Unable to reject vacancy.");
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-20 text-center">
        <p className="text-sm font-semibold text-brand-textSecondary">
          Loading Admin Control Center...
        </p>
      </div>
    );
  }

  return (
    <div className="dashboard-dark max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
      {/* Top Banner */}
      <div className="bg-white rounded-3xl border border-brand-border p-6 sm:p-8 shadow-xs mb-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-2xl bg-brand-deepNavy text-brand-yellow font-extrabold text-2xl flex items-center justify-center">
            <ShieldAlert className="w-8 h-8 text-brand-yellow" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-black text-brand-deepNavy">
                VELVORAX Platform Administration
              </h1>
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-brand-deepNavy text-brand-yellow">
                Admin Center
              </span>
            </div>
            <p className="text-xs text-brand-textSecondary mt-1">
              Logged in as <strong>{user?.full_name}</strong> ({user?.email}) • Full Operations Scope
            </p>
          </div>
        </div>
      </div>

      {actionError && (
        <div className="mb-6 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-xs font-bold text-rose-800 flex items-center justify-between">
          <span>{actionError}</span>
          <button onClick={() => setActionError(null)} className="text-rose-600 underline ml-4">Dismiss</button>
        </div>
      )}
      {loadErrors.length > 0 && (
        <div className="mb-6 p-4 rounded-2xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
          <p className="font-bold">Some Admin sections could not be refreshed:</p>
          <ul className="list-disc list-inside mt-1">
            {loadErrors.map((error) => <li key={error}>{error}</li>)}
          </ul>
        </div>
      )}

      {/* Tabs */}
      <div className="flex items-center gap-2 pb-4 mb-6 border-b border-brand-border overflow-x-auto text-xs font-bold">
        {[
          { key: "overview", label: "Executive Overview" },
          { key: "recruiters", label: `Recruiters (${recruiters.length})` },
          { key: "companies", label: `Companies (${companies.length})` },
          { key: "moderation", label: `Vacancies (${pendingJobs.length} Pending)` },
          { key: "users", label: `Platform Users (${users.length})` },
          { key: "requests", label: `Employer Requests (${employerRequests.length})` },
          { key: "finance", label: `Invoices & Billing (${invoices.length})` },
          { key: "whatsapp", label: "WhatsApp Management" },
          { key: "audit", label: `Audit Trail (${auditLogs.length})` },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => {
              const nextTab = tab.key as typeof activeTab;
              setActiveTab(nextTab);
              if (nextTab === "whatsapp" && pathname !== "/admin/whatsapp") {
                router.push("/admin/whatsapp");
              } else if (nextTab !== "whatsapp" && pathname === "/admin/whatsapp") {
                router.push("/admin/dashboard");
              }
            }}
            className={`px-4 py-2.5 rounded-xl transition-all whitespace-nowrap ${
              activeTab === tab.key
                ? "bg-brand-deepNavy text-brand-yellow shadow-xs"
                : "text-brand-textSecondary hover:text-brand-deepNavy hover:bg-brand-softBg"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>


      {/* OVERVIEW TAB (Real DB statistics) */}
      {activeTab === "overview" && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Candidates &amp; Recruiters</span>
              <span className="text-3xl font-black text-brand-deepNavy block mt-1">{stats?.total_users ?? 0}</span>
              <span className="text-[11px] text-brand-textSecondary block mt-0.5">
                {stats?.total_candidates ?? 0} candidates • {stats?.total_recruiters ?? 0} recruiters
              </span>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Recruiter Approvals</span>
              <span className="text-3xl font-black text-emerald-600 block mt-1">{stats?.verified_recruiters ?? 0}</span>
              <span className="text-[11px] text-brand-textSecondary block mt-0.5">
                {stats?.pending_recruiter_approvals ?? 0} pending • {stats?.rejected_recruiters ?? 0} rejected
              </span>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Company Verifications</span>
              <span className="text-3xl font-black text-brand-corpBlue block mt-1">{stats?.verified_companies ?? 0}</span>
              <span className="text-[11px] text-brand-textSecondary block mt-0.5">
                {stats?.pending_company_verifications ?? 0} pending • {stats?.rejected_companies ?? 0} rejected ({stats?.total_companies ?? 0} total)
              </span>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Verified Payment Revenue</span>
              <span className="text-3xl font-black text-brand-success block mt-1">
                ₹{(stats?.total_successful_payment_amount || 0).toLocaleString("en-IN")}
              </span>
              <span className="text-[11px] text-brand-textSecondary block mt-0.5">
                {stats?.successful_payment_count ?? 0} captured · {stats?.candidate_credit_purchase_count ?? 0} candidate packs · {stats?.recruiter_job_payment_count ?? 0} job posts
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Total Active Jobs</span>
              <span className="text-3xl font-black text-brand-deepNavy block mt-1">{stats?.total_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Pending Approval</span>
              <span className="text-3xl font-black text-amber-600 block mt-1">{stats?.pending_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Published Jobs</span>
              <span className="text-3xl font-black text-emerald-600 block mt-1">{stats?.published_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Rejected / Expired</span>
              <span className="text-3xl font-black text-rose-600 block mt-1">
                {(stats?.rejected_jobs ?? 0)} / {(stats?.expired_jobs ?? 0)}
              </span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Applications &amp; Interviews</span>
              <span className="text-3xl font-black text-brand-warning block mt-1">{stats?.total_applications ?? 0}</span>
              <span className="text-[11px] text-brand-textSecondary block mt-0.5">
                {stats?.total_interviews ?? 0} interviews scheduled
              </span>
            </div>
          </div>
        </div>
      )}

      {/* RECRUITERS TAB */}
      {activeTab === "recruiters" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs space-y-4">
          <div>
            <h3 className="font-bold text-base text-brand-deepNavy">
              Recruiter Accounts &amp; Verification Requests
            </h3>
            <p className="text-xs text-brand-textSecondary mt-0.5">
              Recruiter profile approval is managed independently from company verification. Both must be approved for job posting.
            </p>
          </div>
          <div className="space-y-3">
            {recruiters.map((r) => (
              <div key={r.id} className="p-4 rounded-2xl border border-brand-border bg-brand-softBg flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="space-y-1 text-xs">
                  <div className="flex flex-wrap items-center gap-2">
                    <h4 className="font-bold text-sm text-brand-deepNavy">{r.full_name}</h4>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      r.is_verified ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"
                    }`}>
                      {r.is_verified ? "Email Verified" : "Email Unverified"}
                    </span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                      r.verification_status === "APPROVED"
                        ? "bg-emerald-100 text-emerald-800"
                        : r.verification_status === "PENDING"
                        ? "bg-amber-100 text-amber-800"
                        : r.verification_status === "REJECTED"
                        ? "bg-rose-100 text-rose-800"
                        : r.verification_status === "INFO_REQUIRED"
                        ? "bg-orange-100 text-orange-800"
                        : "bg-slate-100 text-slate-700"
                    }`}>
                      {r.verification_status}
                    </span>
                  </div>
                  <p className="text-brand-textSecondary">
                    {r.email} {r.phone ? `• ${r.phone}` : ""} • {r.designation || "Recruiter"}
                  </p>
                  <p className="text-brand-textSecondary">
                    Company: <strong>{r.company_name || "Unassigned"}</strong> ({r.company_is_verified ? "Company Verified" : r.company_verification_status})
                    {r.verification_submitted_at ? ` • Submitted ${formatISTDate(r.verification_submitted_at, true)}` : ""}
                  </p>
                  {r.rejection_reason && (
                    <p className="text-rose-700"><strong>Rejection reason:</strong> {r.rejection_reason}</p>
                  )}
                  {r.info_request_message && (
                    <p className="text-orange-800"><strong>Info requested:</strong> {r.info_request_message}</p>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  {!r.is_approved && (
                    <button
                      onClick={() => handleRecruiterDecision(r.id, "APPROVE")}
                      disabled={!r.is_verified || !r.is_active}
                      className="px-3 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold disabled:opacity-50"
                    >
                      Approve Recruiter
                    </button>
                  )}
                  <button
                    onClick={() => handleRecruiterDecision(r.id, "REQUEST_INFO")}
                    className="px-3 py-1.5 rounded-xl bg-orange-50 hover:bg-orange-100 text-orange-800 border border-orange-200 text-xs font-bold"
                  >
                    Request Info
                  </button>
                  <button
                    onClick={() => handleRecruiterDecision(r.id, "REJECT")}
                    className="px-3 py-1.5 rounded-xl bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-bold"
                  >
                    {r.is_approved ? "Revoke / Reject" : "Reject"}
                  </button>
                </div>
              </div>
            ))}
            {recruiters.length === 0 && (
              <p className="text-xs text-brand-textSecondary py-6 text-center">No recruiter profiles found.</p>
            )}
          </div>
        </div>
      )}

      {/* VACANCY MODERATION TAB */}
      {activeTab === "moderation" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-bold text-base text-brand-deepNavy">
                Recruiter Vacancy Verification & Moderation
              </h3>
              <p className="text-xs text-brand-textSecondary mt-0.5">
                Review submitted employer positions. Approved vacancies are published globally; rejected vacancies require mandatory guidance.
              </p>
            </div>
            <span className="px-3 py-1 rounded-full text-xs font-bold bg-amber-50 text-amber-800 border border-amber-200">
              {pendingJobs.length} Pending Approval
            </span>
          </div>

          {pendingJobs.length > 0 ? (
            <div className="divide-y divide-brand-border">
              {pendingJobs.map((job) => (
                <div key={job.id} className="py-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-brand-deepNavy text-brand-yellow">
                        {job.job_type}
                      </span>
                      <h4 className="font-bold text-sm text-brand-deepNavy">{job.title}</h4>
                    </div>
                    <p className="text-xs text-brand-textSecondary">
                      Company: <strong>{job.company?.name || "Direct Recruiter"}</strong> • {job.experience_level} • {job.employment_type} • {job.work_arrangement}
                    </p>
                    <p className="text-xs text-brand-textSecondary">
                      Location: {job.city || "Remote"}, {job.state || ""}, {job.country} • Salary: ₹{job.salary_min ? (job.salary_min / 100000).toFixed(1) + 'L' : 'Best in Market'} - ₹{job.salary_max ? (job.salary_max / 100000).toFixed(1) + 'L' : ''}
                    </p>
                    <details className="text-xs text-brand-textSecondary">
                      <summary className="cursor-pointer font-semibold text-brand-deepNavy">
                        View complete details
                      </summary>
                      <div className="mt-2 space-y-2 rounded-xl bg-brand-softBg p-3">
                        <p><strong>Description:</strong> {job.description}</p>
                        {job.responsibilities && <p><strong>Responsibilities:</strong> {job.responsibilities}</p>}
                        {job.qualifications && <p><strong>Qualifications:</strong> {job.qualifications}</p>}
                        {job.benefits && <p><strong>Benefits:</strong> {job.benefits}</p>}
                        <p>
                          <strong>Category:</strong> {job.category?.name || "Not specified"} •{" "}
                          <strong>Experience:</strong> {job.experience_min_years}–{job.experience_max_years ?? "N/A"} years •{" "}
                          <strong>Openings:</strong> {job.openings}
                        </p>
                        <p>
                          <strong>Address:</strong> {[job.address, job.city, job.state, job.pin_code, job.country].filter(Boolean).join(", ") || "Not specified"} •{" "}
                          <strong>Remote eligibility:</strong> {job.remote_eligibility || "Not specified"} •{" "}
                          <strong>Visa sponsorship:</strong> {job.visa_sponsorship ? "Available" : "Not available"}
                        </p>
                        <p>
                          <strong>Salary:</strong> {job.salary_min ?? "Not specified"}–{job.salary_max ?? "Not specified"} {job.salary_currency}
                          {job.is_salary_negotiable ? " (negotiable)" : ""}
                          {job.application_deadline ? ` • Deadline: ${formatISTDate(job.application_deadline, true)}` : ""}
                        </p>
                        <p>
                          <strong>Status:</strong> {job.status} • <strong>Views:</strong> {job.views_count} •{" "}
                          <strong>Applications:</strong> {job.applications_count} •{" "}
                          <strong>Posted:</strong> {formatISTDate(job.created_at, true)}
                        </p>
                      </div>
                    </details>
                    {job.skills && job.skills.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-1">
                        {job.skills.map((s: any, idx: number) => (
                          <span key={idx} className="px-2 py-0.5 rounded-md text-[10px] font-medium bg-brand-softBg text-brand-deepNavy">
                            {s.skill_name || s}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="flex items-center gap-2.5 shrink-0">
                    <button
                      onClick={() => handleApproveJob(job.id)}
                      className="px-4 py-2 text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl shadow-xs flex items-center gap-1.5 transition-all"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Approve & Publish</span>
                    </button>
                    <button
                      onClick={() => handleRejectJob(job.id)}
                      className="px-4 py-2 text-xs font-bold bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 rounded-xl flex items-center gap-1.5 transition-all"
                    >
                      <XCircle className="w-3.5 h-3.5 text-rose-600" />
                      <span>Reject with Reason</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="py-12 text-center text-xs text-brand-textSecondary">
              <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2 opacity-80" />
              <p className="font-semibold text-brand-deepNavy">All clear! No vacancies currently pending moderation.</p>
              <p className="mt-1">When recruiters submit new job positions, they will appear here for verification.</p>
            </div>
          )}

          <div className="mt-8 pt-6 border-t border-brand-border">
            <h4 className="font-bold text-sm text-brand-deepNavy mb-3">
              All Active &amp; Reviewed Vacancies ({allJobs.length})
            </h4>
            {allJobs.length > 0 ? (
              <div className="divide-y divide-brand-border text-xs">
                {allJobs.map((job) => (
                  <div key={job.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                      <span className="font-bold text-brand-deepNavy">{job.title}</span>
                      <span className="text-brand-textSecondary block text-[11px]">
                        {job.company?.name || "Unknown"} • {job.work_arrangement} • {job.country}
                        {job.application_deadline ? ` • Deadline: ${formatISTDate(job.application_deadline)}` : ""}
                      </span>
                      {job.status === "REJECTED" && job.rejection_reason && (
                        <span className="text-rose-700 text-[11px] block">Rejection: {job.rejection_reason}</span>
                      )}
                    </div>
                    <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold self-start sm:self-auto ${
                      job.is_expired
                        ? "bg-slate-100 text-slate-700"
                        : job.status === "PUBLISHED"
                        ? "bg-emerald-100 text-emerald-800"
                        : job.status === "PENDING_APPROVAL"
                        ? "bg-amber-100 text-amber-800"
                        : job.status === "REJECTED"
                        ? "bg-rose-100 text-rose-800"
                        : "bg-brand-softBg text-brand-deepNavy"
                    }`}>
                      {job.is_expired ? "EXPIRED" : job.status}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-brand-textSecondary">No non-archived vacancies found.</p>
            )}
          </div>
        </div>
      )}

      {/* USERS TAB */}
      {activeTab === "users" && (

        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">
            User Accounts Management
          </h3>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-brand-border text-brand-textSecondary uppercase tracking-wider">
                  <th className="pb-3 font-bold">User</th>
                  <th className="pb-3 font-bold">Role</th>
                  <th className="pb-3 font-bold">Status</th>
                  <th className="pb-3 font-bold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-border">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-brand-softBg">
                    <td className="py-3 font-semibold text-brand-deepNavy">
                      <div>{u.full_name}</div>
                      <div className="text-[11px] text-brand-textSecondary font-normal">{u.email}</div>
                    </td>
                    <td className="py-3">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-brand-softBg text-brand-deepNavy border border-brand-border">
                        {u.role}
                      </span>
                    </td>
                    <td className="py-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          u.is_active ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
                        }`}
                      >
                        {u.is_active ? "Active" : "Suspended"}
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => handleToggleUserStatus(u.id, u.is_active)}
                        className="text-xs font-bold text-brand-corpBlue hover:underline"
                      >
                        {u.is_active ? "Deactivate" : "Activate"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* COMPANIES TAB */}
      {activeTab === "companies" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">
            Companies &amp; Verification Directory
          </h3>

          <div className="space-y-4">
            {companies.map((c) => (
              <div
                key={c.id}
                className="p-5 rounded-2xl border border-brand-border bg-brand-softBg space-y-4"
              >
                <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-4">
                  <div className="space-y-1 text-xs">
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="font-bold text-sm text-brand-deepNavy">{c.name}</h4>
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                        c.is_verified
                          ? "bg-emerald-100 text-emerald-800"
                          : c.verification_status === "PENDING"
                          ? "bg-amber-100 text-amber-800"
                          : c.verification_status === "REJECTED"
                          ? "bg-rose-100 text-rose-800"
                          : c.verification_status === "INFO_REQUIRED"
                          ? "bg-orange-100 text-orange-800"
                          : "bg-slate-100 text-slate-700"
                      }`}>
                        {c.is_verified ? "Verified Partner" : c.verification_status}
                      </span>
                    </div>
                    <p className="text-brand-textSecondary">
                      {c.industry || "Industry not set"} • {c.company_size || "Size not set"} • {c.headquarters || c.city || c.country || "Location not set"}
                    </p>
                    {c.address && (
                      <p className="text-brand-textSecondary">Address: {c.address}</p>
                    )}
                    <div className="flex flex-wrap items-center gap-3">
                      {c.website && (
                        <a href={c.website} target="_blank" rel="noopener noreferrer" className="text-brand-corpBlue font-semibold hover:underline">
                          Website →
                        </a>
                      )}
                      {c.verification_evidence_url && (
                        <a href={c.verification_evidence_url} target="_blank" rel="noopener noreferrer" className="text-brand-corpBlue font-semibold hover:underline">
                          Verification Evidence →
                        </a>
                      )}
                      {c.verification_submitted_at && (
                        <span className="text-brand-textSecondary">
                          Submitted {formatISTDate(c.verification_submitted_at, true)}
                        </span>
                      )}
                    </div>
                    {c.description && (
                      <p className="text-brand-textSecondary pt-1">{c.description}</p>
                    )}
                    {c.verification_notes && (
                      <p className="text-brand-textSecondary"><strong>Review notes:</strong> {c.verification_notes}</p>
                    )}
                    {c.rejection_reason && (
                      <p className="text-rose-700"><strong>Rejection reason:</strong> {c.rejection_reason}</p>
                    )}
                    {c.info_request_message && (
                      <p className="text-orange-800"><strong>Info requested:</strong> {c.info_request_message}</p>
                    )}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    {!c.is_verified && (
                      <button
                        onClick={() => handleCompanyDecision(c.id, "APPROVE")}
                        className="px-3 py-1.5 rounded-xl text-xs font-bold bg-brand-yellow text-brand-deepNavy hover:bg-brand-yellowHover"
                      >
                        Verify Company
                      </button>
                    )}
                    <button
                      onClick={() => handleCompanyDecision(c.id, "REQUEST_INFO")}
                      className="px-3 py-1.5 rounded-xl text-xs font-bold bg-orange-50 hover:bg-orange-100 text-orange-800 border border-orange-200"
                    >
                      Request Info
                    </button>
                    <button
                      onClick={() => handleCompanyDecision(c.id, "REJECT")}
                      className="px-3 py-1.5 rounded-xl text-xs font-bold bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200"
                    >
                      {c.is_verified ? "Revoke / Reject" : "Reject"}
                    </button>
                  </div>
                </div>

                <div className="border-t border-brand-border pt-3">
                  <h5 className="text-[11px] font-bold uppercase tracking-wide text-brand-deepNavy">
                    Associated Recruiters
                  </h5>
                  <div className="mt-2 space-y-2">
                    {recruiters.filter((recruiter) => recruiter.company_id === c.id).map((recruiter) => (
                      <div key={recruiter.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 rounded-xl bg-white px-3 py-2">
                        <div>
                          <p className="text-xs font-semibold text-brand-deepNavy">{recruiter.full_name} ({recruiter.designation || "Recruiter"})</p>
                          <p className="text-[11px] text-brand-textSecondary">
                            {recruiter.email} · {recruiter.is_verified ? "Email verified" : "Email pending"} · {recruiter.verification_status}
                          </p>
                        </div>
                        <button
                          disabled={!recruiter.is_approved && (!recruiter.is_verified || !recruiter.is_active)}
                          onClick={() => handleRecruiterDecision(recruiter.id, recruiter.is_approved ? "REJECT" : "APPROVE")}
                          className="rounded-lg border border-brand-border px-3 py-1.5 text-[11px] font-bold text-brand-deepNavy disabled:cursor-not-allowed disabled:opacity-50"
                        >
                          {recruiter.is_approved ? "Revoke approval" : "Approve recruiter"}
                        </button>
                      </div>
                    ))}
                    {!recruiters.some((recruiter) => recruiter.company_id === c.id) && (
                      <p className="text-[11px] text-brand-textSecondary">No recruiter accounts for this company.</p>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* EMPLOYER REQUESTS TAB (Section 13.3 workflow) */}
      {activeTab === "requests" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">
            Employer Hiring Requirements Workflow
          </h3>

          {employerRequests.length > 0 ? (
            <div className="space-y-4">
              {employerRequests.map((req) => (
                <div
                  key={req.id}
                  className="p-5 rounded-2xl border border-brand-border bg-brand-softBg flex flex-col md:flex-row md:items-start justify-between gap-4"
                >
                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-brand-corpBlue">
                      Request #{req.id} • {req.company_name}
                    </span>
                    <h4 className="font-bold text-sm text-brand-deepNavy mt-0.5">
                      {req.job_title} ({req.vacancies_count} vacancies)
                    </h4>
                    <p className="text-xs text-brand-textSecondary mt-0.5">
                      Contact: {req.contact_person} ({req.contact_email} {req.phone})
                    </p>
                    <p className="text-xs text-brand-textPrimary mt-2 bg-white p-3 rounded-xl border border-brand-border">
                      {req.job_description}
                    </p>
                  </div>

                  <div className="flex flex-col gap-2 flex-shrink-0">
                    <span className="px-3 py-1 rounded-full text-xs font-bold text-center bg-brand-deepNavy text-brand-yellow">
                      {req.status}
                    </span>
                    {req.status !== "CONVERTED_TO_JOB" && (
                      <button
                        onClick={() => handleUpdateRequestStatus(req.id, "CONVERTED_TO_JOB")}
                        className="px-3 py-1.5 bg-brand-yellow hover:bg-brand-yellowHover text-brand-deepNavy font-bold rounded-xl text-xs"
                      >
                        Convert to Public Job
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-brand-textSecondary py-8 text-center">
              No employer hiring requests submitted yet.
            </p>
          )}
        </div>
      )}

      {/* FINANCE TAB */}
      {activeTab === "finance" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">Razorpay Transactions</h3>
          <div className="space-y-3">
            {commercePayments.map((payment) => (
              <article key={payment.id} className="p-4 rounded-2xl border border-brand-border bg-brand-softBg">
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
                  <div className="min-w-0 space-y-1 text-xs">
                    <p className="font-bold text-brand-deepNavy">
                      {payment.purpose === "CANDIDATE_CREDITS" ? "Candidate application credits" : "Recruiter job posting"}
                    </p>
                    <p className="text-brand-textSecondary break-all">Order: {payment.razorpay_order_id}</p>
                    {payment.razorpay_payment_id && <p className="text-brand-textSecondary break-all">Payment: {payment.razorpay_payment_id}</p>}
                    <p className="text-brand-textSecondary break-words">{payment.user_name || "Account unavailable"} · {payment.user_email || ""}</p>
                    {payment.job_id && <p className="text-brand-textSecondary">Job: {payment.job_title || `#${payment.job_id}`}</p>}
                    <p className="text-[11px] text-slate-500">{formatISTDate(payment.created_at, true)} · fulfillment {payment.fulfillment_status.toLowerCase()}</p>
                  </div>
                  <div className="flex items-center justify-between sm:justify-end gap-3 shrink-0">
                    <strong className="text-sm text-brand-deepNavy">₹{(payment.amount_paise / 100).toLocaleString("en-IN")}</strong>
                    <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold ${payment.status === "CAPTURED" ? "bg-emerald-100 text-emerald-800" : payment.status === "FAILED" ? "bg-rose-100 text-rose-700" : "bg-amber-100 text-amber-800"}`}>
                      {payment.status}
                    </span>
                  </div>
                </div>
              </article>
            ))}
            {commercePayments.length === 0 && (
              <p className="py-6 text-center text-xs text-brand-textSecondary">No Razorpay transactions recorded yet.</p>
            )}
          </div>

          <h3 className="font-bold text-base text-brand-deepNavy mt-8 mb-4">Existing Corporate Invoices</h3>

          <div className="space-y-3">
            {invoices.map((inv) => (
              <div
                key={inv.id}
                className="p-4 rounded-2xl border border-brand-border bg-brand-softBg flex items-center justify-between"
              >
                <div>
                  <h4 className="font-bold text-xs text-brand-deepNavy">{inv.invoice_number}</h4>
                  <span className="text-[11px] text-brand-textSecondary">
                    Customer: {inv.customer_name} • Total: {inv.currency} {inv.total_amount?.toLocaleString()}
                  </span>
                </div>
                <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-100 text-emerald-800">
                  {inv.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* WHATSAPP MANAGEMENT TAB */}
      {activeTab === "whatsapp" && (
        <div className="space-y-6">
          <div role="tablist" aria-label="WhatsApp management sections" className="flex flex-wrap gap-2 border-b border-brand-border pb-3">
            {[
              ["overview", "Overview"],
              ["history", "Message History"],
              ["configuration", "Configuration"],
            ].map(([section, label]) => (
              <button
                key={section}
                type="button"
                role="tab"
                aria-selected={whatsappSection === section}
                onClick={() => setWhatsappSection(section as typeof whatsappSection)}
                className={`rounded-xl px-4 py-2.5 text-xs font-bold ${
                  whatsappSection === section
                    ? "bg-brand-deepNavy text-brand-yellow"
                    : "text-brand-textSecondary hover:bg-brand-softBg"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {whatsappSection === "overview" && <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ["Total", whatsappOverview?.total_messages ?? 0],
              ["Sent", whatsappOverview?.sent ?? 0],
              ["Delivered", whatsappOverview?.delivered ?? 0],
              ["Read", whatsappOverview?.read ?? 0],
              ["Failed", whatsappOverview?.failed ?? 0],
              ["Pending", whatsappOverview?.pending ?? 0],
              ["Opted In", whatsappOverview?.opted_in_candidates ?? 0],
            ].map(([label, value]) => (
              <div key={label} className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
                <span className="text-xs text-brand-textSecondary font-semibold">{label}</span>
                <span className="text-2xl font-black text-brand-deepNavy block mt-1">{value}</span>
              </div>
            ))}
          </div>}

          {whatsappSection === "configuration" && <section className="bg-white rounded-3xl border border-brand-border p-5 sm:p-7 shadow-xs">
            <h3 className="font-bold text-base text-brand-deepNavy mb-4">WhatsApp Configuration Status</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {[
                ["Integration", whatsappConfiguration?.enabled ? "Enabled" : "Disabled"],
                ["Sender ready", whatsappConfiguration?.send_ready ? "Ready" : "Not ready"],
                ["Webhook ready", whatsappConfiguration?.webhook_ready ? "Ready" : "Not ready"],
                ["Phone Number ID", whatsappConfiguration?.phone_number_id_configured ? "Configured" : "Not configured"],
                ["WABA ID", whatsappConfiguration?.waba_id_configured ? "Configured" : "Not configured"],
                ["Access Token", whatsappConfiguration?.access_token_configured ? "Configured" : "Not configured"],
                ["Webhook Token", whatsappConfiguration?.webhook_verify_token_configured ? "Configured" : "Not configured"],
                ["Graph API", whatsappConfiguration?.graph_api_version || "Not configured"],
                ["Application Template", whatsappConfiguration?.application_template || "Not configured"],
                ["Status Template", whatsappConfiguration?.status_template || "Not configured"],
              ].map(([label, value]) => (
                <div key={label} className="rounded-2xl border border-brand-border bg-brand-softBg p-4">
                  <p className="text-[11px] font-semibold text-brand-textSecondary">{label}</p>
                  <p className="mt-1 break-words text-xs font-bold text-brand-deepNavy">{value}</p>
                </div>
              ))}
            </div>
            <p className="mt-4 text-[11px] text-brand-textSecondary">
              Sensitive credentials are not displayed. Configure them through server environment variables.
            </p>
          </section>}

          {whatsappSection === "history" && <section className="bg-white rounded-3xl border border-brand-border p-5 sm:p-7 shadow-xs">
            <h3 className="font-bold text-base text-brand-deepNavy mb-4">Recent WhatsApp Messages</h3>
            {whatsappMessages.length ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-xs">
                  <thead>
                    <tr className="border-b border-brand-border text-brand-textSecondary">
                      <th className="py-3 pr-4">Candidate</th>
                      <th className="py-3 pr-4">Phone</th>
                      <th className="py-3 pr-4">Application</th>
                      <th className="py-3 pr-4">Template</th>
                      <th className="py-3 pr-4">Status</th>
                      <th className="py-3">Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {whatsappMessages.map((message) => (
                      <tr key={message.id} className="border-b border-brand-border last:border-0">
                        <td className="py-3 pr-4 text-brand-deepNavy">User #{message.candidate_user_id}</td>
                        <td className="py-3 pr-4 text-brand-textSecondary">{message.phone_number}</td>
                        <td className="py-3 pr-4 text-brand-deepNavy">{message.application_id ? `#${message.application_id}` : "-"}</td>
                        <td className="py-3 pr-4 text-brand-textSecondary">{message.template_name}</td>
                        <td className="py-3 pr-4">
                          <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold ${
                            message.delivery_status === "failed" ? "bg-red-100 text-red-700" :
                            message.delivery_status === "delivered" || message.delivery_status === "read" ? "bg-emerald-100 text-emerald-800" :
                            "bg-amber-100 text-amber-800"
                          }`}>
                            {message.delivery_status}
                          </span>
                        </td>
                        <td className="py-3 text-brand-textSecondary">{formatISTDate(message.created_at, true)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="py-8 text-center text-xs text-brand-textSecondary">No WhatsApp messages recorded.</p>
            )}
          </section>}
        </div>
      )}

      {/* AUDIT TRAIL TAB */}
      {activeTab === "audit" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">
            System Security & Operations Audit Trail
          </h3>

          <div className="space-y-2 text-xs">
            {auditLogs.map((log) => (
              <div key={log.id} className="p-3 bg-brand-softBg rounded-xl border border-brand-border flex items-start justify-between">
                <div>
                  <strong className="text-brand-deepNavy">{log.action}</strong>
                  <span className="text-brand-textSecondary block mt-0.5">{log.details}</span>
                </div>
                <span className="text-[10px] text-slate-400 font-mono">
                  {formatISTDate(log.created_at, true)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
