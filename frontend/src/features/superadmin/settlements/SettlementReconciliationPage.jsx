import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw, ShieldCheck } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function SettlementReconciliationPage() {
  const [report, setReport] = useState(null);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const query = statusFilter === "ALL" ? "" : `?status=${statusFilter}`;
      const response = await axiosInstance.get(`/donations/admin/settlement-reconciliation/${query}`);
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load settlement reconciliation.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReport();
    // The filter is the intentional reload trigger for this page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  if (loading && !report) return <LoadingSpinner text="Reconciling settlement records..." />;

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Payments operations</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Settlement reconciliation</h1>
          <p className="mt-2 text-sm text-slate-500">Compare local payment, transfer, merchant, refund, and webhook evidence.</p>
        </div>
        <div className="flex gap-3">
          <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} className="rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700">
            <option value="ALL">All records</option>
            <option value="MATCHED">Matched</option>
            <option value="EXCEPTION">Exceptions</option>
          </select>
          <button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={16} /> Refresh</button>
        </div>
      </div>

      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      {report && (
        <>
          <section className="grid gap-4 md:grid-cols-4">
            <Metric title="Records" value={report.summary.records} icon={ShieldCheck} />
            <Metric title="Matched" value={report.summary.matched} icon={CheckCircle2} tone="teal" />
            <Metric title="Exceptions" value={report.summary.exceptions} icon={AlertTriangle} tone="red" />
            <Metric title="Refunded" value={report.summary.refunded} icon={RefreshCw} />
          </section>

          <div className="rounded-2xl border border-slate-200 bg-white px-5 py-4 text-sm text-slate-600 shadow-sm">
            Mode: <strong className="text-slate-950">{report.payment_mode}</strong> · Merchant settlement: <strong className="text-slate-950">{report.merchant_settlement_enabled ? "enabled" : "disabled"}</strong>
          </div>

          <section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-slate-200">
              <thead><tr>{["Donation", "Payment", "Merchant", "Transfer", "Refund", "Webhook", "Status", "Issues"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead>
              <tbody className="divide-y divide-slate-200">
                {report.results.length === 0 ? <tr><td colSpan="8" className="px-5 py-12 text-center text-sm text-slate-500">No settlement records match this filter.</td></tr> : report.results.map((row) => (
                  <tr key={row.transaction_id} className="align-top hover:bg-slate-50">
                    <Cell><strong>{row.transaction_id}</strong><span>{formatMoney(row.amount)} · {row.donation_status}</span></Cell>
                    <Cell><strong>{row.payment_id || "Missing"}</strong><span>{row.payment_status} · {row.order_id || "No order"}</span></Cell>
                    <Cell><strong>{row.merchant_name || "Direct recipient"}</strong><span>{row.merchant_account_id || "No account"} · {row.merchant_status}</span></Cell>
                    <Cell><strong>{row.transfer_count}</strong><span>{row.transfer_amount ? formatMoney(row.transfer_amount) : "Not recorded"}</span></Cell>
                    <Cell><strong>{row.refund_id || "None"}</strong></Cell>
                    <Cell><strong>{row.processed_webhook_count}/{row.webhook_count}</strong><span>processed</span></Cell>
                    <Cell><span className={`rounded-full px-3 py-1 text-xs font-bold ${row.status === "MATCHED" ? "bg-teal-50 text-teal-700" : "bg-red-50 text-red-700"}`}>{row.status}</span></Cell>
                    <Cell>{row.issues.length ? row.issues.map((issue) => <span key={issue} className="block text-xs text-red-700">{issue}</span>) : <span className="text-xs text-teal-700">No exceptions</span>}</Cell>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </div>
  );
}

function Metric({ title, value, icon: Icon, tone = "blue" }) {
  const colors = { blue: "bg-blue-50 text-blue-700", teal: "bg-teal-50 text-teal-700", red: "bg-red-50 text-red-700" };
  return <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className={`mb-3 flex h-10 w-10 items-center justify-center rounded-2xl ${colors[tone]}`}><Icon size={20} /></div><p className="text-sm font-bold text-slate-500">{title}</p><p className="mt-1 text-2xl font-bold text-slate-950">{value}</p></div>;
}

function Cell({ children }) { return <td className="min-w-[150px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function formatMoney(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0)); }

export default SettlementReconciliationPage;
