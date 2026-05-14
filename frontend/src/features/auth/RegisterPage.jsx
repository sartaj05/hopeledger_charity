import {
  ArrowLeft,
  Building2,
  HeartHandshake,
  Mail,
  Phone,
  ShieldCheck,
  User,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import { saveAuthData } from "../../utils/authStorage";

function RegisterPage() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    username: "",
    email: "",
    phone_number: "",
    role: "NORMAL_USER",
    password: "",
    confirm_password: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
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
      return responseData.detail;
    }

    if (responseData.email) {
      return responseData.email[0];
    }

    if (responseData.username) {
      return responseData.username[0];
    }

    if (responseData.phone_number) {
      return responseData.phone_number[0];
    }

    if (responseData.password) {
      return responseData.password[0];
    }

    if (responseData.confirm_password) {
      return responseData.confirm_password[0];
    }

    if (responseData.role) {
      return responseData.role[0];
    }

    if (responseData.non_field_errors) {
      return responseData.non_field_errors[0];
    }

    return "Registration failed. Please check your details.";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await axiosInstance.post("/accounts/register/", formData);

      const { user, tokens } = response.data;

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

  return (
    <div className="min-h-screen bg-[#f8fbf7]">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-700 text-white">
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

      <main className="mx-auto grid max-w-7xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[0.9fr_1.1fr] lg:px-8 lg:py-16">
        <section className="hidden lg:flex lg:flex-col lg:justify-center">
          <Link
            to="/"
            className="mb-8 inline-flex w-fit items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-slate-600 ring-1 ring-slate-200 transition hover:text-emerald-700"
          >
            <ArrowLeft size={16} />
            Back to home
          </Link>

          <div className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm">
            <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <ShieldCheck size={28} />
            </div>

            <h2 className="max-w-md text-4xl font-bold tracking-tight text-slate-950">
              Join a trusted donation transparency platform.
            </h2>

            <p className="mt-5 max-w-lg text-base leading-8 text-slate-600">
              Create an account as a donor, requester, or charity organization.
              Verified data and traceable donations keep the platform safer.
              Strange concept, accountability. Humans should try it more often.
            </p>

            <div className="mt-8 grid gap-4">
              <div className="rounded-2xl bg-[#f8fbf7] p-5">
                <div className="flex items-start gap-3">
                  <div className="rounded-full bg-emerald-100 p-2 text-emerald-700">
                    <User size={18} />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-950">
                      Normal User
                    </h3>
                    <p className="mt-1 text-sm leading-6 text-slate-500">
                      Request help or donate to verified people and charities.
                    </p>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl bg-[#f8fbf7] p-5">
                <div className="flex items-start gap-3">
                  <div className="rounded-full bg-blue-100 p-2 text-blue-700">
                    <Building2 size={18} />
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-950">
                      Charity Organization
                    </h3>
                    <p className="mt-1 text-sm leading-6 text-slate-500">
                      Register your charity and wait for SuperAdmin approval.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <p className="mt-8 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm leading-6 text-amber-800">
              SuperAdmin accounts cannot be created from public registration.
              That would be beautifully stupid, so we wisely do not do it.
            </p>
          </div>
        </section>

        <section className="flex items-center justify-center">
          <div className="w-full max-w-2xl rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="mb-8">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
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

            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="grid gap-5 md:grid-cols-2">
                <div>
                  <label className="mb-2 block text-sm font-bold text-slate-700">
                    Username
                  </label>

                  <div className="relative">
                    <User
                      size={18}
                      className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <input
                      type="text"
                      name="username"
                      value={formData.username}
                      onChange={handleChange}
                      required
                      placeholder="Enter username"
                      className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-bold text-slate-700">
                    Phone Number
                  </label>

                  <div className="relative">
                    <Phone
                      size={18}
                      className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                    <input
                      type="text"
                      name="phone_number"
                      value={formData.phone_number}
                      onChange={handleChange}
                      placeholder="9876543210"
                      className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                    />
                  </div>
                </div>
              </div>

              <div>
                <label className="mb-2 block text-sm font-bold text-slate-700">
                  Email Address
                </label>

                <div className="relative">
                  <Mail
                    size={18}
                    className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                  />
                  <input
                    type="email"
                    name="email"
                    value={formData.email}
                    onChange={handleChange}
                    required
                    placeholder="you@example.com"
                    className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-2 block text-sm font-bold text-slate-700">
                  Account Type
                </label>

                <div className="grid gap-3 sm:grid-cols-2">
                  <label
                    className={`cursor-pointer rounded-2xl border p-4 transition ${
                      formData.role === "NORMAL_USER"
                        ? "border-emerald-600 bg-emerald-50 ring-4 ring-emerald-100"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value="NORMAL_USER"
                      checked={formData.role === "NORMAL_USER"}
                      onChange={handleChange}
                      className="sr-only"
                    />

                    <div className="flex items-start gap-3">
                      <div
                        className={`rounded-full p-2 ${
                          formData.role === "NORMAL_USER"
                            ? "bg-emerald-100 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        <User size={18} />
                      </div>

                      <div>
                        <p className="text-sm font-bold text-slate-950">
                          Normal User
                        </p>
                        <p className="mt-1 text-xs leading-5 text-slate-500">
                          Donate or create verified help requests.
                        </p>
                      </div>
                    </div>
                  </label>

                  <label
                    className={`cursor-pointer rounded-2xl border p-4 transition ${
                      formData.role === "CHARITY"
                        ? "border-emerald-600 bg-emerald-50 ring-4 ring-emerald-100"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value="CHARITY"
                      checked={formData.role === "CHARITY"}
                      onChange={handleChange}
                      className="sr-only"
                    />

                    <div className="flex items-start gap-3">
                      <div
                        className={`rounded-full p-2 ${
                          formData.role === "CHARITY"
                            ? "bg-emerald-100 text-emerald-700"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        <Building2 size={18} />
                      </div>

                      <div>
                        <p className="text-sm font-bold text-slate-950">
                          Charity
                        </p>
                        <p className="mt-1 text-xs leading-5 text-slate-500">
                          Register charity after account creation.
                        </p>
                      </div>
                    </div>
                  </label>
                </div>
              </div>

              <div className="grid gap-5 md:grid-cols-2">
                <div>
                  <label className="mb-2 block text-sm font-bold text-slate-700">
                    Password
                  </label>

                  <input
                    type="password"
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    placeholder="Minimum 8 characters"
                    className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-bold text-slate-700">
                    Confirm Password
                  </label>

                  <input
                    type="password"
                    name="confirm_password"
                    value={formData.confirm_password}
                    onChange={handleChange}
                    required
                    placeholder="Repeat password"
                    className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-emerald-700 px-5 py-4 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-emerald-300"
              >
                {loading ? "Creating account..." : "Create Account"}
                {!loading && <ArrowLeft size={17} className="rotate-180" />}
              </button>
            </form>

            <p className="mt-6 text-center text-sm text-slate-500">
              Already have an account?{" "}
              <Link to="/login" className="font-bold text-emerald-700">
                Login here
              </Link>
            </p>
          </div>
        </section>
      </main>
    </div>
  );
}

export default RegisterPage;