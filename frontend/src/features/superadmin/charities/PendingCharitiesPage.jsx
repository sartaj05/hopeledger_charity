import { useEffect, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CheckCircle2,
  Loader2,
  Mail,
  Phone,
  RefreshCw,
  ShieldCheck,
  User,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function PendingCharitiesPage() {
  const [charities, setCharities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoadingId, setActionLoadingId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function fetchPendingCharities() {
    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const response = await axiosInstance.get(
        "/accounts/admin/pending-charities/"
      );

      setCharities(response.data.results || []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load pending charity registrations."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchPendingCharities();
  }, []);

  async function handleApprove(userId) {
    try {
      setActionLoadingId(userId);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/accounts/admin/pending-charities/${userId}/approve/`
      );

      setSuccess("Charity account approved successfully. Charity can login now.");
      await fetchPendingCharities();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to approve charity account."
      );
    } finally {
      setActionLoadingId(null);
    }
  }

  async function handleReject(userId) {
    const confirmReject = window.confirm(
      "Are you sure you want to reject and block this charity account?"
    );

    if (!confirmReject) {
      return;
    }

    try {
      setActionLoadingId(userId);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/accounts/admin/pending-charities/${userId}/reject/`
      );

      setSuccess("Charity account rejected successfully.");
      await fetchPendingCharities();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to reject charity account."
      );
    } finally {
      setActionLoadingId(null);
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading pending charity registrations..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Pending Charity Registrations
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Approve charity accounts before they can login to the charity
            dashboard.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchPendingCharities}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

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

      {charities.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <Building2 className="mx-auto text-slate-300" size={48} />

          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No pending charity registrations
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Every pending charity account has been handled. Suspiciously tidy.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {charities.map((charity) => (
            <div
              key={charity.id}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                    <Building2 size={24} />
                  </div>

                  <h2 className="text-xl font-bold text-slate-950">
                    {charity.username}
                  </h2>

                  <p className="mt-1 text-sm font-medium text-slate-500">
                    Charity account registration
                  </p>
                </div>

                <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
                  {charity.status}
                </span>
              </div>

              <div className="mt-5 rounded-2xl border border-blue-100 bg-blue-50 p-4">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  Charity Registration Number
                </p>

                <p className="mt-1 break-words text-lg font-bold text-blue-700">
                  {charity.charity_registration_number || "N/A"}
                </p>
              </div>

              <div className="mt-5 grid gap-3 text-sm text-slate-600 sm:grid-cols-2">
                <div className="flex items-center gap-2 rounded-2xl bg-slate-50 p-4">
                  <Mail size={16} className="text-slate-400" />
                  <span className="break-all">{charity.email}</span>
                </div>

                <div className="flex items-center gap-2 rounded-2xl bg-slate-50 p-4">
                  <Phone size={16} className="text-slate-400" />
                  <span>{charity.phone_number || "N/A"}</span>
                </div>
              </div>

              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                <Info
                  icon={User}
                  label="Username"
                  value={charity.username}
                />

                <Info
                  icon={ShieldCheck}
                  label="Created At"
                  value={formatDate(charity.created_at)}
                />
              </div>

              <div className="mt-6 flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  onClick={() => handleReject(charity.id)}
                  disabled={actionLoadingId === charity.id}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-5 py-3 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
                >
                  {actionLoadingId === charity.id ? (
                    <Loader2 size={17} className="animate-spin" />
                  ) : (
                    <XCircle size={17} />
                  )}
                  Reject
                </button>

                <button
                  type="button"
                  onClick={() => handleApprove(charity.id)}
                  disabled={actionLoadingId === charity.id}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                >
                  {actionLoadingId === charity.id ? (
                    <Loader2 size={17} className="animate-spin" />
                  ) : (
                    <CheckCircle2 size={17} />
                  )}
                  Approve Login
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function Info({ icon: Icon, label, value }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-4">
      <div className="flex items-center gap-2">
        <Icon size={16} className="text-slate-400" />

        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
          {label}
        </p>
      </div>

      <p className="mt-2 break-words text-sm font-bold text-slate-900">
        {value || "N/A"}
      </p>
    </div>
  );
}

function formatDate(value) {
  if (!value) {
    return "N/A";
  }

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default PendingCharitiesPage;