"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Briefcase,
  Users,
  Building2,
  Calendar,
  PlusCircle,
  Clock,
  CheckCircle2,
  XCircle,
  FileText,
  Video,
  Send,
  Eye,
  Settings,
  AlertCircle
} from "lucide-react";
import { API_BASE_URL, formatISTDate, getAuthToken, getAuthUser } from "@/lib/api";
import { loadRazorpayCheckout, openRazorpayCheckout, RazorpayOrder } from "@/lib/razorpay";

export default function RecruiterDashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [recruiterProfile, setRecruiterProfile] = useState<any>(null);
  const [company, setCompany] = useState<any>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [applications, setApplications] = useState<any[]>([]);
  const [jobPaymentHistory, setJobPaymentHistory] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);

  const [activeTab, setActiveTab] = useState<"overview" | "jobs" | "applicants" | "post-job" | "company" | "payments">("overview");
  const [loading, setLoading] = useState(true);
  const [submittingVerification, setSubmittingVerification] = useState(false);
  const [verificationFeedback, setVerificationFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [profileUpdateMessage, setProfileUpdateMessage] = useState<string | null>(null);

  // New Job Form State
  const [jobTitle, setJobTitle] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [jobType, setJobType] = useState("IT");
  const [employmentType, setEmploymentType] = useState("Full-time");
  const [workArrangement, setWorkArrangement] = useState("Hybrid");
  const [experienceLevel, setExperienceLevel] = useState("Mid-level");
  const [experienceMinYears, setExperienceMinYears] = useState(3.0);
  const [salaryMin, setSalaryMin] = useState(1200000);
  const [salaryMax, setSalaryMax] = useState(2000000);
  const [salaryCurrency, setSalaryCurrency] = useState("INR");
  const [country, setCountry] = useState("India");
  const [state, setState] = useState("Telangana");
  const [city, setCity] = useState("Hyderabad");
  const [jobDesc, setJobDesc] = useState("");
  const [skillsStr, setSkillsStr] = useState("Python, React, TypeScript, SQL");
  const [applicationDeadline, setApplicationDeadline] = useState("");
  const [creatingJob, setCreatingJob] = useState(false);
  const [jobCreatedMsg, setJobCreatedMsg] = useState(false);
  const [payingJobId, setPayingJobId] = useState<number | null>(null);
  const [paymentNotice, setPaymentNotice] = useState<string | null>(null);
  const [companyUpdateMessage, setCompanyUpdateMessage] = useState<string | null>(null);

  // Interview Schedule Modal State
  const [interviewModalOpen, setInterviewModalOpen] = useState(false);
  const [targetAppId, setTargetAppId] = useState<number | null>(null);
  const [interviewType, setInterviewType] = useState("Technical");
  const [scheduledTime, setScheduledTime] = useState("");
  const [meetingLink, setMeetingLink] = useState("");
  const [scheduling, setScheduling] = useState(false);

  useEffect(() => {
    const token = getAuthToken();
    const authUser = getAuthUser();

    if (!token || !authUser) {
      router.push("/login?redirect=/recruiter/dashboard");
      return;
    }

    if (authUser.role !== "RECRUITER" && authUser.role !== "ADMIN" && authUser.role !== "SUPER_ADMIN") {
      router.push("/candidate/dashboard");
      return;
    }

    setUser(authUser);
    loadRecruiterData(token);
  }, []);

  const loadRecruiterData = async (token: string) => {
    setLoading(true);
    try {
      const [statsRes, profileRes, compRes, jobsRes, catsRes] = await Promise.all([
        fetch(`${API_BASE_URL}/recruiters/dashboard`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_BASE_URL}/recruiters/profile`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_BASE_URL}/recruiters/company`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_BASE_URL}/recruiters/jobs`, { headers: { Authorization: `Bearer ${token}` } }),
        fetch(`${API_BASE_URL}/categories`),
      ]);

      let statsData: any = null;
      if (statsRes.ok) {
        statsData = await statsRes.json();
        setStats(statsData);
      }
      if (profileRes.ok) setRecruiterProfile(await profileRes.json());
      if (compRes.ok) setCompany(await compRes.json());
      if (jobsRes.ok) setJobs(await jobsRes.json());
      if (catsRes.ok) {
        const c = await catsRes.json();
        setCategories(c);
        if (c.length > 0) setCategoryId(c[0].id.toString());
      }

      if (statsData?.job_posting_eligible) {
        const [appsRes, paymentsRes] = await Promise.all([
          fetch(`${API_BASE_URL}/recruiter/applications`, { headers: { Authorization: `Bearer ${token}` } }),
          fetch(`${API_BASE_URL}/payments/recruiter/history`, { headers: { Authorization: `Bearer ${token}` } }),
        ]);
        if (appsRes.ok) setApplications(await appsRes.json());
        if (paymentsRes.ok) setJobPaymentHistory(await paymentsRes.json());
      } else {
        setApplications([]);
        setJobPaymentHistory([]);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };


const handlePayForJob = async (jobId: number) => {
  const token = getAuthToken();
  if (!token) {
    router.push("/login?redirect=/recruiter/dashboard");
    return;
  }

  setPayingJobId(jobId);
  setPaymentNotice(null);
  try {
    if (!(await loadRazorpayCheckout())) {
      throw new Error("Payment checkout could not be loaded. Please try again.");
    }
    const orderResponse = await fetch(`${API_BASE_URL}/payments/recruiter/jobs/${jobId}/orders`, {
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
      description: "Individual job posting fee",
      order_id: order.order_id,
      prefill: { name: user?.full_name, email: user?.email },
      theme: { color: "#FACC15" },
      handler: async (payment) => {
        try {
          const verifyResponse = await fetch(`${API_BASE_URL}/payments/recruiter/verify`, {
            method: "POST",
            headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
            body: JSON.stringify(payment),
          });
          const verifyData = await verifyResponse.json();
          if (!verifyResponse.ok) throw new Error(verifyData.detail || "Payment verification failed.");
          setPaymentNotice("Payment confirmed. Your job is now in the Admin approval queue; it is not published yet.");
          const [jobsResponse, statsResponse] = await Promise.all([
            fetch(`${API_BASE_URL}/recruiters/jobs`, { headers: { Authorization: `Bearer ${token}` } }),
            fetch(`${API_BASE_URL}/recruiters/dashboard`, { headers: { Authorization: `Bearer ${token}` } }),
          ]);
          if (jobsResponse.ok) setJobs(await jobsResponse.json());
          if (statsResponse.ok) setStats(await statsResponse.json());
          const paymentsResponse = await fetch(`${API_BASE_URL}/payments/recruiter/history`, {
            headers: { Authorization: `Bearer ${token}` },
          });
          if (paymentsResponse.ok) setJobPaymentHistory(await paymentsResponse.json());
        } catch (error) {
          setPaymentNotice(error instanceof Error ? error.message : "Payment status is being confirmed. You can retry from this draft.");
        } finally {
          setPayingJobId(null);
        }
      },
      onPaymentFailed: () => {
        setPayingJobId(null);
        setPaymentNotice("Payment failed. The draft is saved and can be paid for again.");
      },
      modal: {
        ondismiss: () => {
          setPayingJobId(null);
          setPaymentNotice("Checkout closed. The job remains an unpaid draft and can be retried from the Vacancies tab.");
        },
      },
    });
  } catch (error) {
    setPaymentNotice(error instanceof Error ? error.message : "Could not start payment.");
    setPayingJobId(null);
  }
};

const handleCreateJob = async (e: React.FormEvent<HTMLFormElement>) => {
  e.preventDefault();

  setJobCreatedMsg(false);

  const token = getAuthToken();

  if (!token) {
    alert("Your session has expired. Please log in again.");
    router.push("/login?redirect=/recruiter/dashboard");
    return;
  }

  if (!jobTitle.trim() || !jobDesc.trim()) {
    alert("Please enter the job title and job description.");
    return;
  }

  if (!categoryId || Number.isNaN(Number(categoryId))) {
    alert("Please select a valid job category.");
    return;
  }

  if (salaryMin < 0 || salaryMax < 0 || salaryMax < salaryMin) {
    alert("Please enter valid salary values. Maximum salary must be greater than or equal to minimum salary.");
    return;
  }

  setCreatingJob(true);

  try {
    const skillsArr = skillsStr
      .split(",")
      .map((skill) => skill.trim())
      .filter(Boolean);

    // Payload matches the backend JobCreate schema.
    const jobPayload = {
      title: jobTitle.trim(),
      category_id: Number(categoryId),
      job_type: jobType,
      employment_type: employmentType,
      work_arrangement: workArrangement,
      experience_level: experienceLevel,
      experience_min_years: experienceMinYears,
      salary_min: salaryMin,
      salary_max: salaryMax,
      salary_currency: salaryCurrency,
      country: country.trim(),
      state: state.trim() || null,
      city: city.trim() || null,
      description: jobDesc.trim(),
      application_deadline: applicationDeadline
        ? new Date(applicationDeadline).toISOString()
        : undefined,
      skills: skillsArr,
    };

    const response = await fetch(`${API_BASE_URL}/jobs`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify(jobPayload),
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {
      const detail = data?.detail;

      const errorMessage = Array.isArray(detail)
        ? detail.map((item: any) => item.msg || JSON.stringify(item)).join("\n")
        : typeof detail === "string"
          ? detail
          : data?.message || `Job submission failed (${response.status}).`;

      throw new Error(errorMessage);
    }

    // New recruiter vacancies are saved as unpaid drafts first.
    setJobCreatedMsg(data?.status === "DRAFT");
    if (data?.status !== "DRAFT") {
      throw new Error(
        data?.status
          ? `Vacancy was saved with unexpected status ${data.status}.`
          : "Vacancy submission response did not confirm draft status."
      );
    }

    // Reset the main form fields.
    setJobTitle("");
    setJobDesc("");
    setSkillsStr("");

    // Refresh the recruiter's jobs and dashboard statistics.
    const [jobsResponse, statsResponse] = await Promise.all([
      fetch(`${API_BASE_URL}/recruiters/jobs`, {
        headers: { Authorization: `Bearer ${token}` },
      }),
      fetch(`${API_BASE_URL}/recruiters/dashboard`, {
        headers: { Authorization: `Bearer ${token}` },
      }),
    ]);

    if (jobsResponse.ok) {
      setJobs(await jobsResponse.json());
    }

    if (statsResponse.ok) {
      setStats(await statsResponse.json());
    }

    // Show the updated job list.
    setActiveTab("jobs");
    setPaymentNotice("Draft saved. Complete the ₹10 posting payment to send it for Admin approval.");
    await handlePayForJob(data.id);

  } catch (error) {
    console.error("Create job error:", error);

    alert(
      error instanceof Error
        ? error.message
        : "Something went wrong while submitting the job."
    );
  } finally {
    setCreatingJob(false);
  }
};


  // const handleCreateJob = async (e: React.FormEvent) => {
  //   e.preventDefault();
  //   setCreatingJob(true);
  //   setJobCreatedMsg(false);
  //   const token = getAuthToken();

  //   try {
  //     const skillsArr = skillsStr.split(",").map((s) => s.trim()).filter(Boolean);
  //     const res = await fetch(`${API_BASE_URL}/jobs`, {
  //       method: "POST",
  //       headers: {
  //         "Content-Type": "application/json",
  //         Authorization: `Bearer ${token}`,
  //       },
  //       body: JSON.stringify({
  //         title: jobTitle,
  //         category_id: parseInt(categoryId),
  //         job_type: jobType,
  //         employment_type: employmentType,
  //         work_arrangement: workArrangement,
  //         experience_level: experienceLevel,
  //         experience_min_years: experienceMinYears,
  //         salary_min: salaryMin,
  //         salary_max: salaryMax,
  //         salary_currency: salaryCurrency,
  //         country,
  //         state,
  //         city,
  //         description: jobDesc,
  //         skills: skillsArr,
  //       }),
  //     });

  //     if (res.ok) {
  //       setJobCreatedMsg(true);
  //       // Reset form
  //       setJobTitle("");
  //       setJobDesc("");
  //       // Reload jobs
  //       const jRes = await fetch(`${API_BASE_URL}/recruiters/jobs`, {
  //         headers: { Authorization: `Bearer ${token}` },
  //       });
  //       if (jRes.ok) setJobs(await jRes.json());
  //     }
  //   } catch (err) {
  //     console.error(err);
  //   } finally {
  //     setCreatingJob(false);
  //   }
  // };

  const handleUpdateRecruiterProfile = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const token = getAuthToken();
    setProfileUpdateMessage(null);
    try {
      const res = await fetch(`${API_BASE_URL}/recruiters/profile`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          full_name: String(formData.get("full_name") || "").trim() || undefined,
          designation: String(formData.get("designation") || "").trim() || null,
          work_email: String(formData.get("work_email") || "").trim() || null,
          phone: String(formData.get("phone") || "").trim() || null,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Unable to update recruiter profile.");
      setRecruiterProfile(data);
      setProfileUpdateMessage("Recruiter profile updated successfully.");
    } catch (error) {
      setProfileUpdateMessage(error instanceof Error ? error.message : "Unable to update recruiter profile.");
    }
  };

  const handleUpdateCompany = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const formData = new FormData(event.currentTarget);
    const token = getAuthToken();
    setCompanyUpdateMessage(null);

    try {
      const res = await fetch(`${API_BASE_URL}/recruiters/company`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          name: String(formData.get("name") || "").trim() || undefined,
          website: String(formData.get("website") || "").trim() || null,
          industry: String(formData.get("industry") || "").trim() || null,
          company_size: String(formData.get("company_size") || "").trim() || null,
          headquarters: String(formData.get("headquarters") || "").trim() || null,
          country: String(formData.get("country") || "").trim() || null,
          state: String(formData.get("state") || "").trim() || null,
          city: String(formData.get("city") || "").trim() || null,
          address: String(formData.get("address") || "").trim() || null,
          description: String(formData.get("description") || "").trim() || null,
          verification_evidence_url: String(formData.get("verification_evidence_url") || "").trim() || null,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Unable to update company details.");
      setCompany(data);
      setCompanyUpdateMessage("Company profile saved successfully.");
      if (token) {
        const sRes = await fetch(`${API_BASE_URL}/recruiters/dashboard`, { headers: { Authorization: `Bearer ${token}` } });
        if (sRes.ok) setStats(await sRes.json());
      }
    } catch (error) {
      setCompanyUpdateMessage(error instanceof Error ? error.message : "Unable to update company details.");
    }
  };

  const handleSubmitVerification = async () => {
    const token = getAuthToken();
    if (!token) return;
    setSubmittingVerification(true);
    setVerificationFeedback(null);
    try {
      const res = await fetch(`${API_BASE_URL}/recruiters/verification/submit`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({}),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "Unable to submit verification request.");
      }
      setVerificationFeedback({
        type: "success",
        text: data.message || "Verification request submitted for Admin review.",
      });
      await loadRecruiterData(token);
    } catch (error) {
      setVerificationFeedback({
        type: "error",
        text: error instanceof Error ? error.message : "Unable to submit verification request.",
      });
    } finally {
      setSubmittingVerification(false);
    }
  };

  const handleUpdateStatus = async (appId: number, newStatus: string) => {
    const token = getAuthToken();
    try {
      const res = await fetch(`${API_BASE_URL}/applications/${appId}/status`, {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ status: newStatus }),
      });
      if (res.ok) {
        // Update local state
        setApplications(
          applications.map((a) => (a.id === appId ? { ...a, status: newStatus } : a))
        );
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleOpenResume = async (applicationId: number) => {
    const token = getAuthToken();
    if (!token) {
      alert("Your session has expired. Please log in again.");
      router.push("/login?redirect=/recruiter/dashboard");
      return;
    }

    const resumeWindow = window.open("", "_blank");
    try {
      const response = await fetch(
        `${API_BASE_URL}/recruiter/applications/${applicationId}/resume`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (!response.ok) {
        const error = await response.json().catch(() => null);
        throw new Error(error?.detail || "Could not open this resume.");
      }

      if (response.headers.get("content-type")?.includes("application/json")) {
        const { url } = await response.json();
        if (!url) throw new Error("Resume link was not returned.");
        if (resumeWindow) resumeWindow.location.href = url;
      } else {
        const fileUrl = URL.createObjectURL(await response.blob());
        if (resumeWindow) resumeWindow.location.href = fileUrl;
      }
    } catch (error) {
      resumeWindow?.close();
      alert(error instanceof Error ? error.message : "Could not open this resume.");
    }
  };

  const handleScheduleInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetAppId) return;
    setScheduling(true);
    const token = getAuthToken();

    try {
      const res = await fetch(`${API_BASE_URL}/interviews`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          application_id: targetAppId,
          interview_type: interviewType,
          scheduled_time: new Date(`${scheduledTime}:00+05:30`).toISOString(),
          timezone_str: "Asia/Kolkata",
          meeting_link: meetingLink,
        }),
      });

      if (res.ok) {
        setInterviewModalOpen(false);
        // Refresh apps
        const aRes = await fetch(`${API_BASE_URL}/recruiter/applications`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (aRes.ok) setApplications(await aRes.json());
      }
    } catch (err) {
      console.error(err);
    } finally {
      setScheduling(false);
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-20 text-center">
        <p className="text-sm font-semibold text-brand-textSecondary">
          Loading Recruiter ATS Workspace...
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
            <Building2 className="w-8 h-8 text-brand-yellow" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-black text-brand-deepNavy">
                {company?.name || "Corporate Recruiter Portal"}
              </h1>
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-brand-yellow text-brand-deepNavy">
                Recruiter ATS
              </span>
            </div>
            <p className="text-xs text-brand-textSecondary mt-1">
              Logged in as <strong>{user?.full_name}</strong> • Authorized Hiring Partner
            </p>
          </div>
        </div>

        <button
          onClick={() => setActiveTab("post-job")}
          className="px-6 py-3 bg-brand-yellow hover:bg-brand-yellowHover text-brand-deepNavy font-extrabold text-xs rounded-xl shadow-xs transition-all flex items-center justify-center gap-2"
        >
          <PlusCircle className="w-4 h-4" />
          <span>Post New Vacancy</span>
        </button>
      </div>

      {/* Verification & Eligibility Status Panel */}
      <div className="mb-6 p-5 rounded-3xl border border-brand-border bg-white shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="text-sm font-extrabold text-brand-deepNavy">Account &amp; Company Verification</p>
            <p className="text-xs text-brand-textSecondary mt-0.5">
              Email verification, recruiter profile approval, and company verification are tracked independently.
            </p>
          </div>
          <span className={`px-3.5 py-1.5 rounded-full text-xs font-bold self-start sm:self-auto ${
            stats?.job_posting_eligible
              ? "bg-emerald-100 text-emerald-800 border border-emerald-200"
              : stats?.verification_status === "Rejected"
              ? "bg-rose-100 text-rose-800 border border-rose-200"
              : stats?.verification_status === "Information Required"
              ? "bg-orange-100 text-orange-800 border border-orange-200"
              : "bg-amber-50 text-amber-800 border border-amber-200"
          }`}>
            {stats?.verification_status || "Not Submitted"}
          </span>
        </div>

        {/* 4 Status Pills */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-2xl bg-brand-softBg border border-brand-border">
            <span className="text-[11px] text-brand-textSecondary block">1. Email Verification</span>
            <strong className={stats?.email_verified ? "text-emerald-700" : "text-amber-700"}>
              {stats?.email_verified ? "Verified ✓" : "Pending"}
            </strong>
          </div>
          <div className="p-3 rounded-2xl bg-brand-softBg border border-brand-border">
            <span className="text-[11px] text-brand-textSecondary block">2. Recruiter Approval</span>
            <strong className={stats?.recruiter_approved ? "text-emerald-700" : "text-amber-700"}>
              {stats?.recruiter_verification_status === "APPROVED"
                ? "Approved ✓"
                : stats?.recruiter_verification_status === "PENDING"
                ? "Pending Review"
                : stats?.recruiter_verification_status === "REJECTED"
                ? "Rejected"
                : stats?.recruiter_verification_status === "INFO_REQUIRED"
                ? "Info Required"
                : "Not Submitted"}
            </strong>
          </div>
          <div className="p-3 rounded-2xl bg-brand-softBg border border-brand-border">
            <span className="text-[11px] text-brand-textSecondary block">3. Company Verification</span>
            <strong className={stats?.company_verified ? "text-emerald-700" : "text-amber-700"}>
              {stats?.company_verification_status === "APPROVED"
                ? "Verified ✓"
                : stats?.company_verification_status === "PENDING"
                ? "Pending Review"
                : stats?.company_verification_status === "REJECTED"
                ? "Rejected"
                : stats?.company_verification_status === "INFO_REQUIRED"
                ? "Info Required"
                : "Not Submitted"}
            </strong>
          </div>
          <div className="p-3 rounded-2xl bg-brand-softBg border border-brand-border">
            <span className="text-[11px] text-brand-textSecondary block">4. Job Posting Eligibility</span>
            <strong className={stats?.job_posting_eligible ? "text-emerald-700" : "text-rose-700"}>
              {stats?.job_posting_eligible ? "Active ✓" : "Locked"}
            </strong>
          </div>
        </div>

        {/* 5-State Action Banner */}
        {!stats?.job_posting_eligible && (
          <div className="p-4 rounded-2xl bg-brand-softBg border border-brand-border space-y-2.5 text-xs">
            {(stats?.recruiter_rejection_reason || stats?.company_rejection_reason) && (
              <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 space-y-1">
                {stats?.recruiter_rejection_reason && (
                  <p><strong>Recruiter Rejection Reason:</strong> {stats.recruiter_rejection_reason}</p>
                )}
                {stats?.company_rejection_reason && (
                  <p><strong>Company Rejection Reason:</strong> {stats.company_rejection_reason}</p>
                )}
              </div>
            )}
            {(stats?.recruiter_info_request_message || stats?.company_info_request_message) && (
              <div className="p-3 rounded-xl bg-orange-50 border border-orange-200 text-orange-900 space-y-1">
                {stats?.recruiter_info_request_message && (
                  <p><strong>Admin Information Request (Recruiter):</strong> {stats.recruiter_info_request_message}</p>
                )}
                {stats?.company_info_request_message && (
                  <p><strong>Admin Information Request (Company):</strong> {stats.company_info_request_message}</p>
                )}
              </div>
            )}

            {stats?.verification_status === "Pending Admin Review" ? (
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-brand-deepNavy">⏳ Pending Admin Review</p>
                  <p className="text-brand-textSecondary">
                    Submitted on{" "}
                    {stats?.recruiter_submitted_at || stats?.company_submitted_at
                      ? formatISTDate(stats?.recruiter_submitted_at || stats?.company_submitted_at, true)
                      : "Recently"}
                    . Our Admin team is reviewing your recruiter and company details.
                  </p>
                </div>
                <button
                  type="button"
                  disabled
                  className="px-4 py-2 rounded-xl bg-slate-200 text-slate-500 font-bold cursor-not-allowed shrink-0"
                >
                  Verification Pending
                </button>
              </div>
            ) : (
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <p className="font-bold text-brand-deepNavy">
                    {stats?.verification_status === "Rejected"
                      ? "Update details and resubmit for Admin verification"
                      : stats?.verification_status === "Information Required"
                      ? "Additional information requested — update profile and resubmit"
                      : "Complete your recruiter & company profile to request verification"}
                  </p>
                  <p className="text-brand-textSecondary mt-0.5">
                    Ensure your full name, designation, company name, industry/website, and headquarters are complete (no GSTIN/CIN required).
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => setActiveTab("company")}
                    className="px-3.5 py-2 rounded-xl border border-brand-border bg-white text-brand-deepNavy font-bold hover:bg-brand-softBg"
                  >
                    Review Profile
                  </button>
                  <button
                    type="button"
                    onClick={handleSubmitVerification}
                    disabled={submittingVerification}
                    className="px-4 py-2 rounded-xl bg-brand-yellow hover:bg-brand-yellowHover text-brand-deepNavy font-extrabold shadow-xs disabled:opacity-60"
                  >
                    {submittingVerification ? "Submitting..." : "Submit for Admin Verification"}
                  </button>
                </div>
              </div>
            )}

            {verificationFeedback && (
              <p className={`font-semibold ${verificationFeedback.type === "success" ? "text-emerald-700" : "text-rose-700"}`}>
                {verificationFeedback.text}
              </p>
            )}
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 pb-4 mb-6 border-b border-brand-border overflow-x-auto text-xs font-bold">
        {[
          { key: "overview", label: "Dashboard Metrics" },
          { key: "applicants", label: `Applicants (${stats?.total_applicants ?? applications.length})` },
          { key: "jobs", label: `Vacancies (${stats?.total_jobs ?? jobs.length})` },
          { key: "payments", label: "Payment History" },
          { key: "post-job", label: "Post a Job" },
          { key: "company", label: "Profile & Verification" },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key as any)}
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

      {/* OVERVIEW TAB */}
      {activeTab === "overview" && (
        <div className="space-y-8">
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Total Jobs</span>
              <span className="text-3xl font-black text-brand-deepNavy block mt-1">{stats?.total_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Published Jobs</span>
              <span className="text-3xl font-black text-emerald-600 block mt-1">{stats?.published_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Pending Approval</span>
              <span className="text-3xl font-black text-amber-600 block mt-1">{stats?.pending_approval_jobs ?? 0}</span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Draft / Closed</span>
              <span className="text-3xl font-black text-brand-deepNavy block mt-1">
                {(stats?.draft_jobs ?? 0)} / {(stats?.closed_positions ?? 0)}
              </span>
            </div>
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Rejected / Expired</span>
              <span className="text-3xl font-black text-rose-600 block mt-1">
                {(stats?.rejected_jobs ?? 0)} / {(stats?.expired_jobs ?? 0)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Total Applicants</span>
              <span className="text-3xl font-black text-brand-corpBlue block mt-1">
                {stats?.total_applicants ?? 0}
              </span>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Shortlisted Candidates</span>
              <span className="text-3xl font-black text-brand-warning block mt-1">
                {stats?.shortlisted_candidates ?? 0}
              </span>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-brand-border shadow-xs">
              <span className="text-xs text-brand-textSecondary font-semibold">Interviews Scheduled</span>
              <span className="text-3xl font-black text-brand-success block mt-1">
                {stats?.interviews_scheduled ?? 0}
              </span>
            </div>
          </div>

          {/* Quick Applicant Review Feed */}
          <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
            <h3 className="font-bold text-sm text-brand-deepNavy mb-4 pb-3 border-b border-brand-border">
              Candidate Applications Pipeline
            </h3>
            {applications.length > 0 ? (
              <div className="divide-y divide-brand-border">
                {applications.slice(0, 5).map((app) => (
                  <div key={app.id} className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="min-w-0">
                      <h4 className="font-bold text-xs text-brand-deepNavy">
                        {app.candidate_summary?.full_name || "Applicant"}
                      </h4>
                      <span className="text-[11px] text-brand-textSecondary break-words">
                        Applied for <strong>{app.job?.title}</strong> •{" "}
                        {formatISTDate(app.applied_at)}
                      </span>
                    </div>
                    <span className="px-3 py-1 rounded-full text-[10px] font-bold uppercase bg-brand-softBg text-brand-deepNavy">
                      {app.status}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-brand-textSecondary py-4">No candidates applied yet.</p>
            )}
          </div>
        </div>
      )}

      {/* APPLICANTS TAB */}
      {activeTab === "applicants" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">
            Candidate Pipeline & Evaluation ATS
          </h3>

          {applications.length > 0 ? (
            <div className="space-y-4">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="p-5 rounded-2xl border border-brand-border bg-brand-softBg flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <h4 className="font-bold text-sm text-brand-deepNavy">
                        {app.candidate_summary?.full_name || "Candidate"}
                      </h4>
                      <span className="text-xs text-slate-500">
                        ({app.candidate_summary?.email})
                      </span>
                    </div>
                    <p className="text-xs text-brand-textSecondary">
                      Applied for: <strong className="text-brand-deepNavy">{app.job?.title}</strong>
                    </p>
                    {app.resume && (
                      <button
                        type="button"
                        onClick={() => handleOpenResume(app.id)}
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-brand-corpBlue hover:underline"
                      >
                        <FileText className="w-3.5 h-3.5" />
                        View / Download Resume: {app.resume.original_filename} ({(app.resume.file_size_bytes / 1024).toFixed(1)} KB)
                      </button>
                    )}
                  </div>

                  {/* Recruiter Action Controls */}
                  <div className="flex items-center gap-2 flex-wrap">
                    <select
                      value={app.status}
                      onChange={(e) => handleUpdateStatus(app.id, e.target.value)}
                      className="px-3 py-1.5 text-xs font-bold rounded-xl border border-brand-border bg-white text-brand-deepNavy"
                    >
                      <option value="APPLIED">APPLIED</option>
                      <option value="UNDER_REVIEW">UNDER_REVIEW</option>
                      <option value="SHORTLISTED">SHORTLISTED</option>
                      <option value="INTERVIEW_SCHEDULED">INTERVIEW_SCHEDULED</option>
                      <option value="SELECTED">SELECTED</option>
                      <option value="REJECTED">REJECTED</option>
                    </select>

                    <button
                      onClick={() => {
                        setTargetAppId(app.id);
                        setInterviewModalOpen(true);
                      }}
                      className="px-3.5 py-1.5 text-xs font-bold bg-brand-deepNavy text-brand-yellow rounded-xl shadow-xs flex items-center gap-1.5"
                    >
                      <Video className="w-3.5 h-3.5" />
                      <span>Schedule</span>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-brand-textSecondary py-8 text-center">
              No applications received for your company vacancies yet.
            </p>
          )}
        </div>
      )}

      {/* PAYMENT HISTORY TAB */}
      {activeTab === "payments" && (
        <div className="bg-white rounded-3xl border border-brand-border p-5 sm:p-6 shadow-xs">
          <h3 className="font-bold text-base text-brand-deepNavy mb-4">Job Posting Payment History</h3>
          {jobPaymentHistory.length ? (
            <div className="space-y-3">
              {jobPaymentHistory.map((payment) => (
                <article key={payment.id} className="rounded-2xl border border-brand-border bg-brand-softBg p-4">
                  <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-xs font-bold text-brand-deepNavy">Individual job posting · Job #{payment.job_id ?? "unavailable"}</p>
                      <p className="mt-1 break-all text-[11px] text-brand-textSecondary">Order {payment.razorpay_order_id}</p>
                      {payment.razorpay_payment_id && <p className="break-all text-[11px] text-brand-textSecondary">Payment {payment.razorpay_payment_id}</p>}
                      <p className="mt-1 text-[11px] text-brand-textSecondary">{formatISTDate(payment.created_at, true)} · fulfillment {payment.fulfillment_status.toLowerCase()}</p>
                    </div>
                    <div className="flex items-center justify-between sm:justify-end gap-3">
                      <strong className="text-sm text-brand-deepNavy">₹{(payment.amount_paise / 100).toLocaleString("en-IN")}</strong>
                      <span className={`rounded-full px-2.5 py-1 text-[10px] font-bold ${payment.status === "CAPTURED" ? "bg-emerald-100 text-emerald-800" : payment.status === "FAILED" ? "bg-rose-100 text-rose-700" : "bg-amber-100 text-amber-800"}`}>{payment.status}</span>
                    </div>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-xs text-brand-textSecondary">No job posting payments yet.</p>
          )}
        </div>
      )}

      {/* JOBS TAB */}
      {activeTab === "jobs" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-base text-brand-deepNavy">
              Company Job Listings
            </h3>
            <button
              onClick={() => setActiveTab("post-job")}
              className="text-xs font-bold text-brand-corpBlue hover:underline"
            >
              + Create New
            </button>
          </div>

          {paymentNotice && (
            <p className="mb-4 rounded-xl border border-brand-border bg-brand-softBg p-3 text-xs text-brand-deepNavy" role="status">
              {paymentNotice}
            </p>
          )}

          {jobs.length > 0 ? (
            <div className="divide-y divide-brand-border">
              {jobs.map((job) => (
                <div key={job.id} className="py-4">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="min-w-0">
                      <h4 className="font-bold text-sm text-brand-deepNavy">{job.title}</h4>
                      <span className="text-xs text-brand-textSecondary break-words">
                        {job.experience_level} • {job.employment_type} • {job.work_arrangement} •{" "}
                        {job.views_count} views • {job.applications_count} applicants
                      </span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span
                        className={`px-3 py-1 rounded-full text-[11px] font-bold ${
                          job.is_expired
                            ? "bg-slate-100 text-slate-700 border border-slate-200"
                            : job.status === "PUBLISHED"
                            ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                            : job.status === "PENDING_APPROVAL"
                            ? "bg-amber-50 text-amber-800 border border-amber-200"
                            : job.status === "REJECTED"
                            ? "bg-rose-50 text-rose-700 border border-rose-200"
                            : "bg-brand-softBg text-brand-deepNavy"
                        }`}
                      >
                        {job.is_expired
                          ? "Expired"
                          : job.status === "PENDING_APPROVAL"
                          ? "⏳ Pending Admin Approval"
                          : job.status === "PUBLISHED"
                          ? "✓ Published / Live"
                          : job.status === "REJECTED"
                          ? "✕ Rejected by Admin"
                          : job.status}
                      </span>
                      {job.status === "PUBLISHED" && !job.is_expired && (
                        <Link
                          href={`/jobs/${job.slug}`}
                          className="text-xs font-bold text-brand-corpBlue hover:underline"
                        >
                          View Live →
                        </Link>
                      )}
                    </div>
                  </div>
                  {job.status === "DRAFT" && job.created_by_recruiter_id === recruiterProfile?.id && (
                    <div className="mt-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3">
                      <span className="text-xs text-amber-900">Unpaid draft · ₹10 to submit for Admin approval</span>
                      <button
                        type="button"
                        onClick={() => handlePayForJob(job.id)}
                        disabled={payingJobId !== null}
                        className="w-full sm:w-auto rounded-lg bg-brand-deepNavy px-4 py-2 text-xs font-extrabold text-brand-yellow disabled:opacity-60"
                      >
                        {payingJobId === job.id ? "Opening checkout…" : "Pay ₹10 and Submit"}
                      </button>
                    </div>
                  )}
                  {job.status === "REJECTED" && job.rejection_reason && (
                    <div className="mt-2.5 p-3 rounded-xl bg-rose-50/70 border border-rose-100 text-xs text-rose-800 flex items-start gap-2">
                      <AlertCircle className="w-4 h-4 text-rose-600 mt-0.5 shrink-0" />
                      <div>
                        <strong>Admin Rejection Feedback:</strong> {job.rejection_reason}
                        <div className="text-[11px] text-rose-600 mt-0.5">
                          Edit this vacancy to revise requirements and resubmit for Admin approval.
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-brand-textSecondary py-8 text-center">
              No jobs posted yet. Click &apos;Post a Job&apos; to create one.
            </p>
          )}
        </div>
      )}

      {/* POST A JOB TAB */}
      {activeTab === "post-job" && (
        <div className="bg-white rounded-3xl border border-brand-border p-6 sm:p-8 shadow-xs max-w-3xl">
          <h3 className="font-bold text-base text-brand-deepNavy mb-2">
            Create a Job Draft
          </h3>
          <p className="text-xs text-brand-textSecondary mb-6">
            Save the vacancy as a draft, complete the ₹10 individual posting payment, then it will enter the{" "}
            <strong>Pending Approval</strong> queue. Admin approval is still required before it can go live.
          </p>

          {!stats?.job_posting_eligible ? (
            <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200 text-xs space-y-3">
              <p className="font-bold text-amber-900">
                Job posting is currently locked until all verification requirements are fulfilled:
              </p>
              <ul className="list-disc pl-5 text-amber-800 space-y-1">
                {(stats?.eligibility_missing_reasons || ["Complete recruiter and company verification."]).map((r: string, i: number) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>
              <div className="flex items-center gap-2 pt-1">
                <button
                  type="button"
                  onClick={() => setActiveTab("company")}
                  className="px-4 py-2 rounded-xl bg-brand-yellow text-brand-deepNavy font-extrabold"
                >
                  Complete Profile &amp; Request Verification
                </button>
              </div>
            </div>
          ) : (
            <>
              {jobCreatedMsg && (
            <div className="mb-6 p-4 bg-amber-50 text-amber-900 border border-amber-200 rounded-2xl text-xs font-bold flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-amber-600 shrink-0" />
              <span>Draft saved. Pay the ₹10 posting fee to submit it for Admin approval. Payment does not publish the job.</span>
            </div>
          )}

          <form onSubmit={handleCreateJob} className="space-y-4 text-xs">
            <div>
              <label className="block font-bold text-brand-deepNavy mb-1">Job Title</label>
              <input
                type="text"
                required
                value={jobTitle}
                onChange={(e) => setJobTitle(e.target.value)}
                placeholder="e.g. Senior Frontend Engineer (React/Next.js)"
                className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border focus:outline-brand-yellow font-medium"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Category</label>
                <select
                  value={categoryId}
                  onChange={(e) => setCategoryId(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                >
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.category_type})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Classification</label>
                <select
                  value={jobType}
                  onChange={(e) => setJobType(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                >
                  <option value="IT">IT</option>
                  <option value="NON_IT">Non-IT</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Employment Type</label>
                <select
                  value={employmentType}
                  onChange={(e) => setEmploymentType(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                >
                  <option value="Full-time">Full-time</option>
                  <option value="Part-time">Part-time</option>
                  <option value="Contract">Contract</option>
                  <option value="Internship">Internship</option>
                </select>
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Work Arrangement</label>
                <select
                  value={workArrangement}
                  onChange={(e) => setWorkArrangement(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                >
                  <option value="Remote">Remote</option>
                  <option value="Hybrid">Hybrid</option>
                  <option value="On-site">On-site</option>
                </select>
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Experience Level</label>
                <select
                  value={experienceLevel}
                  onChange={(e) => setExperienceLevel(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                >
                  <option value="Fresher">Fresher</option>
                  <option value="Junior">Junior</option>
                  <option value="Mid-level">Mid-level</option>
                  <option value="Senior">Senior</option>
                  <option value="Lead">Lead</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Salary Min (INR)</label>
                <input
                  type="number"
                  value={salaryMin}
                  onChange={(e) => setSalaryMin(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                />
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Salary Max (INR)</label>
                <input
                  type="number"
                  value={salaryMax}
                  onChange={(e) => setSalaryMax(Number(e.target.value))}
                  className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
                />
              </div>
            </div>

            <div>
              <label className="block font-bold text-brand-deepNavy mb-1">Required Skills (Comma separated)</label>
              <input
                type="text"
                value={skillsStr}
                onChange={(e) => setSkillsStr(e.target.value)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
              />
            </div>

            <div>
              <label className="block font-bold text-brand-deepNavy mb-1">Application Deadline (Optional)</label>
              <input
                type="datetime-local"
                value={applicationDeadline}
                onChange={(e) => setApplicationDeadline(e.target.value)}
                min={new Date(Date.now() + 60 * 1000).toISOString().slice(0, 16)}
                className="w-full px-3.5 py-2.5 rounded-xl border border-brand-border"
              />
              <p className="mt-1 text-[11px] text-brand-textSecondary">
                Expired vacancies remain in history but are removed from public listings.
              </p>
            </div>

            <div>
              <label className="block font-bold text-brand-deepNavy mb-1">Job Description & Responsibilities</label>
              <textarea
                rows={5}
                required
                value={jobDesc}
                onChange={(e) => setJobDesc(e.target.value)}
                placeholder="Detail role objectives, expectations, and day-to-day responsibilities..."
                className="w-full p-3 rounded-xl border border-brand-border"
              />
            </div>

            <button
              type="submit"
              disabled={creatingJob || !categoryId}
              className="px-8 py-3 bg-brand-yellow hover:bg-brand-yellowHover text-brand-deepNavy font-extrabold text-xs rounded-xl shadow-xs"
            >
              {creatingJob ? "Submitting Job..." : "Submit Job for Approval"}
            </button>
          </form>
            </>
          )}
        </div>
      )}

      {/* COMPANY & PROFILE TAB */}
      {activeTab === "company" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Recruiter Personal Profile */}
          <div className="bg-white rounded-3xl border border-brand-border p-6 sm:p-8 shadow-xs space-y-4">
            <h3 className="font-bold text-base text-brand-deepNavy">
              Recruiter Profile
            </h3>
            <form onSubmit={handleUpdateRecruiterProfile} className="space-y-3 text-xs">
              <label className="block font-bold text-brand-deepNavy">
                Full Name
                <input
                  name="full_name"
                  required
                  defaultValue={recruiterProfile?.full_name || user?.full_name || ""}
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              <label className="block font-bold text-brand-deepNavy">
                Designation / Title
                <input
                  name="designation"
                  required
                  defaultValue={recruiterProfile?.designation || ""}
                  placeholder="e.g. Talent Acquisition Lead"
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              <label className="block font-bold text-brand-deepNavy">
                Work Email
                <input
                  name="work_email"
                  type="email"
                  defaultValue={recruiterProfile?.work_email || user?.email || ""}
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              <label className="block font-bold text-brand-deepNavy">
                Phone Number
                <input
                  name="phone"
                  defaultValue={recruiterProfile?.phone || ""}
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              {profileUpdateMessage && (
                <p className="text-xs text-brand-corpBlue font-semibold" role="status">{profileUpdateMessage}</p>
              )}
              <button className="rounded-xl bg-brand-deepNavy text-brand-yellow px-4 py-2.5 text-xs font-extrabold">
                Save Recruiter Profile
              </button>
            </form>
          </div>

          {/* Company Record & Verification */}
          <div className="bg-white rounded-3xl border border-brand-border p-6 sm:p-8 shadow-xs space-y-4">
            <h3 className="font-bold text-base text-brand-deepNavy">
              Company Profile &amp; Verification
            </h3>
            <form onSubmit={handleUpdateCompany} className="space-y-3 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="block font-bold text-brand-deepNavy">
                  Company Name
                  <input
                    name="name"
                    required
                    defaultValue={company?.name || ""}
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
                <label className="block font-bold text-brand-deepNavy">
                  Website
                  <input
                    name="website"
                    type="url"
                    defaultValue={company?.website || ""}
                    placeholder="https://company.com"
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <label className="block font-bold text-brand-deepNavy">
                  Industry
                  <input
                    name="industry"
                    defaultValue={company?.industry || ""}
                    placeholder="Software & Technology"
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
                <label className="block font-bold text-brand-deepNavy">
                  Company Size
                  <input
                    name="company_size"
                    defaultValue={company?.company_size || ""}
                    placeholder="e.g. 50-200 employees"
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <label className="block font-bold text-brand-deepNavy">
                  Headquarters
                  <input
                    name="headquarters"
                    defaultValue={company?.headquarters || ""}
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
                <label className="block font-bold text-brand-deepNavy">
                  City
                  <input
                    name="city"
                    defaultValue={company?.city || ""}
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
                <label className="block font-bold text-brand-deepNavy">
                  Country
                  <input
                    name="country"
                    defaultValue={company?.country || "India"}
                    className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                  />
                </label>
              </div>
              <label className="block font-bold text-brand-deepNavy">
                Address
                <input
                  name="address"
                  defaultValue={company?.address || ""}
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              <label className="block font-bold text-brand-deepNavy">
                Company Description
                <textarea
                  name="description"
                  rows={3}
                  defaultValue={company?.description || ""}
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2 font-medium"
                />
              </label>
              <label className="block font-bold text-brand-deepNavy">
                Optional Verification Evidence URL (Company Deck / LinkedIn / Official Page)
                <input
                  name="verification_evidence_url"
                  type="url"
                  defaultValue={company?.verification_evidence_url || ""}
                  placeholder="https://linkedin.com/company/..."
                  className="mt-1 w-full rounded-xl border border-brand-border px-3 py-2.5 font-medium"
                />
              </label>
              {companyUpdateMessage && (
                <p className="text-xs text-brand-corpBlue font-semibold" role="status">{companyUpdateMessage}</p>
              )}
              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button className="rounded-xl bg-brand-deepNavy text-brand-yellow px-4 py-2.5 text-xs font-extrabold">
                  Save Company Profile
                </button>
                {!stats?.job_posting_eligible && stats?.verification_status !== "Pending Admin Review" && (
                  <button
                    type="button"
                    onClick={handleSubmitVerification}
                    disabled={submittingVerification}
                    className="rounded-xl bg-brand-yellow hover:bg-brand-yellowHover px-4 py-2.5 text-xs font-extrabold text-brand-deepNavy"
                  >
                    {submittingVerification ? "Submitting..." : "Submit for Admin Verification"}
                  </button>
                )}
              </div>
            </form>
          </div>
        </div>
      )}

      {/* INTERVIEW SCHEDULING MODAL */}
      {interviewModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl border border-brand-border">
            <div className="flex items-center justify-between pb-3 border-b border-brand-border">
              <h3 className="font-bold text-sm text-brand-deepNavy">Schedule Candidate Interview</h3>
              <button onClick={() => setInterviewModalOpen(false)} className="text-slate-400">✕</button>
            </div>

            <form onSubmit={handleScheduleInterview} className="mt-4 space-y-3.5 text-xs">
              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Interview Round</label>
                <select
                  value={interviewType}
                  onChange={(e) => setInterviewType(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-brand-border"
                >
                  <option value="Technical">Technical Round</option>
                  <option value="Screening">HR Screening</option>
                  <option value="Managerial">Managerial Round</option>
                  <option value="Executive">Executive Leadership</option>
                </select>
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Date & Time</label>
                <input
                  type="datetime-local"
                  required
                  value={scheduledTime}
                  onChange={(e) => setScheduledTime(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-brand-border"
                />
              </div>

              <div>
                <label className="block font-bold text-brand-deepNavy mb-1">Meeting Link (Google Meet / Zoom)</label>
                <input
                  type="url"
                  placeholder="https://meet.google.com/..."
                  value={meetingLink}
                  onChange={(e) => setMeetingLink(e.target.value)}
                  className="w-full p-2.5 rounded-xl border border-brand-border"
                />
              </div>

              <button
                type="submit"
                disabled={scheduling}
                className="w-full py-2.5 bg-brand-yellow hover:bg-brand-yellowHover text-brand-deepNavy font-bold rounded-xl text-xs shadow-xs"
              >
                {scheduling ? "Scheduling..." : "Confirm & Send Invitation"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
