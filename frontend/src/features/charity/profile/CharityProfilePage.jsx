import {
  ArrowRight,
  BadgeCheck,
  Building2,
  Globe,
  Mail,
  MapPin,
  Phone,
  RefreshCw,
  ShieldCheck,
  User,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const initialFormData = {
  organization_name: "",
  registration_number: "",
  contact_person_name: "",
  contact_email: "",
  contact_phone: "",
  address: "",
  city: "",
  state: "",
  pincode: "",
  website: "",
  mission: "",
};

function CharityProfilePage() {
  const [charity, setCharity] = useState(null);
  const [formData, setFormData] = useState(initialFormData);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [profileExists, setProfileExists] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function fetchCharityProfile() {
    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const response = await axiosInstance.get("/charities/me/");

      setCharity(response.data);
      setProfileExists(true);

      setFormData({
        organization_name: response.data.organization_name || "",
        registration_number: response.data.registration_number || "",
        contact_person_name: response.data.contact_person_name || "",
        contact_email: response.data.contact_email || "",
        contact_phone: response.data.contact_phone || "",
        address: response.data.address || "",
        city: response.data.city || "",
        state: response.data.state || "",
        pincode: response.data.pincode || "",
        website: response.data.website || "",
        mission: response.data.mission || "",
      });
    } catch (err) {
      if (err.response?.status === 404) {
        setProfileExists(false);
        setCharity(null);
        setFormData(initialFormData);
      } else {
        setError(
          err.response?.data?.detail ||
            err.response?.data?.message ||
            "Unable to load charity profile."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCharityProfile();
  }, []);

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  }

  function getApiError(err) {
    const data = err.response?.data;

    if (!data) {
      return "Unable to submit charity profile.";
    }

    if (typeof data === "string") {
      return data;
    }

    if (data.detail) {
      return data.detail;
    }

    if (data.message) {
      return data.message;
    }

    const firstKey = Object.keys(data)[0];

    if (firstKey && Array.isArray(data[firstKey])) {
      return data[firstKey][0];
    }

    if (firstKey && typeof data[firstKey] === "string") {
      return data[firstKey];
    }

    return "Unable to submit charity profile. Please check your details.";
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      let response;

      if (profileExists) {
        response = await axiosInstance.put("/charities/me/", formData);
        setSuccess("Charity profile updated successfully.");
      } else {
        response = await axiosInstance.post("/charities/register/", formData);
        setSuccess(
          "Charity profile submitted successfully. Please wait for SuperAdmin approval."
        );
      }

      setCharity(response.data);
      setProfileExists(true);
      await fetchCharityProfile();
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading charity profile..." />;
  }

  const status = charity?.verification_status || "PROFILE_NOT_SUBMITTED";

  return (
    <div className="space-y-8">
      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
        <div className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Charity Profile
            </p>

            <h1 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
              Registration and approval status
            </h1>

            <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
              Submit your charity organization details for SuperAdmin
              verification. Approved charities can receive donations and create
              campaigns. Yes, the paperwork dragon must be fed first.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <button
                type="button"
                onClick={fetchCharityProfile}
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <RefreshCw size={17} />
                Refresh Status
              </button>
            </div>
          </div>

          <StatusCard status={status} charity={charity} />
        </div>
      </section>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-700">
          {success}
        </div>
      )}

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
        <div className="mb-8">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <Building2 size={28} />
          </div>

          <h2 className="text-2xl font-bold text-slate-950">
            {profileExists
              ? "Update charity organization details"
              : "Submit charity organization details"}
          </h2>

          <p className="mt-2 text-sm leading-6 text-slate-500">
            These details will be reviewed by SuperAdmin before public approval.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid gap-5 md:grid-cols-2">
            <InputWithIcon
              label="Organization Name"
              icon={Building2}
              name="organization_name"
              value={formData.organization_name}
              onChange={handleChange}
              required
              placeholder="Organization name"
            />

            <InputWithIcon
              label="Government / NGO Registration Number"
              icon={BadgeCheck}
              name="registration_number"
              value={formData.registration_number}
              onChange={handleChange}
              required
              placeholder="Government registration number"
            />
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <InputWithIcon
              label="Contact Person Name"
              icon={User}
              name="contact_person_name"
              value={formData.contact_person_name}
              onChange={handleChange}
              required
              placeholder="Contact person"
            />

            <InputWithIcon
              label="Contact Email"
              icon={Mail}
              type="email"
              name="contact_email"
              value={formData.contact_email}
              onChange={handleChange}
              required
              placeholder="organization@domain.com"
            />
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <InputWithIcon
              label="Contact Phone"
              icon={Phone}
              name="contact_phone"
              value={formData.contact_phone}
              onChange={handleChange}
              required
              placeholder="10-digit phone number"
            />

            <InputWithIcon
              label="Website"
              icon={Globe}
              name="website"
              value={formData.website}
              onChange={handleChange}
              placeholder="https://organization-domain.org"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Address
            </label>

            <textarea
              name="address"
              value={formData.address}
              onChange={handleChange}
              required
              rows={3}
              placeholder="Full charity office address"
              className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <div className="grid gap-5 md:grid-cols-3">
            <InputWithIcon
              label="City"
              icon={MapPin}
              name="city"
              value={formData.city}
              onChange={handleChange}
              required
              placeholder="City"
            />

            <InputWithIcon
              label="State"
              icon={MapPin}
              name="state"
              value={formData.state}
              onChange={handleChange}
              required
              placeholder="State or region"
            />

            <InputWithIcon
              label="Pincode"
              icon={MapPin}
              name="pincode"
              value={formData.pincode}
              onChange={handleChange}
              required
              placeholder="Postal code"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Mission / Work Description
            </label>

            <textarea
              name="mission"
              value={formData.mission}
              onChange={handleChange}
              required
              rows={5}
              placeholder="Explain your charity mission, work area, and who you help..."
              className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-4 text-sm font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-blue-300"
          >
            {submitting
              ? "Submitting..."
              : profileExists
              ? "Update Charity Profile"
              : "Submit for Approval"}
            <ArrowRight size={17} />
          </button>
        </form>
      </section>
    </div>
  );
}

