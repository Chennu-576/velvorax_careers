"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { User, Building, AlertCircle, ArrowRight, Loader2, MapPin } from "lucide-react";
import Logo from "@/components/layout/Logo";
import { API_BASE_URL } from "@/lib/api";

interface CountryItem { id: number; name: string; flag_emoji?: string | null; phone_code?: string; }
interface StateItem { id: number; name: string; code?: string | null; }
interface DistrictItem { id: number; name: string; }
interface CityItem { id: number; name: string; }
interface MandalItem { id: number; name: string; }
interface PostalCodeItem { id: number; pin_code: string; locality_name?: string | null; }

// Reusable dark select style
const darkSelect = "w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#0A0A0A] text-[#F8FAFC] focus:outline-none focus:ring-2 focus:ring-[#FACC15]/60 text-xs font-medium disabled:opacity-50";
const darkInput = "w-full px-3.5 py-2.5 rounded-xl border border-white/10 bg-[#0A0A0A] text-[#F8FAFC] placeholder:text-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#FACC15]/60 text-xs font-medium";
const darkLabel = "block font-bold text-[#F8FAFC] mb-1";

export default function RegisterPage() {
  const router = useRouter();
  const [accountType, setAccountType] = useState<"Candidate" | "Recruiter/HR">("Candidate");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [countries, setCountries] = useState<CountryItem[]>([]);
  const [selectedCountryId, setSelectedCountryId] = useState<number | "">("");
  const [loadingCountries, setLoadingCountries] = useState(false);

  const [states, setStates] = useState<StateItem[]>([]);
  const [selectedStateId, setSelectedStateId] = useState<number | "">("");
  const [loadingStates, setLoadingStates] = useState(false);

  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [selectedDistrictId, setSelectedDistrictId] = useState<number | "">("");
  const [loadingDistricts, setLoadingDistricts] = useState(false);

  const [cities, setCities] = useState<CityItem[]>([]);
  const [selectedCityId, setSelectedCityId] = useState<number | "">("");
  const [loadingCities, setLoadingCities] = useState(false);

  const [mandals, setMandals] = useState<MandalItem[]>([]);
  const [selectedMandalId, setSelectedMandalId] = useState<number | "">("");
  const [loadingMandals, setLoadingMandals] = useState(false);

  const [postalCodes, setPostalCodes] = useState<PostalCodeItem[]>([]);
  const [selectedPostalCodeId, setSelectedPostalCodeId] = useState<number | "">("");
  const [pinCodeText, setPinCodeText] = useState("");
  const [loadingPostalCodes, setLoadingPostalCodes] = useState(false);

  const [companyName, setCompanyName] = useState("");
  const [companyWebsite, setCompanyWebsite] = useState("");
  const [companyLocation, setCompanyLocation] = useState("Hyderabad, India");
  const [designation, setDesignation] = useState("Talent Acquisition Specialist");

  const [termsAccepted, setTermsAccepted] = useState(false);
  const [whatsappConsent, setWhatsappConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [locationError, setLocationError] = useState<string | null>(null);

  const selectedCountryName = countries.find((c) => c.id === selectedCountryId)?.name || "";
  const districtLabel = ({
    India: "District",
    "United States": "County",
    Canada: "Census Division / Equivalent",
    Australia: "Local Government Area / Equivalent",
    Germany: "District / Independent City",
    Singapore: "Planning Area",
    "United Arab Emirates": "Municipality / Administrative Area",
    "United Kingdom": "County / Local Authority",
  } as Record<string, string>)[selectedCountryName] || "District / Administrative Area";

  useEffect(() => {
    setLoadingCountries(true);
    const controller = new AbortController();
    fetch(`${API_BASE_URL}/locations/countries`, { signal: controller.signal })
      .then((r) => { if (!r.ok) throw new Error("Country request failed"); return r.json(); })
      .then((data: CountryItem[]) => {
        setCountries(data);
      })
      .catch((err) => { if (err.name !== "AbortError") setLocationError("Countries could not be loaded. Please refresh and try again."); })
      .finally(() => setLoadingCountries(false));
    return () => controller.abort();
  }, []);

  useEffect(() => {
    setStates([]); setSelectedStateId(""); setDistricts([]); setSelectedDistrictId("");
    setCities([]); setSelectedCityId(""); setMandals([]); setSelectedMandalId("");
    setPostalCodes([]); setSelectedPostalCodeId(""); setPinCodeText("");
    setLoadingStates(false); setLoadingDistricts(false); setLoadingCities(false); setLoadingMandals(false); setLoadingPostalCodes(false);
    if (!selectedCountryId) return;
    const controller = new AbortController();
    setLoadingStates(true);
    setLocationError(null);
    fetch(`${API_BASE_URL}/locations/states/${selectedCountryId}`, { signal: controller.signal })
      .then((r) => { if (!r.ok) throw new Error("State request failed"); return r.json(); })
      .then((data: StateItem[]) => setStates(data))
      .catch((err) => { if (err.name !== "AbortError") setLocationError("States could not be loaded. Please try again."); })
      .finally(() => { if (!controller.signal.aborted) setLoadingStates(false); });
    return () => controller.abort();
  }, [selectedCountryId]);

  useEffect(() => {
    setDistricts([]); setSelectedDistrictId(""); setCities([]); setSelectedCityId("");
    setMandals([]); setSelectedMandalId(""); setPostalCodes([]); setSelectedPostalCodeId(""); setPinCodeText("");
    setLoadingDistricts(false); setLoadingCities(false); setLoadingMandals(false); setLoadingPostalCodes(false);
    if (!selectedStateId) return;
    const controller = new AbortController();
    setLoadingDistricts(true);
    setLocationError(null);
    fetch(`${API_BASE_URL}/locations/districts/${selectedStateId}`, { signal: controller.signal }).then(async (distRes) => {
      if (distRes.ok) setDistricts(await distRes.json());
      else throw new Error("District request failed");
    }).catch((err) => { if (err.name !== "AbortError") setLocationError("Districts could not be loaded. Please try again."); })
      .finally(() => { if (!controller.signal.aborted) setLoadingDistricts(false); });
    return () => controller.abort();
  }, [selectedStateId]);

  useEffect(() => {
    setCities([]); setSelectedCityId(""); setMandals([]); setSelectedMandalId("");
    setPostalCodes([]); setSelectedPostalCodeId(""); setPinCodeText("");
    setLoadingCities(false); setLoadingMandals(false); setLoadingPostalCodes(false);
    if (!selectedDistrictId) return;
    const controller = new AbortController();
    const hasIndiaSubdivisions = selectedCountryName === "India";
    setLoadingCities(true); setLoadingMandals(hasIndiaSubdivisions);
    setLocationError(null);
    Promise.all([
      fetch(`${API_BASE_URL}/locations/cities?district_id=${selectedDistrictId}`, { signal: controller.signal }),
      hasIndiaSubdivisions
        ? fetch(`${API_BASE_URL}/locations/mandals?district_id=${selectedDistrictId}`, { signal: controller.signal })
        : Promise.resolve(null),
    ]).then(async ([cityRes, mandalRes]) => {
      if (cityRes.ok) {
        const cityData: CityItem[] = await cityRes.json();
        setCities(cityData);
      } else throw new Error("City request failed");
      if (mandalRes?.ok) setMandals(await mandalRes.json());
      else if (mandalRes) throw new Error("Local subdivision request failed");
      else setMandals([]);
    }).catch((err) => { if (err.name !== "AbortError") setLocationError("Cities or local areas could not be loaded. Please try again."); })
      .finally(() => { if (!controller.signal.aborted) { setLoadingCities(false); setLoadingMandals(false); } });
    return () => controller.abort();
  }, [selectedDistrictId, selectedStateId, selectedCountryName]);

  useEffect(() => {
    if (!selectedCityId && !selectedDistrictId && !selectedMandalId) { setPostalCodes([]); setLoadingPostalCodes(false); return; }
    const controller = new AbortController();
    setLoadingPostalCodes(true);
    const params = new URLSearchParams();
    if (selectedCityId) params.append("city_id", String(selectedCityId));
    if (selectedDistrictId) params.append("district_id", String(selectedDistrictId));
    if (selectedMandalId) params.append("mandal_id", String(selectedMandalId));
    fetch(`${API_BASE_URL}/locations/postal-codes?${params.toString()}`, { signal: controller.signal })
      .then((r) => { if (!r.ok) throw new Error("Postal code request failed"); return r.json(); })
      .then((data: PostalCodeItem[]) => setPostalCodes(data))
      .catch((err) => { if (err.name !== "AbortError") setLocationError("Postal codes could not be loaded. You can still enter one manually."); })
      .finally(() => { if (!controller.signal.aborted) setLoadingPostalCodes(false); });
    return () => controller.abort();
  }, [selectedCityId, selectedDistrictId, selectedMandalId]);

  const selectedStateName = states.find((s) => s.id === selectedStateId)?.name || "";
  const selectedCityName = cities.find((c) => c.id === selectedCityId)?.name || "";

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirmPassword) { setError("Passwords do not match."); return; }
    if (!termsAccepted) { setError("You must accept the terms and privacy conditions to proceed."); return; }
    setLoading(true);
    try {
      if (accountType === "Candidate") {
        const payload = {
          full_name: fullName.trim(), email: email.trim(), phone: phone.trim() || undefined,
          password, confirm_password: confirmPassword,
          country_id: selectedCountryId ? Number(selectedCountryId) : undefined,
          state_id: selectedStateId ? Number(selectedStateId) : undefined,
          district_id: selectedDistrictId ? Number(selectedDistrictId) : undefined,
          city_id: selectedCityId ? Number(selectedCityId) : undefined,
          mandal_id: selectedMandalId ? Number(selectedMandalId) : undefined,
          postal_code_id: selectedPostalCodeId ? Number(selectedPostalCodeId) : undefined,
          country: selectedCountryName || undefined, state: selectedStateName || undefined,
          city: selectedCityName || undefined, pin_code: pinCodeText.trim() || undefined,
          terms_accepted: termsAccepted,
          whatsapp_consent: whatsappConsent,
        };
        const res = await fetch(`${API_BASE_URL}/auth/register/candidate`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Candidate registration failed.");
        router.push(`/login?registered=1&email=${encodeURIComponent(data.email)}&verify=1&email_sent=${data.verification_email_sent ? "1" : "0"}`);
      } else {
        const res = await fetch(`${API_BASE_URL}/auth/register/recruiter`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            full_name: fullName.trim(), work_email: email.trim(), phone: phone.trim() || undefined,
            company_name: companyName.trim(), company_website: companyWebsite.trim() || undefined,
            company_location: companyLocation.trim(), designation: designation.trim(),
            password, confirm_password: confirmPassword, terms_accepted: termsAccepted,
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Recruiter registration failed.");
        router.push(`/login?registered=1&email=${encodeURIComponent(data.email)}&verify=1&email_sent=${data.verification_email_sent ? "1" : "0"}`);
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#030308] flex items-center justify-center px-3 py-6 sm:px-4 sm:py-12">
      <div className="w-full max-w-xl min-w-0 bg-[#0D1016] rounded-2xl sm:rounded-3xl border border-white/10 p-4 sm:p-8 shadow-2xl">
        {/* Header */}
        <div className="text-center mb-6">
          <div className="flex justify-center mb-3"><Logo /></div>
          <h1 className="text-2xl font-extrabold text-[#F8FAFC]">Create Your VELVORAX Account</h1>
          <p className="text-xs text-[#94A3B8] mt-1">
            Join thousands of professionals and hiring organizations on our unified platform.
          </p>
        </div>

        {/* Account Type Selector */}
        <div className="mb-6">
          <label className="block text-xs font-bold uppercase tracking-wider text-[#94A3B8] mb-2">Register As</label>
          <div className="grid grid-cols-2 gap-2 p-1.5 bg-[#0A0A0A] rounded-2xl border border-white/10">
            {(["Candidate", "Recruiter/HR"] as const).map((type) => (
              <button
                key={type}
                type="button"
                onClick={() => { setAccountType(type); setError(null); }}
                className={`py-3 px-4 rounded-xl font-bold text-xs flex items-center justify-center gap-2 transition-all ${
                  accountType === type
                    ? "bg-[#FACC15] text-[#030308] shadow-sm"
                    : "text-[#94A3B8] hover:text-[#F8FAFC]"
                }`}
              >
                {type === "Candidate" ? <User className="w-4 h-4" /> : <Building className="w-4 h-4" />}
                <span>{type === "Candidate" ? "Job Seeker / Candidate" : "Recruiter / HR Partner"}</span>
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="mb-5 p-3.5 bg-red-950/60 border border-red-500/40 text-red-400 rounded-xl text-xs flex items-start gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
            <span className="leading-snug">{error}</span>
          </div>
        )}

        {accountType === "Candidate" && locationError && (
          <div role="status" className="mb-4 rounded-xl border border-amber-500/30 bg-amber-950/30 px-3 py-2 text-xs text-amber-200">
            {locationError}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          {/* Name & Email */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className={darkLabel}>Full Name</label>
              <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="e.g. Rahul Sharma" className={darkInput} />
            </div>
            <div>
              <label className={darkLabel}>{accountType === "Candidate" ? "Email Address" : "Work Email"}</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder={accountType === "Candidate" ? "rahul@email.com" : "rahul@company.com"} className={darkInput} />
            </div>
          </div>

          {/* Phone */}
          <div>
            <label className={darkLabel}>Phone Number</label>
            <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+91 9985201116" className={darkInput} />
          </div>

          {/* Recruiter Company Fields */}
          {accountType === "Recruiter/HR" && (
            <div className="space-y-3.5 p-4 bg-[#0A0A0A] rounded-2xl border border-white/10">
              <span className="text-xs font-bold text-[#FACC15] uppercase tracking-wider block">Company &amp; Business Information</span>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className={darkLabel}>Company Name</label>
                  <input type="text" required value={companyName} onChange={(e) => setCompanyName(e.target.value)} placeholder="e.g. VELVORAX Solutions" className={darkInput} />
                </div>
                <div>
                  <label className={darkLabel}>Company Website</label>
                  <input type="url" value={companyWebsite} onChange={(e) => setCompanyWebsite(e.target.value)} placeholder="https://company.com" className={darkInput} />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className={darkLabel}>Your Designation</label>
                  <input type="text" required value={designation} onChange={(e) => setDesignation(e.target.value)} placeholder="e.g. Lead Talent Acquisition" className={darkInput} />
                </div>
                <div>
                  <label className={darkLabel}>Headquarters / Location</label>
                  <input type="text" required value={companyLocation} onChange={(e) => setCompanyLocation(e.target.value)} placeholder="Hyderabad, India" className={darkInput} />
                </div>
              </div>
            </div>
          )}

          {/* Candidate Dynamic Location Hierarchy */}
          {accountType === "Candidate" && (
            <div className="min-w-0 space-y-3.5 p-3 sm:p-4 bg-[#0A0A0A] rounded-2xl border border-white/10">
              <div className="flex items-center gap-1.5 text-xs font-bold text-[#FACC15] uppercase tracking-wider">
                <MapPin className="w-3.5 h-3.5" />
                <span>Geographic Location Hierarchy</span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* Country */}
                <div>
                  <label className={darkLabel}>Country *</label>
                  <div className="relative">
                    <select value={selectedCountryId} onChange={(e) => setSelectedCountryId(e.target.value ? Number(e.target.value) : "")} disabled={loadingCountries} className={darkSelect}>
                      <option value="">Select Country</option>
                      {countries.map((c) => <option key={c.id} value={c.id}>{c.flag_emoji ? `${c.flag_emoji} ` : ""}{c.name}</option>)}
                    </select>
                    {loadingCountries && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                  </div>
                </div>
                {/* State */}
                <div>
                  <label className={darkLabel}>State / Province / Region *</label>
                  <div className="relative">
                    <select value={selectedStateId} onChange={(e) => setSelectedStateId(e.target.value ? Number(e.target.value) : "")} disabled={!selectedCountryId || loadingStates} className={darkSelect}>
                      <option value="">{!selectedCountryId ? "Select Country first" : loadingStates ? "Loading States..." : "Select State"}</option>
                      {states.map((s) => <option key={s.id} value={s.id}>{s.name}{s.code ? ` (${s.code})` : ""}</option>)}
                    </select>
                    {loadingStates && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* District */}
                <div>
                  <label className={darkLabel}>{districtLabel} *</label>
                  <div className="relative">
                    <select value={selectedDistrictId} onChange={(e) => setSelectedDistrictId(e.target.value ? Number(e.target.value) : "")} disabled={!selectedStateId || loadingDistricts} className={darkSelect}>
                      <option value="">{!selectedStateId ? "Select State first" : loadingDistricts ? "Loading Districts..." : districts.length === 0 ? "No districts listed (optional)" : "Select District"}</option>
                      {districts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
                    </select>
                    {loadingDistricts && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                  </div>
                </div>
                {/* City */}
                <div>
                  <label className={darkLabel}>City / Town / Municipality <span className="text-[#94A3B8] font-normal">(Optional where no sourced city list is available)</span></label>
                  <div className="relative">
                    <select value={selectedCityId} onChange={(e) => setSelectedCityId(e.target.value ? Number(e.target.value) : "")} disabled={!selectedDistrictId || loadingCities} className={darkSelect}>
                      <option value="">{!selectedDistrictId ? "Select District first" : loadingCities ? "Loading Cities..." : cities.length === 0 ? "No cities found" : "Select City"}</option>
                      {cities.map((ct) => <option key={ct.id} value={ct.id}>{ct.name}</option>)}
                    </select>
                    {loadingCities && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                  </div>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {/* India uses a separate district-scoped mandal/tehsil/taluk list. */}
                {selectedCountryName === "India" && (
                  <div>
                    <label className={darkLabel}>Mandal / Tehsil / Taluk <span className="text-[#94A3B8] font-normal">(Optional)</span></label>
                    <div className="relative">
                      <select value={selectedMandalId} onChange={(e) => setSelectedMandalId(e.target.value ? Number(e.target.value) : "")} disabled={!selectedDistrictId || loadingMandals} className={darkSelect}>
                        <option value="">{!selectedDistrictId ? "Select District first" : loadingMandals ? "Loading Mandals..." : mandals.length === 0 ? "No local subdivisions listed" : "Select Mandal / Tehsil / Taluk"}</option>
                        {mandals.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                      </select>
                      {loadingMandals && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                    </div>
                  </div>
                )}
                {/* Postal Code */}
                <div>
                  <label className={darkLabel}>Postal Code / PIN Code <span className="text-[#94A3B8] font-normal">(Optional)</span></label>
                  {postalCodes.length > 0 ? (
                    <div className="relative">
                      <select value={selectedPostalCodeId} onChange={(e) => { const val = e.target.value ? Number(e.target.value) : ""; setSelectedPostalCodeId(val); const pin = postalCodes.find((p) => p.id === val); if (pin) setPinCodeText(pin.pin_code); }} className={darkSelect}>
                        <option value="">Select PIN Code</option>
                        {postalCodes.map((p) => <option key={p.id} value={p.id}>{p.pin_code}{p.locality_name ? ` (${p.locality_name})` : ""}</option>)}
                      </select>
                      {loadingPostalCodes && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                    </div>
                  ) : (
                    <div className="relative">
                      <input type="text" value={pinCodeText} onChange={(e) => setPinCodeText(e.target.value)} placeholder="e.g. 500081" maxLength={10} className={darkInput} />
                      {loadingPostalCodes && <Loader2 className="w-3.5 h-3.5 animate-spin absolute right-3 top-3 text-[#94A3B8]" />}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Passwords */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            <div>
              <label className={darkLabel}>Password</label>
              <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} maxLength={72} placeholder="At least 8 characters" className={darkInput} />
            </div>
            <div>
              <label className={darkLabel}>Confirm Password</label>
              <input type="password" required value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} minLength={8} maxLength={72} placeholder="Re-enter password" className={darkInput} />
            </div>
          </div>

          {/* Terms */}
          <div className="pt-2">
            {accountType === "Candidate" && (
              <label className="mb-3 flex items-start gap-2 text-[#94A3B8] cursor-pointer text-xs">
                <input
                  type="checkbox"
                  checked={whatsappConsent}
                  onChange={(e) => setWhatsappConsent(e.target.checked)}
                  className="accent-[#FACC15] mt-0.5"
                />
                <span className="leading-relaxed">
                  I agree to receive optional WhatsApp notifications from VELVORAX Careers about my job applications and application updates. You can opt out anytime from the candidate dashboard.
                </span>
              </label>
            )}
            <label className="flex items-start gap-2 text-[#94A3B8] cursor-pointer text-xs">
              <input type="checkbox" checked={termsAccepted} onChange={(e) => setTermsAccepted(e.target.checked)} className="accent-[#FACC15] mt-0.5" />
              <span className="leading-relaxed">
                I agree to VELVORAX Careers Terms of Service, Privacy Policy, and candidate/recruiter code of conduct.
              </span>
            </label>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 bg-[#FACC15] hover:bg-[#FFD700] text-[#030308] font-extrabold text-sm rounded-xl shadow-sm transition-all active:scale-[0.98] flex items-center justify-center gap-2 mt-4 disabled:opacity-60"
          >
            <span>{loading ? "Registering Account..." : `Complete ${accountType} Registration`}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="mt-6 pt-5 border-t border-white/10 text-center text-xs text-[#94A3B8]">
          Already registered?{" "}
          <Link href="/login" className="font-bold text-[#FACC15] hover:underline">Sign In Here</Link>
        </div>
      </div>
    </div>
  );
}
