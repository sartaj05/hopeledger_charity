import {
  AlertTriangle,
  BadgeCheck,
  CheckCircle2,
  Eye,
  Loader2,
  RefreshCw,
  Search,
  ShieldAlert,
  Siren,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import { PromptModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";

function FraudAlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [summary, setSummary] = useState(null);
  const [selectedAlert, setSelectedAlert] = useState(null);
  const alertPage = useClientPagination(alerts);

  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("OPEN");
  const [severityFilter, setSeverityFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoadingKey, setActionLoadingKey] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [resolveTarget, setResolveTarget] = useState(null);

  async function fetchAlerts() {
    try {
      setLoading(true);
      setError("");

      const params = new URLSearchParams();

      if (searchTerm.trim()) {
        params.append("search", searchTerm.trim());
      }

      if (statusFilter !== "ALL") {
        params.append("status", statusFilter);
      }

      if (severityFilter !== "ALL") {
        params.append("severity", severityFilter);
      }

      if (typeFilter !== "ALL") {
        params.append("alert_type", typeFilter);
      }

      const url = params.toString()
        ? `/fraud/alerts/?${params.toString()}`
        : "/fraud/alerts/";

      const response = await axiosInstance.get(url);

      setAlerts(response.data.results || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load fraud alerts."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchAlerts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, severityFilter, typeFilter]);

  async function handleSearch(event) {
    event.preventDefault();
    await fetchAlerts();
  }

  async function runFraudScan() {
    try {
      setActionLoadingKey("scan");
      setError("");
      setSuccess("");

      const response = await axiosInstance.post("/fraud/scan/");

      setSuccess(
        `Fraud scan completed. New alerts created: ${
          response.data.created_alerts ?? 0
        }`
      );

      await fetchAlerts();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to run fraud scan."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function openAlertDetail(alertId) {
    try {
      setDetailLoading(true);
      setError("");

      const response = await axiosInstance.get(`/fraud/alerts/${alertId}/`);
      setSelectedAlert(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load fraud alert detail."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  async function markReviewed(alertId) {
    try {
      setActionLoadingKey(`review-${alertId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/fraud/alerts/${alertId}/review/`);

      setSuccess("Alert marked as reviewed.");
      setSelectedAlert(null);
      await fetchAlerts();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to mark alert as reviewed."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function resolveAlert(alertId, note, falsePositive = false) {
    try {
      setActionLoadingKey(`resolve-${alertId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/fraud/alerts/${alertId}/resolve/`, {
        resolution_note: note,
        false_positive: falsePositive,
      });

      setSuccess(
        falsePositive
          ? "Alert marked as false positive."
          : "Alert resolved successfully."
      );

      setSelectedAlert(null);
      await fetchAlerts();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to resolve alert."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading fraud alerts..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-red-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Fraud Monitoring
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Rule-based alerts for suspicious donation activity. Not AI yet, just
            sensible paranoia with a database table.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={fetchAlerts}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            type="button"
            onClick={runFraudScan}
            disabled={actionLoadingKey === "scan"}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-red-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-red-800 disabled:bg-red-300"
          >
            {actionLoadingKey === "scan" ? (
              <Loader2 size={17} className="animate-spin" />
            ) : (
              <Siren size={17} />
            )}
            Run Scan
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-bold text-blue-700">
          {success}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Open Alerts"
          value={summary?.open_alerts ?? 0}
          icon={ShieldAlert}
          tone="red"
        />
        <SummaryCard
          title="High Risk"
          value={summary?.high_alerts ?? 0}
          icon={AlertTriangle}
          tone="amber"
        />
        <SummaryCard
          title="Reviewed"
          value={summary?.reviewed_alerts ?? 0}
          icon={Eye}
          tone="blue"
        />
        <SummaryCard
          title="Resolved"
          value={summary?.resolved_alerts ?? 0}
          icon={CheckCircle2}
          tone="green"
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 xl:grid-cols-[1fr_auto_auto_auto_auto]"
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
              placeholder="Search transaction, email, title..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-red-600 focus:ring-4 focus:ring-red-100"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-red-600 focus:ring-4 focus:ring-red-100"
          >
            <option value="ALL">All Status</option>
            <option value="OPEN">Open</option>
            <option value="REVIEWED">Reviewed</option>
            <option value="RESOLVED">Resolved</option>
            <option value="FALSE_POSITIVE">False Positive</option>
          </select>

          <select
            value={severityFilter}
            onChange={(event) => setSeverityFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-red-600 focus:ring-4 focus:ring-red-100"
          >
            <option value="ALL">All Severity</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="CRITICAL">Critical</option>
          </select>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-red-600 focus:ring-4 focus:ring-red-100"
          >
            <option value="ALL">All Types</option>
            <option value="LARGE_DONATION">Large Donation</option>
            <option value="FREQUENT_DONATIONS">Frequent Donations</option>
            <option value="REPEATED_RECEIVER">Repeated Receiver</option>
            <option value="ANONYMOUS_HIGH_VALUE">Anonymous High Value</option>
            <option value="BLOCKED_USER_ACTIVITY">Blocked User Activity</option>
            <option value="DUPLICATE_DONATION">Duplicate Donation</option>
            <option value="UNUSUAL_REFUND">Unusual Refund</option>
            <option value="FOREIGN_SOURCE_ANOMALY">Foreign Source Anomaly</option>
            <option value="UNVERIFIED_ACCOUNT_ACTIVITY">Unverified Account Activity</option>
          </select>

          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-red-700 px-6 py-3 text-sm font-bold text-white hover:bg-red-800"
          >
            <Search size={17} />
            Search
          </button>
        </form>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">Fraud Alerts</h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {alerts.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Alert</TableHead>
                <TableHead>User</TableHead>
                <TableHead>Transaction</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Severity</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Risk</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {alerts.length === 0 ? (
                <tr>
                  <td
                    colSpan="8"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No fraud alerts found. Either everything is peaceful, or the
                    fraud goblin is taking a tea break.
                  </td>
                </tr>
              ) : (
                alertPage.paginatedItems.map((alert) => (
                  <tr key={alert.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="min-w-[260px]">
                        <p className="font-bold text-slate-950">
                          {alert.title}
                        </p>
                        <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                          {alert.description}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[220px]">
                        <p className="font-bold text-slate-950">
                          {alert.user_email || "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {alert.username || "Unknown user"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[210px]">
                        <p className="font-bold text-slate-950">
                          {alert.transaction_id || "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          ₹{alert.donation_amount || "0.00"} ·{" "}
                          {alert.receiver_name || "Receiver"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <TypeBadge type={alert.alert_type} />
                    </TableCell>

                    <TableCell>
                      <SeverityBadge severity={alert.severity} />
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={alert.status} />
                    </TableCell>

                    <TableCell>
                      <RiskBar score={alert.risk_score} />
                    </TableCell>

                    <TableCell>
                      <button
                        type="button"
                        onClick={() => openAlertDetail(alert.id)}
                        disabled={detailLoading}
                        className="inline-flex min-w-[110px] items-center justify-center gap-2 rounded-full bg-slate-950 px-4 py-2.5 text-sm font-bold text-white hover:bg-slate-800 disabled:bg-slate-400"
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
          <PaginationControls {...alertPage} totalItems={alerts.length} onPageChange={alertPage.setPage} />
        </div>
      </section>

      <FraudAlertDetailModal
        alert={selectedAlert}
        loading={detailLoading}
        actionLoadingKey={actionLoadingKey}
        onClose={() => setSelectedAlert(null)}
        onReview={markReviewed}
        onResolveRequest={setResolveTarget}
      />

      <PromptModal
        open={Boolean(resolveTarget)}
        title={resolveTarget?.falsePositive ? "Mark as false positive" : "Resolve fraud alert"}
        description={
          resolveTarget?.falsePositive
            ? "Explain why this alert is not suspicious."
            : "Add a note describing how this alert was resolved."
        }
        placeholder={resolveTarget?.falsePositive ? "Enter false-positive reason..." : "Enter resolution note..."}
        submitLabel={resolveTarget?.falsePositive ? "Mark False Positive" : "Resolve Alert"}
        onCancel={() => setResolveTarget(null)}
        onSubmit={(note) => {
          const target = resolveTarget;
          setResolveTarget(null);
          resolveAlert(target.id, note, target.falsePositive);
        }}
      />
    </div>
  );
}

function FraudAlertDetailModal({
  alert,
  loading,
  actionLoadingKey,
  onClose,
  onReview,
  onResolveRequest,
}) {
  if (!alert && !loading) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm">
      <div className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-[2rem] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-red-700">
              Fraud Alert Detail
            </p>
            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Review suspicious activity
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
            Loading alert detail...
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            <div className="rounded-3xl border border-red-100 bg-red-50 p-5">
              <h3 className="text-lg font-bold text-slate-950">
                {alert.title}
              </h3>
              <p className="mt-2 text-sm leading-7 text-red-800">
                {alert.description}
              </p>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <DetailBox label="Alert Type" value={formatLabel(alert.alert_type)} />
              <DetailBox label="Severity" value={alert.severity} />
              <DetailBox label="Status" value={alert.status} />
              <DetailBox label="Risk Score" value={`${alert.risk_score}/100`} />
              <DetailBox label="Risk Band" value={alert.risk_band || formatRiskBand(alert.risk_score)} />
              <DetailBox label="User Email" value={alert.user_email || "N/A"} />
              <DetailBox
                label="Transaction ID"
                value={alert.transaction_id || "N/A"}
              />
              <DetailBox
                label="Donation Type"
                value={alert.donation_type || "N/A"}
              />
              <DetailBox
                label="Donation Amount"
                value={`₹${alert.donation_amount || "0.00"}`}
              />
              <DetailBox
                label="Receiver"
                value={alert.receiver_name || "N/A"}
              />
              <DetailBox label="Created" value={formatDateTime(alert.created_at)} />
            </div>

            {alert.resolution_note && (
              <DetailBox label="Resolution Note" value={alert.resolution_note} />
            )}

            <div className="flex flex-col gap-3 sm:flex-row">
              {alert.status === "OPEN" && (
                <button
                  type="button"
                  onClick={() => onReview(alert.id)}
                  disabled={Boolean(actionLoadingKey)}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-5 py-3 text-sm font-bold text-blue-700 hover:bg-blue-100 disabled:opacity-60"
                >
                  {actionLoadingKey === `review-${alert.id}` ? (
                    <Loader2 size={17} className="animate-spin" />
                  ) : (
                    <Eye size={17} />
                  )}
                  Mark Reviewed
                </button>
              )}

              {!["RESOLVED", "FALSE_POSITIVE"].includes(alert.status) && (
                <>
                  <button
                    type="button"
                    onClick={() => onResolveRequest({ id: alert.id, falsePositive: false })}
                    disabled={Boolean(actionLoadingKey)}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-green-700 px-5 py-3 text-sm font-bold text-white hover:bg-green-800 disabled:bg-green-300"
                  >
                    {actionLoadingKey === `resolve-${alert.id}` ? (
                      <Loader2 size={17} className="animate-spin" />
                    ) : (
                      <CheckCircle2 size={17} />
                    )}
                    Resolve
                  </button>

                  <button
                    type="button"
                    onClick={() => onResolveRequest({ id: alert.id, falsePositive: true })}
                    disabled={Boolean(actionLoadingKey)}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                  >
                    <BadgeCheck size={17} />
                    False Positive
                  </button>
                </>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon, tone }) {
  const styles = {
    red: "bg-red-50 text-red-700",
    amber: "bg-amber-50 text-amber-700",
    blue: "bg-blue-50 text-blue-700",
    green: "bg-green-50 text-green-700",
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

function TypeBadge({ type }) {
  return (
    <span className="rounded-full bg-red-50 px-3 py-1 text-xs font-bold text-red-700">
      {formatLabel(type)}
    </span>
  );
}

function SeverityBadge({ severity }) {
  const styles = {
    LOW: "bg-slate-100 text-slate-700",
    MEDIUM: "bg-amber-50 text-amber-700",
    HIGH: "bg-red-50 text-red-700",
    CRITICAL: "bg-red-700 text-white",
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

function StatusBadge({ status }) {
  const styles = {
    OPEN: "bg-red-50 text-red-700",
    REVIEWED: "bg-blue-50 text-blue-700",
    RESOLVED: "bg-green-50 text-green-700",
    FALSE_POSITIVE: "bg-slate-100 text-slate-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[status] || "bg-slate-100 text-slate-700"
      }`}
    >
      {formatLabel(status)}
    </span>
  );
}

function RiskBar({ score }) {
  const value = Number(score || 0);

  return (
    <div className="min-w-[120px]">
      <div className="flex items-center justify-between text-xs font-bold text-slate-500">
        <span>{value}</span>
        <span>/100</span>
      </div>

      <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200">
        <div
          className={`h-full rounded-full ${
            value >= 80
              ? "bg-red-700"
              : value >= 60
              ? "bg-amber-500"
              : "bg-blue-600"
          }`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
    </div>
  );
}

function formatLabel(value) {
  if (!value) return "N/A";
  return value.replaceAll("_", " ");
}

function formatRiskBand(score) {
  const value = Number(score || 0);
  if (value >= 80) return "CRITICAL";
  if (value >= 60) return "HIGH";
  if (value >= 30) return "MEDIUM";
  return "LOW";
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default FraudAlertsPage;