function StatusCard({ status, charity }) {
  const styles = {
    PROFILE_NOT_SUBMITTED: {
      title: "Profile not submitted",
      text: "Submit your charity details to start approval process.",
      badge: "Not Submitted",
      className: "bg-slate-50 text-slate-700",
      iconClass: "bg-slate-100 text-slate-600",
    },
    PENDING: {
      title: "Pending approval",
      text: "Your charity profile is waiting for SuperAdmin review.",
      badge: "Pending",
      className: "bg-amber-50 text-amber-700",
      iconClass: "bg-amber-100 text-amber-700",
    },
    APPROVED: {
      title: "Approved charity",
      text: "Your charity is approved and can receive donations.",
      badge: "Approved",
      className: "bg-blue-50 text-blue-700",
      iconClass: "bg-blue-100 text-blue-700",
    },
    REJECTED: {
      title: "Rejected",
      text: charity?.rejection_reason || "Your charity profile was rejected.",
      badge: "Rejected",
      className: "bg-red-50 text-red-700",
      iconClass: "bg-red-100 text-red-700",
    },
  };

  const config = styles[status] || styles.PROFILE_NOT_SUBMITTED;

  return (
    <div className={`rounded-3xl p-6 ${config.className}`}>
      <div
        className={`flex h-14 w-14 items-center justify-center rounded-2xl ${config.iconClass}`}
      >
        <ShieldCheck size={28} />
      </div>

      <div className="mt-5 flex items-center justify-between gap-4">
        <h2 className="text-xl font-bold">{config.title}</h2>
        <span className="rounded-full bg-white px-3 py-1 text-xs font-bold shadow-sm">
          {config.badge}
        </span>
      </div>

      <p className="mt-3 text-sm leading-7">{config.text}</p>

      {charity && (
        <div className="mt-5 rounded-2xl bg-white/70 p-4">
          <p className="text-xs font-bold uppercase tracking-wide opacity-70">
            Organization
          </p>
          <p className="mt-1 text-sm font-bold">
            {charity.organization_name || "N/A"}
          </p>

          <p className="mt-3 text-xs font-bold uppercase tracking-wide opacity-70">
            Registration No.
          </p>
          <p className="mt-1 text-sm font-bold">
            {charity.registration_number || "N/A"}
          </p>
        </div>
      )}
    </div>
  );
}

function InputWithIcon({ label, icon: Icon, type = "text", ...props }) {
  return (
    <div>
      <label className="mb-2 block text-sm font-bold text-slate-700">
        {label}
      </label>

      <div className="relative">
        <Icon
          size={18}
          className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
        />

        <input
          type={type}
          className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          {...props}
        />
      </div>
    </div>
  );
}

export default CharityProfilePage;
