"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ShieldCheck,
  CheckCircle2,
  Users,
  Award,
  Globe2,
  Cpu,
  Layers,
  Sparkles,
  ArrowRight,
  MapPin,
  Mail,
  Phone,
  Code2,
  Smartphone,
  BarChart3,
  Megaphone,
  Bot
} from "lucide-react";
import { API_BASE_URL } from "@/lib/api";
import Image from "next/image";

export default function AboutClient() {
  const [cmsData, setCmsData] = useState<any>(null);

  useEffect(() => {
    fetch(`${API_BASE_URL}/cms/content/about_page`)
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setCmsData(data))
      .catch((err) => console.error(err));
  }, []);

  return (
    <div className="flex flex-col min-h-screen bg-[#030308] text-[#F8FAFC]">
      {/* HERO SECTION */}
      <section className="bg-[#030308] text-white py-20 lg:py-24 border-b border-white/10 relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-[#FACC15]/10 via-transparent to-transparent pointer-events-none" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#0D1016] border border-[#FACC15]/30 text-[#FACC15] text-xs font-semibold mb-6 shadow-sm">
            <Sparkles className="w-3.5 h-3.5 text-[#FACC15]" />
            <span>Official Corporate Profile</span>
          </div>

          <h1 className="text-4xl sm:text-5xl lg:text-5xl font-black tracking-tight text-[#F8FAFC]">
            {cmsData?.title || "About VELVORAX"}
          </h1>

          <p className="mt-4 text-xl sm:text-2xl font-bold text-[#FACC15] max-w-3xl mx-auto">
            {cmsData?.subtitle || "Smart Automation. Better Relationships. Faster Growth."}
          </p>

          <p className="mt-6 text-sm sm:text-base text-[#94A3B8] max-w-2xl mx-auto leading-relaxed">
            {cmsData?.body ||
              "We built Velvorax's recruitment and automation platform to connect ambitious talent with high-impact careers through modern technology, automated workflows, and verified hiring partnerships."}
          </p>
        </div>
      </section>

      {/* FOUNDER & EXECUTIVE LEADERSHIP */}
      <section className="py-20 bg-[#0A0A0A] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
          <div className="bg-[#0D1016] rounded-3xl border border-white/10 p-8 lg:p-12 shadow-2xl flex flex-col md:flex-row items-center gap-8 lg:gap-12 hover:border-[#FACC15]/40 transition-colors">
            {/* Executive Avatar / Profile Card */}
            <div className="w-48 h-48 sm:w-56 sm:h-56 rounded-2xl bg-[#030308] border-2 border-[#FACC15] flex flex-col items-center justify-center text-center p-4 flex-shrink-0 shadow-lg relative group">
              <div className="w-40 h-40 border-1 border-[#FACC15] ">
                 <Image
                   src="/images/logos/founder_pic.jpeg"
                   alt="Vagga Raraju - Founder & CEO"
                   fill
                   sizes="150px"
                   className="object-cover"
                 />
              </div>
              <span className="text-[#F8FAFC] font-extrabold text-base tracking-wide">Vagga Raraju</span>
              <span className="text-[#FACC15] text-xs font-semibold mt-1">
                Founder & CEO
              </span>
            </div>

            <div className="flex-1 space-y-4">
              <div className="inline-block px-3 py-1 bg-[#FACC15]/15 border border-[#FACC15]/30 text-[#FACC15] text-xs font-bold rounded-lg">
                Executive Leadership
              </div>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-[#F8FAFC]">
                Vagga Raraju
              </h2>
              <p className="text-sm font-semibold text-[#FACC15]">
                Founder & Chief Executive Officer — VELVORAX Software Solutions
              </p>
              <p className="text-sm text-[#94A3B8] leading-relaxed">
                Leading the company with a commitment to technology-driven growth, Vagga Raraju founded VELVORAX Software Solutions to empower enterprises and candidates with next-generation CRM architecture, workflow intelligence, and streamlined recruitment connectivity across IT and Non-IT domains.
              </p>
              <div className="pt-2 flex flex-wrap gap-4 text-xs font-medium text-[#F8FAFC]">
                <span className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#030308] border border-white/10">
                  <CheckCircle2 className="w-4 h-4 text-[#FACC15]" />
                  Enterprise Architecture
                </span>
                <span className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#030308] border border-white/10">
                  <CheckCircle2 className="w-4 h-4 text-[#FACC15]" />
                  AI & Workflow Automation
                </span>
                <span className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#030308] border border-white/10">
                  <CheckCircle2 className="w-4 h-4 text-[#FACC15]" />
                  Global Talent Ecosystems
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* WHAT WE DO */}
      <section className="py-20 bg-[#030308] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
              Core Capabilities
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-[#F8FAFC] mt-2">
              What We Do
            </h2>
            <p className="text-sm text-[#94A3B8] mt-3">
              End-to-end digital engineering and AI recruitment infrastructure driving scalable career and enterprise transformation.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: Code2,
                title: "Website Development",
                desc: "High-performance full-stack web applications, portals, and SaaS platforms built with Next.js, React, and TypeScript.",
              },
              {
                icon: Smartphone,
                title: "Mobile App Development",
                desc: "Native and cross-platform mobile experiences delivering intuitive UI and robust offline capabilities.",
              },
              {
                icon: BarChart3,
                title: "CRM & Sales Automation",
                desc: "Intelligent CRM technology that automates customer funnels, lead nurturing, and relationship operations.",
              },
              {
                icon: Megaphone,
                title: "Digital Marketing",
                desc: "Performance marketing, SEO engineering, and data-driven client acquisition campaigns.",
              },
              {
                icon: Bot,
                title: "Process Automation",
                desc: "Custom AI automation bots, API integrations, and robotic process automation eliminating manual workloads.",
              },
              {
                icon: Globe2,
                title: "Global Talent Acquisition",
                desc: "Dedicated recruitment infrastructure connecting candidates, recruiters, and companies across global locations.",
              },
            ].map((service, idx) => {
              const Icon = service.icon;
              return (
                <div
                  key={idx}
                  className="p-6 rounded-2xl border border-white/10 bg-[#0D1016] hover:border-[#FACC15]/50 hover:bg-[#131822] transition-all group"
                >
                  <div className="w-12 h-12 rounded-xl bg-[#030308] border border-white/10 flex items-center justify-center text-[#FACC15] mb-5 group-hover:scale-105 transition-transform">
                    <Icon className="w-6 h-6" />
                  </div>
                  <h3 className="font-bold text-base text-[#F8FAFC] mb-2 group-hover:text-[#FACC15] transition-colors">
                    {service.title}
                  </h3>
                  <p className="text-xs sm:text-sm text-[#94A3B8] leading-relaxed">
                    {service.desc}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* VISION & MISSION */}
      <section className="py-20 bg-[#0A0A0A] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <div className="p-8 lg:p-10 rounded-3xl bg-[#0D1016] text-[#F8FAFC] border border-white/10 hover:border-[#FACC15]/40 transition-colors">
              <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
                Our Vision
              </span>
              <h3 className="text-2xl font-bold mt-2 mb-4 text-[#F8FAFC]">
                Shaping the Future of Intelligent Business & Hiring
              </h3>
              <p className="text-sm text-[#94A3B8] leading-relaxed">
                To be the premier global platform where intelligent automation meets human potential, empowering businesses to operate seamlessly and individuals to discover meaningful careers without friction.
              </p>
            </div>

            <div className="p-8 lg:p-10 rounded-3xl bg-[#0D1016] border border-white/10 text-[#F8FAFC] hover:border-[#FACC15]/40 transition-colors">
              <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
                Our Mission
              </span>
              <h3 className="text-2xl font-bold mt-2 mb-4 text-[#F8FAFC]">
                Empowering Growth Through Cutting-Edge Technology
              </h3>
              <p className="text-sm text-[#94A3B8] leading-relaxed">
                We engineer dependable, secure, and scalable automation tools and recruitment platforms that elevate productivity, nurture transparent hiring partnerships, and foster enduring economic prosperity.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* WHY VELVORAX? (5 PILLARS) */}
      <section className="py-20 bg-[#030308] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
              Key Value Drivers
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-[#F8FAFC] mt-2">
              Why VELVORAX?
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4">
            {[
              {
                title: "One Account, Multiple Companies",
                desc: "Unified identity access across hiring partners and portfolio organizations.",
              },
              {
                title: "All-In-One Platform",
                desc: "Discovery, ATS, resume vault, and interview scheduling under a single roof.",
              },
              {
                title: "Automation-Driven Growth",
                desc: "Accelerating workflows through AI, eliminating tedious recruitment friction.",
              },
              {
                title: "Scalable Solutions",
                desc: "PostgreSQL relational architecture engineered for high concurrency.",
              },
              {
                title: "Dedicated Support",
                desc: "Reliable guidance and round-the-clock enterprise onboarding support.",
              },
            ].map((pillar, idx) => (
              <div
                key={idx}
                className="p-6 rounded-2xl border border-white/10 bg-[#0D1016] text-center flex flex-col justify-between hover:border-[#FACC15]/40 transition-all"
              >
                <div>
                  <div className="w-10 h-10 mx-auto rounded-full bg-[#FACC15]/15 border border-[#FACC15]/30 flex items-center justify-center text-[#FACC15] mb-4">
                    <span className="font-extrabold text-sm">{idx + 1}</span>
                  </div>
                  <h4 className="font-bold text-sm text-[#F8FAFC] mb-2">
                    {pillar.title}
                  </h4>
                  <p className="text-xs text-[#94A3B8] leading-relaxed">
                    {pillar.desc}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* OUR 5-STEP APPROACH */}
      <section className="py-20 bg-[#0A0A0A] border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <span className="text-xs font-bold uppercase tracking-widest text-[#FACC15]">
              Proven Methodology
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold text-[#F8FAFC] mt-2">
              Our Approach
            </h2>
            <p className="text-sm text-[#94A3B8] mt-3">
              A disciplined five-stage delivery process turning career and hiring challenges into scalable victories.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[
              { stage: "01", name: "Understand", desc: "Thorough technical requirement analysis and strategic alignment." },
              { stage: "02", name: "Build", desc: "Robust engineering, clean database models, and modern UX architecture." },
              { stage: "03", name: "Automate", desc: "Infusing AI-powered automation to supercharge recruitment throughput." },
              { stage: "04", name: "Convert", desc: "Optimizing conversion funnels, applicant pipelines, and interview cycles." },
              { stage: "05", name: "Scale", desc: "Continuous performance tuning, global replication, and enterprise reliability." },
            ].map((step, idx) => (
              <div
                key={idx}
                className="p-6 rounded-2xl bg-[#0D1016] border border-white/10 hover:border-[#FACC15]/50 transition-all"
              >
                <span className="inline-block text-xs font-black text-black bg-[#FACC15] px-2.5 py-1 rounded-md mb-4">
                  Step {step.stage}
                </span>
                <h4 className="font-bold text-base text-[#F8FAFC] mb-2">
                  {step.name}
                </h4>
                <p className="text-xs text-[#94A3B8] leading-relaxed">
                  {step.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CONTACT & HEADQUARTERS VERIFIED SECTION */}
      <section className="py-20 bg-[#030308]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="p-6 rounded-2xl bg-[#0D1016] border border-white/10 hover:border-[#FACC15]/40 transition-colors">
              <MapPin className="w-6 h-6 text-[#FACC15] mb-4" />
              <h4 className="font-bold text-sm text-[#F8FAFC] mb-2">Corporate Headquarters</h4>
              <p className="text-xs text-[#94A3B8] leading-relaxed">
                Flat 303, Sri Mani Sai Arcade, &apos;X&apos; Road Miyapur, Hyderabad, Telangana - 500049.
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-[#0D1016] border border-white/10 hover:border-[#FACC15]/40 transition-colors">
              <Mail className="w-6 h-6 text-[#FACC15] mb-4" />
              <h4 className="font-bold text-sm text-[#F8FAFC] mb-2">Direct Inquiries</h4>
              <p className="text-xs text-[#94A3B8]">
                <a href="mailto:raraju@velvorax.tech" className="hover:text-[#FACC15] transition-colors">
                  raraju@velvorax.tech
                </a>
              </p>
            </div>

            <div className="p-6 rounded-2xl bg-[#0D1016] border border-white/10 hover:border-[#FACC15]/40 transition-colors">
              <Phone className="w-6 h-6 text-[#FACC15] mb-4" />
              <h4 className="font-bold text-sm text-[#F8FAFC] mb-2">Telephone Contact</h4>
              <p className="text-xs text-[#94A3B8]">
                <a href="tel:+919985201116" className="hover:text-[#FACC15] transition-colors">
                  +91 9985201116
                </a>
              </p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
