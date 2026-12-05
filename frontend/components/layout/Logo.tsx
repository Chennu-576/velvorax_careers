

import React from "react";
import Link from "next/link";
import Image from "next/image";

interface LogoProps {
  className?: string;
  variant?: "dark" | "light";
}

export default function Logo({
  className = "",
  variant = "dark",
}: LogoProps) {
  const isLight = variant === "light";

  return (
    <Link
      href="/"
      aria-label="VELVORAX Careers Portal Home"
      className={`flex items-center gap-2.5 group ${className}`}
    >
      {/* Official VELVORAX Logo */}
      <div className="relative flex items-center justify-center w-10 h-10 flex-shrink-0 transition-transform duration-300 group-hover:scale-105">
        <Image
          src="/images/logos/logo_velvorax.jpeg"
          alt="VELVORAX Logo"
          width={40}
          height={40}
          priority
          className="w-10 h-10 object-contain"
        />
      </div>

      {/* Brand Name and Portal Name */}
      <div className="flex flex-col">
        <div className="flex items-center tracking-wider">
          <span
            className="font-black text-xl tracking-tight text-white group-hover:text-slate-100 transition-colors"
          >
            VELVORAX
          </span>

          <span className="text-[#FACC15] font-extrabold text-xl ml-0.5">
            .
          </span>
        </div>

        <span
          className="text-[9px] uppercase tracking-widest font-semibold -mt-1 text-slate-400 group-hover:text-slate-300"
        >
          Careers Portal
        </span>
      </div>
    </Link>
  );
}


