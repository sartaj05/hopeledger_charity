import {
  AlertTriangle,
  Eye,
  FileClock,
  Loader2,
  RefreshCw,
  Search,
  ShieldCheck,
  UserCog,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";

function AuditLogsPage() {
  const [logs, setLogs] = useState([]);
  const [summary, setSummary] = useState(null);
  const [selectedLog, setSelectedLog] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [actionFilter, setActionFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState("");
  const logPage = useClientPagination(logs);

  async function fetchLogs() {
    try {
      setLoading(true);
      setError("");

      const params = new URLSearchParams();

      if (searchTerm.trim()) {
        params.append("search", searchTerm.trim());
      }

      if (severityFilter !== "ALL") {
        params.append("severity", severityFilter);
      }

      if (actionFilter !== "ALL") {
        params.append("action_type", actionFilter);
      }

      const url = params.toString()
        ? `/audit/logs/?${params.toString()}`
        : "/audit/logs/";

      const response = await axiosInstance.get(url);

      setLogs(response.data.results || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load audit logs."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [severityFilter, actionFilter]);

  async function handleSearch(event) {
    event.preventDefault();
    await fetchLogs();
  }

  async function openLogDetail(logId) {
    try {
      setDetailLoading(true);
      setError("");

      const response = await axiosInstance.get(`/audit/logs/${logId}/`);
      setSelectedLog(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load audit log detail."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading audit logs..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Audit Logs
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Track who performed admin actions, when they happened, and which records were affected.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchLogs}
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

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Logs"
          value={summary?.total_logs ?? 0}
          icon={FileClock}
        />
        <SummaryCard
          title="High Severity"
          value={summary?.high_logs ?? 0}
          icon={AlertTriangle}
        />
        <SummaryCard
          title="Critical"
          value={summary?.critical_logs ?? 0}
          icon={ShieldCheck}
        />
        <SummaryCard
          title="User Actions"
          value={summary?.user_actions ?? 0}
          icon={UserCog}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 xl:grid-cols-[1fr_auto_auto_auto]"
        >
          <div className="relative">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search actor, action, target, IP, message..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <select
            value={severityFilter}
            onChange={(event) => setSeverityFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Severity</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>

          <select
            value={actionFilter}
            onChange={(event) => setActionFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Actions</option>
            <option value="USER_BLOCKED">User Blocked</option>
            <option value="USER_UNBLOCKED">User Unblocked</option>
            <option value="CHARITY_PROFILE_APPROVED">Charity Approved</option>
            <option value="CHARITY_PROFILE_REJECTED">Charity Rejected</option>
            <option value="CAMPAIGN_APPROVED">Campaign Approved</option>
            <option value="CAMPAIGN_REJECTED">Campaign Rejected</option>
            <option value="FRAUD_ALERT_REVIEWED">Fraud Reviewed</option>
            <option value="FRAUD_ALERT_RESOLVED">Fraud Resolved</option>
          </select>

          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
          >
            <Search size={17} />
            Search
          </button>
        </form>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            Admin Activity Records
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {logs.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Action</TableHead>
                <TableHead>Actor</TableHead>
                <TableHead>Target</TableHead>
                <TableHead>Severity</TableHead>
                <TableHead>IP Address</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {logs.length === 0 ? (
                <tr>
                  <td
                    colSpan="7"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No audit logs found. Either nobody touched anything, or accountability went on vacation.
                  </td>
                </tr>
              ) : (
                logPage.paginatedItems.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="min-w-[260px]">
                        <p className="font-bold text-slate-950">
                          {formatLabel(log.action_type)}
                        </p>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                          {log.message}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[220px]">
                        <p className="font-bold text-slate-950">
                          {log.actor_email || "System / Unknown"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {log.actor_username || "No username"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[220px]">
                        <p className="font-bold text-slate-950">
                          {log.target_display || "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {log.target_model || "Target"} #{log.target_id || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <SeverityBadge severity={log.severity} />
                    </TableCell>

                    <TableCell>
                      <span className="font-mono text-xs text-slate-600">
                        {log.ip_address || "N/A"}
                      </span>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[160px]">
                        {formatDateTime(log.created_at)}
                      </div>
                    </TableCell>

                    <TableCell>
                      <button
                        type="button"
                        onClick={() => openLogDetail(log.id)}
                        disabled={detailLoading}
                        className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                      >
                        <Eye size={16} />
                        View
                      </button>
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="px-6 pb-5">
          <PaginationControls {...logPage} totalItems={logs.length} onPageChange={logPage.setPage} />
        </div>
      </section>

      <AuditLogDetailModal
        log={selectedLog}
        loading={detailLoading}
        onClose={() => setSelectedLog(null)}
      />
    </div>
  );
}

function AuditLogDetailModal({ log, loading, onClose }) {
  if (!log && !loading) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm">
      <div className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-[2rem] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Audit Detail
            </p>
            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Admin activity record
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={22} />
          </button>
        </div>

        {loading ? (
          <div className="mt-8 flex items-center justify-center gap-3 rounded-3xl bg-slate-50 p-10 text-sm font-bold text-slate-600">
            <Loader2 size={20} className="animate-spin" />
            Loading audit detail...
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            <div className="rounded-3xl border border-blue-100 bg-blue-50 p-5">
              <h3 className="text-lg font-bold text-slate-950">
                {formatLabel(log.action_type)}
              </h3>
              <p className="mt-2 text-sm leading-7 text-blue-800">
                {log.message}
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <DetailBox label="Actor Email" value={log.actor_email || "System / Unknown"} />
              <DetailBox label="Actor Username" value={log.actor_username || "N/A"} />
              <DetailBox label="Action Type" value={formatLabel(log.action_type)} />
              <DetailBox label="Severity" value={log.severity} />
              <DetailBox label="Target Model" value={log.target_model || "N/A"} />
              <DetailBox label="Target ID" value={log.target_id || "N/A"} />
              <DetailBox label="Target Display" value={log.target_display || "N/A"} />
              <DetailBox label="IP Address" value={log.ip_address || "N/A"} />
              <DetailBox label="Created At" value={formatDateTime(log.created_at)} />
              <DetailBox label="Updated At" value={formatDateTime(log.updated_at)} />
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                User Agent
              </p>
              <p className="mt-1 break-words text-sm font-medium text-slate-700">
                {log.user_agent || "N/A"}
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-slate-950 p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
                Metadata
              </p>
              <pre className="mt-3 max-h-72 overflow-auto whitespace-pre-wrap text-xs text-blue-100">
                {JSON.stringify(log.metadata || {}, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function DetailBox({ label, value }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 break-words text-sm font-bold text-slate-950">
        {value || "N/A"}
      </p>
    </div>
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

function SeverityBadge({ severity }) {
  const styles = {
    LOW: "bg-slate-100 text-slate-700",
    MEDIUM: "bg-blue-50 text-blue-700",
    HIGH: "bg-amber-50 text-amber-700",
    CRITICAL: "bg-red-50 text-red-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[severity] || "bg-slate-100 text-slate-700"
      }`}
    >
      {severity || "N/A"}
    </span>
  );
}

function formatLabel(value) {
  if (!value) return "N/A";
  return value.replaceAll("_", " ");
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default AuditLogsPage;
