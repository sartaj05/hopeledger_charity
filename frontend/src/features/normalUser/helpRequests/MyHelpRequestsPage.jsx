import { useEffect, useState } from "react";
import {
  ClipboardList,
  FileUp,
  IndianRupee,
  PlusCircle,
  RefreshCw,
} from "lucide-react";
import { Link } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function MyHelpRequestsPage() {
  const [helpRequests, setHelpRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchRequests() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/help-requests/my/");
      setHelpRequests(Array.isArray(response.data) ? response.data : []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load your help requests."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchRequests();
  }, []);

  if (loading) {
    return <LoadingSpinner text="Loading your help requests..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
            My Requests
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            My Help Requests
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Track verification status, received amount, and upload documents.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={fetchRequests}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <Link
            to="/user/help-requests/create"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-emerald-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-emerald-800"
          >
            <PlusCircle size={17} />
            New Request
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {helpRequests.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <ClipboardList className="mx-auto text-slate-300" size={48} />
          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No help requests yet
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Create your first help request. The paperwork creature awaits.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {helpRequests.map((request) => {
            const progress = Math.round(Number(request.funding_percentage || 0));

            return (
              <div
                key={request.id}
                className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                      <ClipboardList size={24} />
                    </div>

                    <h2 className="text-xl font-bold text-slate-950">
                      {request.title}
                    </h2>

                    <p className="mt-1 text-sm font-medium text-slate-500">
                      {request.city}, {request.state}
                    </p>
                  </div>

                  <StatusBadge status={request.verification_status} />
                </div>

                <div className="mt-5 grid gap-3 sm:grid-cols-2">
                  <Info label="Category" value={request.category} />
                  <Info
                    label="Required"
                    value={`₹${request.required_amount}`}
                    icon={IndianRupee}
                  />
                </div>

                <div className="mt-5 rounded-2xl bg-slate-50 p-4">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-bold text-slate-500">Funding</span>
                    <span className="font-bold text-slate-950">{progress}%</span>
                  </div>

                  <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full rounded-full bg-emerald-700"
                      style={{ width: `${progress}%` }}
                    />
                  </div>

                  <div className="mt-3 flex justify-between text-xs font-bold text-slate-500">
                    <span>Received ₹{request.received_amount}</span>
                    <span>Remaining ₹{request.remaining_amount}</span>
                  </div>
                </div>

                <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                  <Link
                    to={`/user/help-requests/${request.id}/documents`}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
                  >
                    <FileUp size={17} />
                    Upload Documents
                  </Link>
                </div>
              </div>
            );
          })}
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

function StatusBadge({ status }) {
  const styles = {
    PENDING: "bg-amber-50 text-amber-700",
    VERIFIED: "bg-emerald-50 text-emerald-700",
    REJECTED: "bg-red-50 text-red-700",
    CLOSED: "bg-slate-100 text-slate-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[status] || "bg-slate-100 text-slate-700"
      }`}
    >
      {status}
    </span>
  );
}

export default MyHelpRequestsPage;