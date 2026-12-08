import { Camera, LockKeyhole, MapPin, Phone, Save, ShieldCheck, UserCircle } from "lucide-react";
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
  const [profileImageFile, setProfileImageFile] = useState(null);
  const [profileImagePreview, setProfileImagePreview] = useState("");
  const [passwordForm, setPasswordForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [passwordSaving, setPasswordSaving] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [otp, setOtp] = useState("");
  const [otpSending, setOtpSending] = useState(false);
  const [otpVerifying, setOtpVerifying] = useState(false);
  const [otpMessage, setOtpMessage] = useState("");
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
      setProfileImagePreview(response.data.profile_image || "");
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

  function updatePasswordField(event) {
    setPasswordForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  }

  function selectProfileImage(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    setProfileImageFile(file);
    setProfileImagePreview(URL.createObjectURL(file));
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
      const payload = new FormData();
      Object.entries(form).forEach(([key, value]) => payload.append(key, value));
      if (profileImageFile) {
        payload.append("profile_image", profileImageFile);
      }

      const response = await axiosInstance.patch("/accounts/profile/", payload, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setProfile(response.data);
      setProfileImageFile(null);
      setProfileImagePreview(response.data.profile_image || "");
      setMessage("Profile updated successfully.");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setSaving(false);
    }
  }

  async function requestPhoneVerification() {
    setOtpSending(true);
    setOtpMessage("");
    setError("");

    try {
      const response = await axiosInstance.post("/accounts/phone/request/", {
        phone_number: form.phone_number,
      });
      const debugSuffix = response.data.debug_code
        ? ` Development code: ${response.data.debug_code}`
        : "";
      setOtpMessage(`${response.data.message}${debugSuffix}`);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setOtpSending(false);
    }
  }

  async function verifyPhone(event) {
    event.preventDefault();
    setOtpVerifying(true);
    setOtpMessage("");
    setError("");

    try {
      await axiosInstance.post("/accounts/phone/verify/", { code: otp });
      setProfile((current) => ({ ...current, phone_verified: true }));
      setOtp("");
      setOtpMessage("Mobile number verified successfully.");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setOtpVerifying(false);
    }
  }

  async function changePassword(event) {
    event.preventDefault();
    setPasswordSaving(true);
    setPasswordMessage("");
    setError("");

    try {
      const response = await axiosInstance.post(
        "/accounts/password-change/",
        passwordForm,
      );
      setPasswordForm({ current_password: "", new_password: "", confirm_password: "" });
      setPasswordMessage(response.data.message || "Password changed successfully.");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setPasswordSaving(false);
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
          <div className="relative flex h-20 w-20 items-center justify-center overflow-hidden rounded-3xl bg-blue-50 text-blue-700">
            {profileImagePreview ? (
              <img src={profileImagePreview} alt="Profile" className="h-full w-full object-cover" />
            ) : (
              <UserCircle size={38} />
            )}
            <label className="absolute bottom-1 right-1 flex h-8 w-8 cursor-pointer items-center justify-center rounded-full bg-slate-950 text-white shadow-lg hover:bg-blue-700" title="Choose profile image">
              <Camera size={15} />
              <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={selectProfileImage} className="sr-only" />
            </label>
          </div>
          <p className="mt-3 text-xs font-medium text-slate-500">JPG, PNG, or WEBP up to 2 MB.</p>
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
            {!profile?.phone_verified && (
              <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-sm font-bold text-slate-900">
                      Verify your mobile number
                    </p>
                    <p className="mt-1 text-xs leading-5 text-slate-600">
                      We will send a six-digit code to your account email.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={requestPhoneVerification}
                    disabled={otpSending || !form.phone_number}
                    className="rounded-full bg-blue-700 px-4 py-2.5 text-xs font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                  >
                    {otpSending ? "Sending..." : "Send code"}
                  </button>
                </div>
                {otpMessage && (
                  <p className="mt-3 text-xs font-medium text-blue-800">
                    {otpMessage}
                  </p>
                )}
                <form onSubmit={verifyPhone} className="mt-4 flex gap-3">
                  <input
                    value={otp}
                    onChange={(event) => setOtp(event.target.value)}
                    inputMode="numeric"
                    pattern="[0-9]{6}"
                    maxLength={6}
                    placeholder="6-digit code"
                    aria-label="Mobile verification code"
                    className="min-w-0 flex-1 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                  />
                  <button
                    type="submit"
                    disabled={otpVerifying || otp.length !== 6}
                    className="rounded-full border border-blue-700 px-4 py-2.5 text-xs font-bold text-blue-700 hover:bg-white disabled:border-slate-300 disabled:text-slate-400"
                  >
                    {otpVerifying ? "Checking..." : "Verify"}
                  </button>
                </form>
              </div>
            )}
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

      <form
        onSubmit={changePassword}
        className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <LockKeyhole size={22} />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-950">Change password</h2>
            <p className="mt-1 text-sm text-slate-500">
              Keep your HopeLedger account protected with a fresh password.
            </p>
          </div>
        </div>
        <div className="mt-6 grid gap-5 md:grid-cols-3">
          <PasswordField label="Current password" name="current_password" value={passwordForm.current_password} onChange={updatePasswordField} required />
          <PasswordField label="New password" name="new_password" value={passwordForm.new_password} onChange={updatePasswordField} minLength={8} required />
          <PasswordField label="Confirm new password" name="confirm_password" value={passwordForm.confirm_password} onChange={updatePasswordField} minLength={8} required />
        </div>
        {passwordMessage && <p className="mt-4 text-sm font-bold text-teal-700">{passwordMessage}</p>}
        <button type="submit" disabled={passwordSaving} className="mt-6 inline-flex items-center gap-2 rounded-full border border-blue-700 px-5 py-3 text-sm font-bold text-blue-700 hover:bg-blue-50 disabled:border-slate-300 disabled:text-slate-400">
          <LockKeyhole size={17} />
          {passwordSaving ? "Updating..." : "Update password"}
        </button>
      </form>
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

function PasswordField({ label, ...props }) {
  return (
    <label className="block text-sm font-bold text-slate-700">
      {label}
      <input
        type="password"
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
