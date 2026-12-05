import React from "react";
import Link from "next/link";
import Image from "next/image";
import { MapPin, Briefcase, DollarSign, Clock, Building2, CheckCircle2 } from "lucide-react";

export interface JobCardProps {
  id: number;
  title: string;
  slug: string;
  companyName: string;
  companyLogo?: string | null;
  isVerified?: boolean;
  location: string;
  employmentType: string;
  workArrangement: string;
  experienceLevel: string;
  salary?: string | null;
  skills?: string[];
  postedDate: string;
  descriptionPreview?: string;
  onApplyClick?: () => void;
}

export default function JobCard({
  id,
  title,
  slug,
  companyName,
  companyLogo,
  isVerified,
  location,
  employmentType,
  workArrangement,
  experienceLevel,
  salary,
  skills = [],
  postedDate,
  descriptionPreview,
  onApplyClick,
}: JobCardProps) {
  const getArrangementBadge = () => {
    switch (workArrangement.toLowerCase()) {
      case "remote":
        return "bg-emerald-500/10 text-emerald-400 border-emerald-500/25";
      case "hybrid":
        return "bg-blue-500/10 text-blue-400 border-blue-500/25";
      default:
        return "bg-slate-800 text-slate-300 border-white/10";
    }
  };

  return (
    <div className="group bg-[#0D1016] rounded-2xl border border-white/10 p-6 shadow-md hover:shadow-2xl hover:border-[#FACC15]/60 hover:bg-[#131822] transition-all flex flex-col justify-between">
      <div>
        {/* Top Header: Company & Badges */}
        <div className="flex items-start justify-between gap-4 mb-4">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-xl bg-[#030308] border border-white/10 flex items-center justify-center overflow-hidden flex-shrink-0">
              {companyLogo ? (
                <img
                  src={companyLogo}
                  alt={companyName}
                  width={48}
                  height={48}
                  className="w-full h-full object-cover"
                />
              ) : (
                <Building2 className="w-6 h-6 text-[#FACC15]" />
              )}
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-semibold text-white">
                  {companyName}
                </span>
                {isVerified && (
                  <span title="Verified Hiring Partner">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  </span>
                )}
              </div>
              <div className="flex items-center gap-1.5 text-xs text-slate-400 mt-0.5">
                <MapPin className="w-3.5 h-3.5 text-slate-500" />
                <span>{location}</span>
              </div>
            </div>
          </div>

          <span
            className={`px-3 py-1 rounded-full text-xs font-semibold border ${getArrangementBadge()}`}
          >
            {workArrangement}
          </span>
        </div>

        {/* Job Title */}
        <Link href={`/jobs/${slug}`}>
          <h3 className="text-lg font-bold text-white group-hover:text-[#FACC15] transition-colors mb-2 line-clamp-1">
            {title}
          </h3>
        </Link>

        {/* Description Preview */}
        {descriptionPreview && (
          <p className="text-xs text-slate-400 line-clamp-2 mb-4 leading-relaxed">
            {descriptionPreview}
          </p>
        )}

        {/* Highlights: Experience, Type, Salary */}
        <div className="grid grid-cols-2 gap-2 text-xs text-slate-400 mb-4">
          <div className="flex items-center gap-1.5">
            <Briefcase className="w-3.5 h-3.5 text-slate-500" />
            <span>
              {experienceLevel} • {employmentType}
            </span>
          </div>
          {salary && (
            <div className="flex items-center gap-1.5 text-[#FACC15] font-semibold">
              <DollarSign className="w-3.5 h-3.5 text-[#FACC15]" />
              <span>{salary}</span>
            </div>
          )}
        </div>

        {/* Skills Pills */}
        {skills.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-5">
            {skills.slice(0, 4).map((skill, idx) => (
              <span
                key={idx}
                className="px-2.5 py-0.5 rounded-md text-[11px] font-medium bg-[#030308] text-slate-300 border border-white/10"
              >
                {skill}
              </span>
            ))}
            {skills.length > 4 && (
              <span className="px-2 py-0.5 rounded-md text-[11px] font-medium text-slate-500">
                +{skills.length - 4} more
              </span>
            )}
          </div>
        )}
      </div>

      {/* Card Footer: Date & CTAs */}
      <div className="pt-4 border-t border-white/10 flex items-center justify-between">
        <div className="flex items-center gap-1 text-[11px] text-slate-400">
          <Clock className="w-3.5 h-3.5 text-slate-500" />
          <span>{postedDate}</span>
        </div>

        <div className="flex items-center gap-2">
          <Link
            href={`/jobs/${slug}`}
            className="px-3 py-1.5 text-xs font-semibold text-slate-300 hover:text-white hover:bg-white/5 rounded-lg transition-colors"
          >
            Details
          </Link>
          <Link
            href={`/jobs/${slug}`}
            className="px-3.5 py-1.5 text-xs font-extrabold bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] rounded-lg shadow-sm transition-all transform active:scale-95"
          >
            Apply Now
          </Link>
        </div>
      </div>
    </div>
  );
}
