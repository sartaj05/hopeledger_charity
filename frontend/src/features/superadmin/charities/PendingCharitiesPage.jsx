import { useEffect, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CheckCircle2,
  Loader2,
  Mail,
  Phone,
  RefreshCw,
  Search,
  ShieldCheck,
  User,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function PendingCharitiesPage() {
  const [pendingCharities, setPendingCharities] = useState([]);
  const [approvedCharities, setApprovedCharities] = useState([]);
  const [rejectedCharities, setRejectedCharities] = useState([]);
  const [summary, setSummary] = useState(null);

  const [activeTab, setActiveTab] = useState("PENDING");
  const [searchTerm, setSearchTerm] = useState("");

  const [loading, setLoading] = useState(true);
  const [actionLoadingId, setActionLoadingId] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function fetchCharityAccounts() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get(
        "/accounts/admin/charity-accounts/"
      );

      setPendingCharities(response.data.pending || []);
      setApprovedCharities(response.data.approved || []);
      setRejectedCharities(response.data.rejected || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load charity registrations."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCharityAccounts();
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
      await fetchCharityAccounts();
      setActiveTab("APPROVED");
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
      await fetchCharityAccounts();
      setActiveTab("REJECTED");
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

  function getCurrentList() {
    if (activeTab === "APPROVED") {
      return approvedCharities;
    }

    if (activeTab === "REJECTED") {
      return rejectedCharities;
    }

    return pendingCharities;
  }

  const filteredCharities = getCurrentList().filter((charity) => {
    if (!searchTerm.trim()) {
      return true;
    }

    const value = searchTerm.toLowerCase();

    return (
      charity.username?.toLowerCase().includes(value) ||
      charity.email?.toLowerCase().includes(value) ||
      charity.phone_number?.toLowerCase().includes(value) ||
      charity.charity_registration_number?.toLowerCase().includes(value)
    );
  });

  if (loading) {
    return <LoadingSpinner text="Loading charity registrations..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Charity Registrations
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Review pending charity accounts and track approved registrations.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchCharityAccounts}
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

      <div className="grid gap-5 md:grid-cols-3">
        <SummaryCard
          title="Pending"
          value={summary?.pending_count ?? pendingCharities.length}
          icon={ShieldCheck}
          tone="amber"
        />
        <SummaryCard
          title="Approved"
          value={summary?.approved_count ?? approvedCharities.length}
          icon={BadgeCheck}
          tone="blue"
        />
        <SummaryCard
          title="Rejected"
          value={summary?.rejected_count ?? rejectedCharities.length}
          icon={XCircle}
          tone="red"
        />
      </div>

      <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-3">
            <TabButton
              active={activeTab === "PENDING"}
              onClick={() => setActiveTab("PENDING")}
              label={`Pending (${pendingCharities.length})`}
            />
            <TabButton
              active={activeTab === "APPROVED"}
              onClick={() => setActiveTab("APPROVED")}
              label={`Approved (${approvedCharities.length})`}
            />
            <TabButton
              active={activeTab === "REJECTED"}
              onClick={() => setActiveTab("REJECTED")}
              label={`Rejected (${rejectedCharities.length})`}
            />
          </div>

          <div className="relative w-full lg:max-w-sm">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search username, email, registration no..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>
        </div>
      </div>

      <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            {activeTab === "PENDING" && "Pending Charity Registration List"}
            {activeTab === "APPROVED" && "Approved Charity Registration List"}
            {activeTab === "REJECTED" && "Rejected Charity Registration List"}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {filteredCharities.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Reg. No</TableHead>
                <TableHead>User</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredCharities.length === 0 ? (
                <tr>
                  <td
                    colSpan="6"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No charity records found in this list.
                  </td>
                </tr>
              ) : (
                filteredCharities.map((charity) => (
                  <tr key={charity.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="rounded-2xl bg-blue-50 px-3 py-2">
                        <p className="text-sm font-bold text-blue-700">
                          {charity.charity_registration_number || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="flex items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-slate-100 text-slate-600">
                          <Building2 size={19} />
                        </div>

                        <div>
                          <p className="font-bold text-slate-950">
                            {charity.username}
                          </p>
                          <p className="text-xs text-slate-500">
                            Charity account
                          </p>
                        </div>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="space-y-1">
                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Mail size={14} className="text-slate-400" />
                          {charity.email}
                        </p>
                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Phone size={14} className="text-slate-400" />
                          {charity.phone_number || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={charity.status} />
                    </TableCell>

                    <TableCell>{formatDate(charity.created_at)}</TableCell>

                    <TableCell>
                      {activeTab === "PENDING" ? (
                        <div className="flex min-w-[240px] gap-2">
                          <button
                            type="button"
                            onClick={() => handleReject(charity.id)}
                            disabled={actionLoadingId === charity.id}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
                          >
                            {actionLoadingId === charity.id ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <XCircle size={16} />
                            )}
                            Reject
                          </button>

                          <button
                            type="button"
                            onClick={() => handleApprove(charity.id)}
                            disabled={actionLoadingId === charity.id}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                          >
                            {actionLoadingId === charity.id ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <CheckCircle2 size={16} />
                            )}
                            Approve
                          </button>
                        </div>
                      ) : (
                        <span className="text-sm font-bold text-slate-400">
                          No action
                        </span>
                      )}
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon, tone }) {
  const styles = {
    amber: "bg-amber-50 text-amber-700",
    blue: "bg-blue-50 text-blue-700",
    red: "bg-red-50 text-red-700",
  };

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div
        className={`mb-4 flex h-12 w-12 items-center justify-center rounded-2xl ${
          styles[tone] || styles.blue
        }`}
      >
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-3xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function TabButton({ active, onClick, label }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full px-5 py-2.5 text-sm font-bold transition ${
        active
          ? "bg-blue-700 text-white"
          : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
      }`}
    >
      {label}
    </button>
  );
}

function TableHead({ children }) {
  return (
    <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
      {children}
    </th>
  );
}

function TableCell({ children }) {
  return (
    <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">
      {children}
    </td>
  );
}

function StatusBadge({ status }) {
  const styles = {
    PENDING: "bg-amber-50 text-amber-700",
    APPROVED: "bg-blue-50 text-blue-700",
    REJECTED: "bg-red-50 text-red-700",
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