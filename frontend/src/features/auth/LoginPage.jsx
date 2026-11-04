import {
  ArrowLeft,
  HeartHandshake,
  LockKeyhole,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import { saveAuthData } from "../../utils/authStorage";
import PublicFooter from "../../components/layout/PublicFooter";

function LoginPage() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    login: "",
    password: "",
  });

  const [pendingCharity, setPendingCharity] = useState(null);

  const [trackingNumber, setTrackingNumber] = useState("");
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [trackingResult, setTrackingResult] = useState(null);
  const [trackingError, setTrackingError] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: value,
    }));
  }

  function getFirstErrorValue(value) {
    if (Array.isArray(value)) {
      return value[0];
    }

    return value;
  }

  function normalizeLoginError(err) {
    const responseData = err.response?.data;

    if (!responseData) {
      return {
        message: "Login failed. Please check your connection.",
        pending: null,
      };
    }

    if (typeof responseData === "string") {
      return {
        message: responseData,
        pending: null,
      };
    }

    let message =
      getFirstErrorValue(responseData.message) ||
      getFirstErrorValue(responseData.detail) ||
      "Login failed. Please check your username/email and password.";

    let status = getFirstErrorValue(responseData.status);
    let registrationNumber = getFirstErrorValue(
      responseData.charity_registration_number
    );
    let canLogin = getFirstErrorValue(responseData.can_login);

    const nonFieldError = getFirstErrorValue(responseData.non_field_errors);

    if (typeof nonFieldError === "string") {
      message = nonFieldError;
    }

    if (nonFieldError && typeof nonFieldError === "object") {
      message =
        getFirstErrorValue(nonFieldError.message) ||
        getFirstErrorValue(nonFieldError.detail) ||
        message;

      status = getFirstErrorValue(nonFieldError.status) || status;

      registrationNumber =
        getFirstErrorValue(nonFieldError.charity_registration_number) ||
        registrationNumber;

      canLogin =
        getFirstErrorValue(nonFieldError.can_login) !== undefined
          ? getFirstErrorValue(nonFieldError.can_login)
          : canLogin;
    }

    if (status === "PENDING" || registrationNumber || canLogin === false) {
      return {
        message,
        pending: {
          status: status || "PENDING",
          registrationNumber,
          canLogin: false,
        },
      };
    }

    return {
      message,
      pending: null,
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setPendingCharity(null);
    setTrackingError("");
    setTrackingResult(null);
    setLoading(true);

    try {
      const response = await axiosInstance.post("/accounts/login/", formData);

      const { user, tokens } = response.data;

      if (!tokens?.access || !tokens?.refresh) {
        setError("Login successful, but token was not received.");
        return;
      }

      saveAuthData({
        access: tokens.access,
        refresh: tokens.refresh,
        user,
      });

      if (user.role === "SUPERADMIN") {
        navigate("/superadmin/dashboard");
      } else if (user.role === "VERIFICATION_OFFICER") {
        navigate("/superadmin/dashboard");
      } else if (user.role === "CHARITY") {
        navigate("/charity/dashboard");
      } else {
        navigate("/user/dashboard");
      }
    } catch (err) {
      const parsedError = normalizeLoginError(err);

      setError(parsedError.message);
      setPendingCharity(parsedError.pending);

      if (parsedError.pending?.registrationNumber) {
        setTrackingNumber(parsedError.pending.registrationNumber);
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleTrackStatus() {
    await handleTrackStatusByNumber(trackingNumber);
  }

  async function handleTrackStatusByNumber(registrationNumber) {
    setTrackingError("");
    setTrackingResult(null);

    const cleanRegistrationNumber = registrationNumber.trim();

    if (!cleanRegistrationNumber) {
      setTrackingError("Please enter your charity registration number.");
      return;
    }

    setTrackingLoading(true);

    try {
      const response = await axiosInstance.get(
        `/accounts/charity-track/${cleanRegistrationNumber}/`
      );

      setTrackingNumber(cleanRegistrationNumber);
      setTrackingResult(response.data);
    } catch (err) {
      setTrackingError(
        err.response?.data?.message ||
          "Unable to track charity registration status."
      );
    } finally {
      setTrackingLoading(false);
    }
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
            to="/register"
            className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
          >
            Register
          </Link>
        </div>
      </header>

      <main className="mx-auto grid max-w-7xl gap-10 px-4 py-10 sm:px-6 lg:grid-cols-[0.9fr_1.1fr] lg:px-8 lg:py-16">
        <section className="hidden lg:flex lg:flex-col lg:justify-center">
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
              Secure access for verified users.
            </h2>

            <p className="mt-5 max-w-lg text-base leading-8 text-slate-600">
              Login using your username or email. Charity users can access the
              dashboard only after SuperAdmin approval.
            </p>

            <div className="mt-8 grid gap-4">
              <div className="rounded-2xl bg-[#f8fbff] p-5">
                <h3 className="text-sm font-bold text-slate-950">
                  Charity approval required
                </h3>
                <p className="mt-1 text-sm leading-6 text-slate-500">
                  If your charity is pending, use your registration number to
                  track approval status. No approval, no dashboard. Painfully
                  reasonable.
                </p>
              </div>

              <div className="rounded-2xl bg-[#f8fbff] p-5">
                <h3 className="text-sm font-bold text-slate-950">
                  SuperAdmin controlled
                </h3>
                <p className="mt-1 text-sm leading-6 text-slate-500">
                  Platform access is protected through role-based authentication
                  and approval checks.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="flex items-center justify-center">
          <div className="w-full max-w-xl rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="mb-8">
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
                Login
              </p>

              <h1 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
                Welcome back
              </h1>

              <p className="mt-3 text-sm leading-6 text-slate-500">
                Login with username or email to continue to your dashboard.
              </p>
            </div>

            {error && (
              <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                {error}
              </div>
            )}

            {pendingCharity && (
              <div className="mb-5 rounded-2xl border border-blue-100 bg-blue-50 p-5">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  Charity Approval Status
                </p>

                <p className="mt-2 text-lg font-bold text-blue-700">
                  Not approved by SuperAdmin
                </p>

                {pendingCharity.registrationNumber && (
                  <p className="mt-2 text-sm font-bold text-slate-700">
                    Registration No: {pendingCharity.registrationNumber}
                  </p>
                )}

                <p className="mt-3 text-sm leading-6 text-slate-600">
                  Your charity account is waiting for SuperAdmin approval.
                  Please check your current status using your registration
                  number.
                </p>

                {pendingCharity.registrationNumber && (
                  <button
                    type="button"
                    onClick={() =>
                      handleTrackStatusByNumber(
                        pendingCharity.registrationNumber
                      )
                    }
                    className="mt-4 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800"
                  >
                    Check Current Status
                  </button>
                )}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="mb-2 block text-sm font-bold text-slate-700">
                  Username or Email
                </label>

                <div className="relative">
                  <Mail
                    size={18}
                    className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                  />

                  <input
                    type="text"
                    name="login"
                    value={formData.login}
                    onChange={handleChange}
                    required
                    placeholder="username or email"
                    className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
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
                    className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                  />
                </div>
              </div>

              <div className="text-right">
                <Link to="/forgot-password" className="text-sm font-bold text-blue-700 hover:text-blue-800">
                  Forgot password?
                </Link>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-4 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-blue-300"
              >
                {loading ? "Logging in..." : "Login"}
                {!loading && <ArrowLeft size={17} className="rotate-180" />}
              </button>
            </form>

            <div className="mt-6 rounded-2xl border border-blue-100 bg-blue-50 p-5">
              <p className="text-sm font-bold text-slate-950">
                Track charity approval status
              </p>

              <p className="mt-1 text-sm leading-6 text-slate-600">
                Enter your charity registration number to check whether
                SuperAdmin approved your account.
              </p>

              <div className="mt-4 flex flex-col gap-3 sm:flex-row">
                <input
                  type="text"
                  value={trackingNumber}
                  onChange={(event) => setTrackingNumber(event.target.value)}
                    placeholder="Registration number"
                  className="flex-1 rounded-full border border-slate-300 bg-white px-4 py-3 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                />

                <button
                  type="button"
                  onClick={handleTrackStatus}
                  disabled={trackingLoading}
                  className="rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                >
                  {trackingLoading ? "Checking..." : "Track Status"}
                </button>
              </div>

              {trackingError && (
                <div className="mt-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                  {trackingError}
                </div>
              )}

              {trackingResult && (
                <div className="mt-4 rounded-xl border border-slate-200 bg-white px-4 py-4 text-sm">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <p className="font-bold text-slate-950">
                        {trackingResult.registration_number}
                      </p>

                      <p className="mt-1 text-slate-500">
                        {trackingResult.email}
                      </p>
                    </div>

                    <span
                      className={`w-fit rounded-full px-3 py-1 text-xs font-bold ${
                        trackingResult.can_login
                          ? "bg-green-50 text-green-700"
                          : "bg-amber-50 text-amber-700"
                      }`}
                    >
                      {trackingResult.approval_status}
                    </span>
                  </div>

                  <p className="mt-3 font-medium text-slate-700">
                    {trackingResult.message}
                  </p>

                  {trackingResult.can_login && (
                    <p className="mt-2 text-sm font-bold text-blue-700">
                      Approved. You can login now.
                    </p>
                  )}
                </div>
              )}
            </div>

            <p className="mt-6 text-center text-sm text-slate-500">
              New user?{" "}
              <Link to="/register" className="font-bold text-blue-700">
                Create account
              </Link>
            </p>
          </div>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}

export default LoginPage;
