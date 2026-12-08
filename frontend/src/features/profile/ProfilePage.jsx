import { MapPin, Phone, Save, ShieldCheck, UserCircle } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

const initialForm = {
  username: "",
  phone_number: "",
  address: "",
};

function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState(initialForm);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadProfile() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/accounts/profile/");
      setProfile(response.data);
      setForm({
        username: response.data.username || "",
        phone_number: response.data.phone_number || "",
        address: response.data.address || "",
      });
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load your profile."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadProfile();
  }, []);

  function updateField(event) {
    setForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  function getApiError(err) {
    const data = err.response?.data;
    if (!data) return "Unable to save your profile.";
    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.message) return data.message;

    const firstKey = Object.keys(data)[0];
    return Array.isArray(data[firstKey]) ? data[firstKey][0] : data[firstKey];
  }

  async function saveProfile(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");

    try {
      const response = await axiosInstance.patch("/accounts/profile/", form);
      setProfile(response.data);
      setMessage("Profile updated successfully.");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <LoadingSpinner text="Loading your profile..." />;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
          Account settings
        </p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">
          Your profile
        </h1>
        <p className="mt-2 text-sm text-slate-500">
          Keep your contact details current for donation receipts and support.
        </p>
      </div>

      {message && (
        <div className="rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm font-medium text-teal-800">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[0.8fr_1.2fr]">
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <UserCircle size={30} />
          </div>
          <h2 className="mt-5 text-xl font-bold text-slate-950">
            Account identity
          </h2>
          <div className="mt-5 space-y-4 text-sm">
            <Info label="Email" value={profile?.email} />
            <Info label="Role" value={profile?.role} />
            <Info
              label="Account status"
              value={profile?.is_verified ? "Verified" : "Pending verification"}
            />
            <Info
              label="Phone status"
              value={profile?.phone_verified ? "Verified" : "Not verified"}
            />
          </div>
          <div className="mt-6 flex gap-3 rounded-2xl bg-slate-50 p-4 text-sm text-slate-600">
            <ShieldCheck className="shrink-0 text-blue-700" size={19} />
            Your email and account role are protected fields. Contact support
            if either one needs correction.
          </div>
        </section>

        <form
          onSubmit={saveProfile}
          className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
        >
          <h2 className="text-xl font-bold text-slate-950">Editable details</h2>
          <div className="mt-6 space-y-5">
            <Field
              label="Username"
              name="username"
              value={form.username}
              onChange={updateField}
              required
            />
            <Field
              label="Mobile number"
              name="phone_number"
              value={form.phone_number}
              onChange={updateField}
              placeholder="10-digit Indian mobile number"
            />
            <label className="block text-sm font-bold text-slate-700">
              Address
              <textarea
                name="address"
                value={form.address}
                onChange={updateField}
                rows={5}
                placeholder="Your current address"
                className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 font-medium outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              />
            </label>
          </div>
          <button
            type="submit"
            disabled={saving}
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
          >
            <Save size={17} />
            {saving ? "Saving..." : "Save changes"}
          </button>
        </form>
      </div>
    </div>
  );
}

function Field({ label, ...props }) {
  return (
    <label className="block text-sm font-bold text-slate-700">
      {label}
      <input
        {...props}
        className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 font-medium outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
      />
    </label>
  );
}

function Info({ label, value }) {
  return (
    <div className="flex items-start gap-3 rounded-2xl bg-slate-50 p-4">
      {label === "Mobile number" ? (
        <Phone size={17} className="mt-0.5 text-blue-700" />
      ) : (
        <MapPin size={17} className="mt-0.5 text-blue-700" />
      )}
      <div>
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
          {label}
        </p>
        <p className="mt-1 break-words font-bold text-slate-900">
          {value || "Not provided"}
        </p>
      </div>
    </div>
  );
}

export default ProfilePage;
