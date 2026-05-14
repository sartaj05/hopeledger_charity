import {
  ArrowRight,
  HeartHandshake,
  LockKeyhole,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import { saveAuthData } from "../../utils/authStorage";

function LoginPage() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    email: "",
    password: "",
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

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const response = await axiosInstance.post("/accounts/login/", formData);

      const { user, tokens } = response.data;

      saveAuthData({
        access: tokens.access,
        refresh: tokens.refresh,
        user,
      });

      if (user.role === "SUPERADMIN") {
        navigate("/superadmin/dashboard");
      } else if (user.role === "CHARITY") {
        navigate("/charity/dashboard");
      } else {
        navigate("/user/dashboard");
      }
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.non_field_errors?.[0] ||
        err.response?.data?.message ||
        "Login failed. Please check your email and password.";

      setError(apiError);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-white to-blue-50">
      <div className="mx-auto grid min-h-screen max-w-7xl items-center gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[0.95fr_1.05fr] lg:px-8">
        <section className="hidden lg:block">
          <Link to="/" className="mb-10 inline-flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-700 text-white shadow-sm">
              <HeartHandshake size={25} />
            </div>

            <div>
              <h1 className="text-xl font-bold text-slate-950">
                Charity Trust
              </h1>
              <p className="text-sm text-slate-500">Donation Transparency</p>
            </div>
          </Link>

          <div className="rounded-[2rem] border border-slate-200 bg-white/80 p-8 shadow-sm backdrop-blur">
            <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <ShieldCheck size={28} />
            </div>

            <h2 className="max-w-xl text-4xl font-bold tracking-tight text-slate-950">
              Welcome back to transparent giving.
            </h2>

            <p className="mt-5 max-w-xl text-base leading-8 text-slate-600">
              Login to manage donations, verified help requests, charity
              approvals, and public transparency records. Yes, the boring login
              page is finally trying to look trustworthy.
            </p>

            <div className="mt-8 grid gap-4">
              {[
                "JWT protected access",
                "Role-based dashboard routing",
                "SuperAdmin approval system",
                "Public donation ledger tracking",
              ].map((item) => (
                <div key={item} className="flex items-center gap-3">
                  <div className="flex h-7 w-7 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
                    <ShieldCheck size={15} />
                  </div>
                  <p className="text-sm font-semibold text-slate-700">
                    {item}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto w-full max-w-md">
          <div className="mb-8 text-center lg:hidden">
            <Link to="/" className="inline-flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-700 text-white shadow-sm">
                <HeartHandshake size={25} />
              </div>

              <div className="text-left">
                <h1 className="text-xl font-bold text-slate-950">
                  Charity Trust
                </h1>
                <p className="text-sm text-slate-500">
                  Donation Transparency
                </p>
              </div>
            </Link>
          </div>

          <div className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-xl shadow-slate-200/70 sm:p-8">
            <div className="mb-8">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
                Login
              </p>
              <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-950">
                Access your account
              </h2>
              <p className="mt-2 text-sm leading-6 text-slate-500">
                Use your registered email and password to continue.
              </p>
            </div>

            {error && (
              <div className="mb-5 rounded-2xl border border-red-100 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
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
                    placeholder="admin@example.com"
                    className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 pl-11 text-sm font-medium text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-2 block text-sm font-bold text-slate-700">
                  Password
                </label>

                <div className="relative">
                  <LockKeyhole
                    size={18}
                    className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                  />

                  <input
                    type="password"
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    required
                    placeholder="Enter password"
                    className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 pl-11 text-sm font-medium text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-2xl bg-emerald-700 px-4 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-emerald-300"
              >
                {loading ? "Logging in..." : "Login"}
                {!loading && <ArrowRight size={17} />}
              </button>
            </form>

            <div className="mt-6 rounded-2xl bg-slate-50 p-4 text-sm text-slate-600">
              <p>
                New to the platform?{" "}
                <Link
                  to="/register"
                  className="font-bold text-emerald-700 hover:text-emerald-800"
                >
                  Create an account
                </Link>
              </p>
            </div>

            <div className="mt-6 text-center">
              <Link
                to="/"
                className="text-sm font-semibold text-slate-500 hover:text-emerald-700"
              >
                Back to homepage
              </Link>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}

export default LoginPage;