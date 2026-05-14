import { useEffect, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CheckCircle2,
  Eye,
  Loader2,
  MapPin,
  Phone,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function PendingCharitiesPage() {
  const [charities, setCharities] = useState([]);
  const [selectedCharity, setSelectedCharity] = useState(null);
  const [rejectReason, setRejectReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [actionLoadingId, setActionLoadingId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function fetchPendingCharities() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/charities/admin/pending/");
      setCharities(response.data || []);
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load pending charities.";

      setError(apiError);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchPendingCharities();
  }, []);

  async function handleApprove(charityId) {
    try {
      setActionLoadingId(charityId);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/charities/admin/${charityId}/approve/`, {
        note: "Approved from SuperAdmin dashboard.",
      });

      setSuccess("Charity approved successfully.");
      setSelectedCharity(null);
      await fetchPendingCharities();
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to approve charity.";

      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  async function handleReject(charityId) {
    if (!rejectReason.trim()) {
      setError("Please enter rejection reason.");
      return;
    }

    try {
      setActionLoadingId(charityId);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/charities/admin/${charityId}/reject/`, {
        rejection_reason: rejectReason,
      });

      setSuccess("Charity rejected successfully.");
      setRejectReason("");
      setSelectedCharity(null);
      await fetchPendingCharities();
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to reject charity.";

      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading pending charities..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
            SuperAdmin
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Pending Charity Approvals
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Review charity registrations before they can receive donations.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchPendingCharities}
          className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
          {success}
        </div>
      )}

      {charities.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <Building2 className="mx-auto text-slate-300" size={48} />
          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No pending charities
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Charity approval queue is empty. A rare administrative miracle.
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
                    {charity.organization_name}
                  </h2>

                  <p className="mt-1 text-sm font-medium text-slate-500">
                    Reg. No: {charity.registration_number}
                  </p>
                </div>

                <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
                  {charity.verification_status}
                </span>
              </div>

              <div className="mt-5 grid gap-3 text-sm text-slate-600 sm:grid-cols-2">
                <div className="flex items-center gap-2">
                  <MapPin size={16} className="text-slate-400" />
                  {charity.city}, {charity.state}
                </div>

                <div className="flex items-center gap-2">
                  <Phone size={16} className="text-slate-400" />
                  {charity.contact_phone}
                </div>
              </div>

              <div className="mt-5 rounded-2xl bg-slate-50 p-4">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  Contact Person
                </p>
                <p className="mt-1 text-sm font-bold text-slate-800">
                  {charity.contact_person_name}
                </p>
                <p className="mt-1 text-sm text-slate-500">
                  {charity.contact_email}
                </p>
              </div>

              <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  onClick={() => setSelectedCharity(charity)}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
                >
                  <Eye size={17} />
                  Review
                </button>

                <button
                  type="button"
                  onClick={() => handleApprove(charity.id)}
                  disabled={actionLoadingId === charity.id}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-emerald-700 px-5 py-3 text-sm font-bold text-white hover:bg-emerald-800 disabled:bg-emerald-300"
                >
                  {actionLoadingId === charity.id ? (
                    <Loader2 size={17} className="animate-spin" />
                  ) : (
                    <CheckCircle2 size={17} />
                  )}
                  Approve
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedCharity && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 px-4">
          <div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-5">
              <div>
                <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-600">
                  Charity Review
                </p>
                <h2 className="mt-2 text-2xl font-bold text-slate-950">
                  {selectedCharity.organization_name}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => {
                  setSelectedCharity(null);
                  setRejectReason("");
                }}
                className="rounded-full p-2 text-slate-500 hover:bg-slate-100"
              >
                <XCircle size={24} />
              </button>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-2">
              <Info label="Registration No." value={selectedCharity.registration_number} />
              <Info label="Contact Person" value={selectedCharity.contact_person_name} />
              <Info label="Email" value={selectedCharity.contact_email} />
              <Info label="Phone" value={selectedCharity.contact_phone} />
              <Info
                label="Location"
                value={`${selectedCharity.city}, ${selectedCharity.state} - ${selectedCharity.pincode || ""}`}
              />
              <Info label="Created At" value={selectedCharity.created_at} />
            </div>

            <div className="mt-5 rounded-2xl bg-slate-50 p-4">
              <p className="text-sm font-bold text-slate-950">Address</p>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                {selectedCharity.address || "Not available in list API."}
              </p>
            </div>

            <div className="mt-5 rounded-2xl bg-slate-50 p-4">
              <p className="text-sm font-bold text-slate-950">Mission</p>
              <p className="mt-2 text-sm leading-6 text-slate-600">
                {selectedCharity.mission || "Open detail API later for full mission."}
              </p>
            </div>

            <div className="mt-6">
              <label className="mb-2 block text-sm font-bold text-slate-700">
                Rejection Reason
              </label>
              <textarea
                value={rejectReason}
                onChange={(event) => setRejectReason(event.target.value)}
                rows={4}
                placeholder="Write reason before rejecting..."
                className="w-full rounded-2xl border border-slate-300 p-4 text-sm outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
              />
            </div>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <button
                type="button"
                onClick={() => handleReject(selectedCharity.id)}
                disabled={actionLoadingId === selectedCharity.id}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-5 py-3 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
              >
                <XCircle size={17} />
                Reject
              </button>

              <button
                type="button"
                onClick={() => handleApprove(selectedCharity.id)}
                disabled={actionLoadingId === selectedCharity.id}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-emerald-700 px-5 py-3 text-sm font-bold text-white hover:bg-emerald-800 disabled:bg-emerald-300"
              >
                <BadgeCheck size={17} />
                Approve Charity
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Info({ label, value }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 break-words text-sm font-bold text-slate-900">
        {value || "N/A"}
      </p>
    </div>
  );
}

export default PendingCharitiesPage;