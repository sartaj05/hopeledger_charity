import {
  ArrowLeft,
  Building2,
  HeartHandshake,
  Mail,
  MapPin,
  Phone,
  ShieldCheck,
  User,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import { saveAuthData } from "../../utils/authStorage";
import PublicFooter from "../../components/layout/PublicFooter";

function RegisterPage() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    username: "",
    email: "",
    phone_number: "",
    role: "NORMAL_USER",
    password: "",
    confirm_password: "",

    organization_name: "",
    organization_registration_number: "",
    organization_pan_number: "",
    ngo_darpan_id: "",
    tax_approval_number: "",
    contact_person_name: "",
    contact_email: "",
    contact_phone: "",
    address: "",
    city: "",
    state: "",
    pincode: "",
    mission: "",
    website: "",
  });

  const [charitySuccess, setCharitySuccess] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const isCharity = formData.role === "CHARITY";

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((prev) => {
      const next = {
        ...prev,
        [name]: value,
      };

      if (name === "email" && prev.contact_email === "") {
        next.contact_email = value;
      }

      if (name === "phone_number" && prev.contact_phone === "") {
        next.contact_phone = value;
      }

      if (name === "username" && prev.contact_person_name === "") {
        next.contact_person_name = value;
      }

      return next;
    });
  }

  function getFirstErrorValue(value) {
    if (Array.isArray(value)) {
      return value[0];
    }

    return value;
  }

  function getApiError(err) {
    const responseData = err.response?.data;

    if (!responseData) {
      return "Registration failed. Please check your connection.";
    }

    if (typeof responseData === "string") {
      return responseData;
    }

    if (responseData.detail) {
      return getFirstErrorValue(responseData.detail);
    }

    if (responseData.message) {
      return getFirstErrorValue(responseData.message);
    }

    const firstKey = Object.keys(responseData)[0];

    if (firstKey) {
      return getFirstErrorValue(responseData[firstKey]);
    }

    return "Registration failed. Please check your details.";
  }

  function normalizePhone(value) {
    return value.replace(/[\s()-]/g, "").replace(/^\+91/, "").replace(/^91(?=\d{10}$)/, "");
  }

  function validateContactFields() {
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
    const phonePattern = /^[6-9]\d{9}$/;
    const email = formData.email.trim();
    const phone = normalizePhone(formData.phone_number.trim());

    if (!emailPattern.test(email)) {
      return "Enter a valid email address, for example name@example.com.";
    }

    if (formData.phone_number && !phonePattern.test(phone)) {
      return "Enter a valid 10-digit Indian mobile number starting from 6 to 9.";
    }

    if (isCharity) {
      const contactPhone = normalizePhone(formData.contact_phone.trim());

      if (!phonePattern.test(contactPhone)) {
        return "Enter a valid charity contact mobile number starting from 6 to 9.";
      }
    }

    return "";
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setCharitySuccess(null);

    const contactError = validateContactFields();
    if (contactError) {
      setError(contactError);
      return;
    }

    setLoading(true);

    try {
      const payload = { ...formData };

      if (!isCharity) {
        delete payload.organization_name;
        delete payload.organization_registration_number;
        delete payload.organization_pan_number;
        delete payload.ngo_darpan_id;
        delete payload.tax_approval_number;
        delete payload.contact_person_name;
        delete payload.contact_email;
        delete payload.contact_phone;
        delete payload.address;
        delete payload.city;
        delete payload.state;
        delete payload.pincode;
        delete payload.mission;
        delete payload.website;
      }

      const response = await axiosInstance.post("/accounts/register/", payload);
      const responseData = response.data;

      if (responseData.requires_approval) {
        setCharitySuccess({
          message:
            responseData.message ||
            "Charity registration submitted successfully.",
          registrationNumber: responseData.charity_registration_number,
          status: responseData.status || "PENDING",
          email: responseData.user?.email,
          username: responseData.user?.username,
        });

        return;
      }

      const { user, tokens } = responseData;

      if (!tokens?.access || !tokens?.refresh) {
        setError("Registration completed, but login token was not received.");
        return;
      }

      saveAuthData({
        access: tokens.access,
        refresh: tokens.refresh,
        user,
      });

      if (user.role === "CHARITY") {
        navigate("/charity/dashboard");
      } else {
        navigate("/user/dashboard");
      }
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  if (charitySuccess) {
    return (
      <div className="min-h-screen bg-[#f8fbff]">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
            <Link to="/" className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white">
                <HeartHandshake size={23} />
              </div>

              <div>
                <h1 className="text-base font-bold text-slate-950 sm:text-lg">
                  Charity Trust
                </h1>
                <p className="text-xs font-medium text-slate-500">
                  Donation Transparency
                </p>
              </div>
            </Link>

            <Link
              to="/login"
              className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
            >
              Login
            </Link>
          </div>
        </header>

        <main className="flex min-h-[calc(100vh-78px)] items-center justify-center px-4 py-10">
          <div className="w-full max-w-xl rounded-[2rem] border border-slate-200 bg-white p-8 text-center shadow-sm">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
              <ShieldCheck size={32} />
            </div>

            <p className="mt-6 text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Registration Submitted
            </p>

            <h1 className="mt-3 text-3xl font-bold text-slate-950">
              Charity approval is pending
            </h1>

            <p className="mt-4 text-sm leading-7 text-slate-600">
              Your charity account and organization profile have been submitted.
              You can login only after SuperAdmin approval.
            </p>

            <div className="mt-6 rounded-2xl border border-blue-100 bg-blue-50 p-5">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                Charity Registration Number
              </p>

              <p className="mt-2 break-words text-2xl font-bold text-blue-700">
                {charitySuccess.registrationNumber || "Not generated"}
              </p>

              <p className="mt-2 text-sm font-bold text-slate-600">
                Status: {charitySuccess.status}
              </p>

              {charitySuccess.email && (
                <p className="mt-1 text-sm text-slate-500">
                  Email: {charitySuccess.email}
                </p>
              )}
            </div>

            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link
                to="/"
                className="flex-1 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                Go Home
              </Link>

              <Link
                to="/login"
                className="flex-1 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800"
              >
                Go to Login
              </Link>
            </div>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white">
              <HeartHandshake size={23} />
            </div>

            <div>
              <h1 className="text-base font-bold text-slate-950 sm:text-lg">
                Charity Trust
              </h1>
              <p className="text-xs font-medium text-slate-500">
                Donation Transparency
              </p>
            </div>
          </Link>

          <Link
            to="/login"
            className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
          >
            Login
          </Link>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[0.8fr_1.2fr] lg:px-8 lg:py-16">
        <section className="hidden lg:sticky lg:top-28 lg:flex lg:self-start lg:flex-col">
          <Link
            to="/"
            className="mb-8 inline-flex w-fit items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-slate-600 ring-1 ring-slate-200 transition hover:text-blue-700"
          >
            <ArrowLeft size={16} />
            Back to home
          </Link>

          <div className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm">
            <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
              <ShieldCheck size={28} />
            </div>

            <h2 className="max-w-md text-4xl font-bold tracking-tight text-slate-950">
              Register once. Get approved once.
            </h2>

            <p className="mt-5 max-w-lg text-base leading-8 text-slate-600">
              Charity users now submit account and organization details in one
              registration form. SuperAdmin approval activates both login and
              organization profile.
            </p>

            <p className="mt-8 rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm leading-6 text-blue-800">
              No second profile approval circus. One clean charity approval,
              because someone finally showed mercy.
            </p>
          </div>
        </section>

        <section className="flex items-center justify-center">
          <div className="w-full max-w-3xl rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="mb-8">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
                Create Account
              </p>

              <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
                Start your journey
              </h1>

              <p className="mt-3 text-sm leading-6 text-slate-500">
                Register to donate, request help, or apply as a charity
                organization.
              </p>
            </div>

            {error && (
              <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="grid gap-5 md:grid-cols-2">
                <InputWithIcon
                  label="Username"
                  icon={User}
                  type="text"
                  name="username"
                  value={formData.username}
                  onChange={handleChange}
                  required
                  placeholder="Enter username"
                />

                <InputWithIcon
                  label="Phone Number"
                  icon={Phone}
                  type="text"
                  inputMode="numeric"
                  name="phone_number"
                  value={formData.phone_number}
                  onChange={handleChange}
                  maxLength={16}
                  placeholder="10-digit phone number"
                />
              </div>

              <InputWithIcon
                label="Email Address"
                icon={Mail}
                type="email"
                name="email"
                value={formData.email}
                onChange={handleChange}
                required
                placeholder="name@domain.com"
              />

              <div>
                <label className="mb-2 block text-sm font-bold text-slate-700">
                  Account Type
                </label>

                <div className="grid gap-3 sm:grid-cols-2">
                  <RoleCard
                    role="NORMAL_USER"
                    activeRole={formData.role}
                    title="Normal User"
                    text="Donate or create verified help requests."
                    icon={User}
                    onChange={handleChange}
                  />

                  <RoleCard
                    role="CHARITY"
                    activeRole={formData.role}
                    title="Charity"
                    text="Submit account + organization for approval."
                    icon={Building2}
                    onChange={handleChange}
                  />
                </div>
              </div>

              {isCharity && (
                <div className="rounded-3xl border border-blue-100 bg-blue-50/50 p-5">
                  <div className="mb-5">
                    <h2 className="text-xl font-bold text-slate-950">
                      Charity Organization Details
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      These details will be reviewed by SuperAdmin before login
                      is approved.
                    </p>
                  </div>

                  <div className="grid gap-5 md:grid-cols-2">
                    <InputWithIcon
                      label="Organization Name"
                      icon={Building2}
                      name="organization_name"
                      value={formData.organization_name}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="Organization name"
                    />

                    <InputWithIcon
                      label="Govt/NGO Registration Number"
                      icon={ShieldCheck}
                      name="organization_registration_number"
                      value={formData.organization_registration_number}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="Government registration number"
                    />
                  </div>

                  <div className="mt-5 grid gap-5 md:grid-cols-2">
                    <InputWithIcon
                      label="Organization PAN"
                      icon={ShieldCheck}
                      name="organization_pan_number"
                      value={formData.organization_pan_number}
                      onChange={handleChange}
                      maxLength={10}
                      placeholder="ABCDE1234F"
                    />

                    <InputWithIcon
                      label="NGO Darpan ID"
                      icon={ShieldCheck}
                      name="ngo_darpan_id"
                      value={formData.ngo_darpan_id}
                      onChange={handleChange}
                      placeholder="Optional NGO Darpan ID"
                    />
                  </div>

                  <div className="mt-5">
                    <InputWithIcon
                      label="12A / 12AB / 80G Reference"
                      icon={ShieldCheck}
                      name="tax_approval_number"
                      value={formData.tax_approval_number}
                      onChange={handleChange}
                      placeholder="Optional tax approval reference"
                    />
                  </div>

                  <div className="mt-5 grid gap-5 md:grid-cols-2">
                    <InputWithIcon
                      label="Contact Person"
                      icon={User}
                      name="contact_person_name"
                      value={formData.contact_person_name}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="Contact person name"
                    />

                    <InputWithIcon
                      label="Contact Email"
                      icon={Mail}
                      type="email"
                      name="contact_email"
                      value={formData.contact_email}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="organization@domain.com"
                    />
                  </div>

                  <div className="mt-5 grid gap-5 md:grid-cols-2">
                    <InputWithIcon
                      label="Contact Phone"
                      icon={Phone}
                      name="contact_phone"
                      value={formData.contact_phone}
                      onChange={handleChange}
                      inputMode="numeric"
                      maxLength={16}
                      required={isCharity}
                      placeholder="10-digit phone number"
                    />

                    <InputWithIcon
                      label="Website"
                      icon={Building2}
                      name="website"
                      value={formData.website}
                      onChange={handleChange}
                      placeholder="https://organization-domain.org"
                    />
                  </div>

                  <div className="mt-5">
                    <label className="mb-2 block text-sm font-bold text-slate-700">
                      Address
                    </label>
                    <textarea
                      name="address"
                      value={formData.address}
                      onChange={handleChange}
                      required={isCharity}
                      rows={3}
                      placeholder="Full organization address"
                      className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                    />
                  </div>

                  <div className="mt-5 grid gap-5 md:grid-cols-3">
                    <InputWithIcon
                      label="City"
                      icon={MapPin}
                      name="city"
                      value={formData.city}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="City"
                    />

                    <InputWithIcon
                      label="State"
                      icon={MapPin}
                      name="state"
                      value={formData.state}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="State or region"
                    />

                    <InputWithIcon
                      label="Pincode"
                      icon={MapPin}
                      name="pincode"
                      value={formData.pincode}
                      onChange={handleChange}
                      required={isCharity}
                      placeholder="Postal code"
                    />
                  </div>

                  <div className="mt-5">
                    <label className="mb-2 block text-sm font-bold text-slate-700">
                      Mission / Work Description
                    </label>
                    <textarea
                      name="mission"
                      value={formData.mission}
                      onChange={handleChange}
                      required={isCharity}
                      rows={4}
                      placeholder="Explain your charity mission, work area, and who you help..."
                      className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                    />
                  </div>
                </div>
              )}

              <div className="grid gap-5 md:grid-cols-2">
                <PasswordInput
                  label="Password"
                  name="password"
                  value={formData.password}
                  onChange={handleChange}
                  placeholder="Minimum 8 characters"
                />

                <PasswordInput
                  label="Confirm Password"
                  name="confirm_password"
                  value={formData.confirm_password}
                  onChange={handleChange}
                  placeholder="Repeat password"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-4 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-blue-300"
              >
                {loading ? "Creating account..." : "Create Account"}
                {!loading && <ArrowLeft size={17} className="rotate-180" />}
              </button>
            </form>

            <p className="mt-6 text-center text-sm text-slate-500">
              Already have an account?{" "}
              <Link to="/login" className="font-bold text-blue-700">
                Login here
              </Link>
            </p>
          </div>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}

function InputWithIcon({ label, icon: Icon, ...props }) {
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
          className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          {...props}
        />
      </div>
    </div>
  );
}

function PasswordInput({ label, ...props }) {
  return (
    <div>
      <label className="mb-2 block text-sm font-bold text-slate-700">
        {label}
      </label>

      <input
        type="password"
        required
        className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
        {...props}
      />
    </div>
  );
}

function RoleCard({ role, activeRole, title, text, icon: Icon, onChange }) {
  const isActive = activeRole === role;

  return (
    <label
      className={`cursor-pointer rounded-2xl border p-4 transition ${
        isActive
          ? "border-blue-600 bg-blue-50 ring-4 ring-blue-100"
          : "border-slate-200 bg-white hover:bg-slate-50"
      }`}
    >
      <input
        type="radio"
        name="role"
        value={role}
        checked={isActive}
        onChange={onChange}
        className="sr-only"
      />

      <div className="flex items-start gap-3">
        <div
          className={`rounded-full p-2 ${
            isActive ? "bg-blue-100 text-blue-700" : "bg-slate-100 text-slate-500"
          }`}
        >
          <Icon size={18} />
        </div>

        <div>
          <p className="text-sm font-bold text-slate-950">{title}</p>
          <p className="mt-1 text-xs leading-5 text-slate-500">{text}</p>
        </div>
      </div>
    </label>
  );
}

export default RegisterPage;
