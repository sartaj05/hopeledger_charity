import { useEffect, useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  Download,
  Eye,
  IndianRupee,
  Loader2,
  MapPin,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function PendingHelpRequestsPage() {
  const [helpRequests, setHelpRequests] = useState([]);
  const [selectedRequest, setSelectedRequest] = useState(null);
  const [rejectReason, setRejectReason] = useState("");
  const [loading, setLoading] = useState(true);
  const [actionLoadingId, setActionLoadingId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function fetchPendingHelpRequests() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/help-requests/admin/pending/");
      setHelpRequests(response.data || []);
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load pending help requests.";

      setError(apiError);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchPendingHelpRequests();
  }, []);

  async function fetchHelpRequestDetail(requestId) {
    try {
      setError("");

      const response = await axiosInstance.get(`/help-requests/admin/${requestId}/`);
      setSelectedRequest(response.data);
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load help request detail.";

      setError(apiError);
    }
  }

  async function handleVerify(requestId) {
    try {
      setActionLoadingId(requestId);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/help-requests/admin/${requestId}/verify/`, {
        note: "Verified from SuperAdmin dashboard.",
      });

      setSuccess("Help request verified successfully.");
      setSelectedRequest(null);
      await fetchPendingHelpRequests();
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to verify help request.";

      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  async function handleVerifyDocument(requestId, documentId) {
    try {
      setActionLoadingId(`document-${documentId}`);
      setError("");

      const response = await axiosInstance.post(
        `/help-requests/admin/${requestId}/documents/${documentId}/verify/`,
      );

      setSelectedRequest((current) => ({
        ...current,
        documents: current.documents.map((document) =>
          document.id === documentId ? response.data.document : document,
        ),
      }));
      setSuccess("Supporting document verified successfully.");
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to verify supporting document.";
      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  async function handleDownloadDocument(document) {
    try {
      setActionLoadingId(`download-${document.id}`);
      setError("");

      const response = await axiosInstance.get(document.download_url, {
        responseType: "blob",
      });
      const objectUrl = URL.createObjectURL(response.data);
      const anchor = window.document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = document.title || "supporting-document";
      anchor.click();
      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      const apiError =
        err.response?.data?.detail || "Unable to download supporting document.";
      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  async function handleReject(requestId) {
    if (!rejectReason.trim()) {
      setError("Please enter rejection reason.");
      return;
    }

    try {
      setActionLoadingId(requestId);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/help-requests/admin/${requestId}/reject/`, {
        rejection_reason: rejectReason,
      });

      setSuccess("Help request rejected successfully.");
      setRejectReason("");
      setSelectedRequest(null);
      await fetchPendingHelpRequests();
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to reject help request.";

      setError(apiError);
    } finally {
      setActionLoadingId(null);
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading pending help requests..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Help Request Verification
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Verify requests before showing them on the public website.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchPendingHelpRequests}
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
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-700">
          {success}
        </div>
      )}

      {helpRequests.length === 0 ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <ClipboardList className="mx-auto text-slate-300" size={48} />
          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No pending help requests
          </h2>
          <p className="mt-2 text-sm text-slate-500">
            Verification queue is empty. For once, no paperwork monster.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 xl:grid-cols-2">
          {helpRequests.map((request) => (
            <div
              key={request.id}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                    <ClipboardList size={24} />
                  </div>

                  <h2 className="text-xl font-bold text-slate-950">
                    {request.title}
                  </h2>

                  <p className="mt-1 text-sm font-medium text-slate-500">
                    Requested by {request.full_name}
                  </p>
                </div>

                <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
                  {request.verification_status}
                </span>
              </div>

              <div className="mt-5 grid gap-3 text-sm text-slate-600 sm:grid-cols-2">
                <div className="flex items-center gap-2">
                  <MapPin size={16} className="text-slate-400" />
                  {request.city}, {request.state}
                </div>

                <div className="flex items-center gap-2">
                  <IndianRupee size={16} className="text-slate-400" />
                  ₹{request.required_amount}
                </div>
              </div>

              <div className="mt-5 rounded-2xl bg-slate-50 p-4">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                  Category
                </p>
                <p className="mt-1 text-sm font-bold text-slate-800">
                  {request.category}
                </p>
              </div>

              <div className="mt-5 flex flex-col gap-3 sm:flex-row">
                <button
                  type="button"
                  onClick={() => fetchHelpRequestDetail(request.id)}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
                >
                  <Eye size={17} />
                  Review
                </button>

                <button
                  type="button"
                  onClick={() => handleVerify(request.id)}
                  disabled={actionLoadingId === request.id}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                >
                  {actionLoadingId === request.id ? (
                    <Loader2 size={17} className="animate-spin" />
                  ) : (
                    <CheckCircle2 size={17} />
                  )}
                  Verify
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedRequest && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 px-4">
          <div className="max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 pb-5">
              <div>
                <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
                  Help Request Review
                </p>
                <h2 className="mt-2 text-2xl font-bold text-slate-950">
                  {selectedRequest.title}
                </h2>
              </div>

              <button
                type="button"
                onClick={() => {
                  setSelectedRequest(null);
                  setRejectReason("");
                }}
                className="rounded-full p-2 text-slate-500 hover:bg-slate-100"
              >
                <XCircle size={24} />
              </button>
            </div>

            <div className="mt-6 grid gap-4 md:grid-cols-2">
              <Info label="Beneficiary Name" value={selectedRequest.full_name} />
              <Info
                label="Submitted By Relationship"
                value={selectedRequest.beneficiary_relationship}
              />
              <Info label="Phone" value={selectedRequest.phone_number} />
              <Info
                label="Location"
                value={`${selectedRequest.city}, ${selectedRequest.state} - ${selectedRequest.pincode}`}
              />
              <Info label="Category" value={selectedRequest.category} />
              <Info label="Required Amount" value={`₹${selectedRequest.required_amount}`} />
              <Info label="Received Amount" value={`₹${selectedRequest.received_amount}`} />
            </div>

            <div className="mt-5 rounded-2xl bg-slate-50 p-4">
              <p className="text-sm font-bold text-slate-950">Reason</p>
              <p className="mt-2 text-sm leading-7 text-slate-600">
                {selectedRequest.reason}
              </p>
            </div>

            <div className="mt-5 rounded-2xl bg-slate-50 p-4">
              <p className="text-sm font-bold text-slate-950">
                Uploaded Documents
              </p>

              {selectedRequest.documents?.length > 0 ? (
                <div className="mt-3 space-y-3">
                  {selectedRequest.documents.map((doc) => (
                    <div
                      key={doc.id}
                      className="flex flex-col gap-3 rounded-xl bg-white px-4 py-3 text-sm ring-1 ring-slate-200 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <button
                        type="button"
                        onClick={() => handleDownloadDocument(doc)}
                        disabled={actionLoadingId === `download-${doc.id}`}
                        className="font-bold text-blue-700 hover:text-blue-900"
                      >
                        <Download className="mr-2 inline" size={15} />
                        {doc.title} · {doc.document_type}
                      </button>
                      {doc.is_verified ? (
                        <span className="font-bold text-teal-700">Verified</span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => handleVerifyDocument(selectedRequest.id, doc.id)}
                          disabled={actionLoadingId === `document-${doc.id}`}
                          className="rounded-full bg-teal-600 px-4 py-2 text-xs font-bold text-white hover:bg-teal-700 disabled:opacity-60"
                        >
                          {actionLoadingId === `document-${doc.id}`
                            ? "Verifying..."
                            : "Verify Document"}
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="mt-2 text-sm text-slate-500">
                  No documents uploaded.
                </p>
              )}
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
                className="w-full rounded-2xl border border-slate-300 p-4 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              />
            </div>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <button
                type="button"
                onClick={() => handleReject(selectedRequest.id)}
                disabled={actionLoadingId === selectedRequest.id}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-5 py-3 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
              >
                <XCircle size={17} />
                Reject
              </button>

              <button
                type="button"
                onClick={() => handleVerify(selectedRequest.id)}
                disabled={actionLoadingId === selectedRequest.id}
                className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
              >
                <ShieldCheck size={17} />
                Verify Request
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

export default PendingHelpRequestsPage;
