import { useEffect, useState } from "react";
import { CheckCircle2, Mail, RefreshCw, RotateCcw, XCircle } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function ReceiptDeliveryPage() {
  const [report, setReport] = useState(null);
  const [filter, setFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retrying, setRetrying] = useState(null);

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const query = filter === "ALL" ? "" : `?status=${filter}`;
      const response = await axiosInstance.get(`/donations/admin/receipt-delivery/${query}`);
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load receipt delivery records.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadReport(); // Filter intentionally controls the refresh.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  async function retry(id) {
    try {
      setRetrying(id);
      await axiosInstance.post(`/donations/admin/receipt-delivery/${id}/retry/`);
      await loadReport();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to queue receipt retry.");
    } finally {
      setRetrying(null);
    }
  }

  if (loading && !report) return <LoadingSpinner text="Loading receipt delivery tracking..." />;
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Donor communications</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Receipt delivery tracking</h1><p className="mt-2 text-sm text-slate-500">Monitor SMTP delivery attempts, retry failed receipts, and investigate donor delivery alerts.</p></div><div className="flex gap-3"><select value={filter} onChange={(event) => setFilter(event.target.value)} className="rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700"><option value="ALL">All statuses</option><option value="PENDING">Pending</option><option value="SENT">Sent</option><option value="FAILED">Failed</option></select><button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}{report && <><section className="grid gap-4 md:grid-cols-4"><Metric title="Records" value={report.summary.records} icon={Mail} /><Metric title="Pending" value={report.summary.pending} icon={RefreshCw} /><Metric title="Sent" value={report.summary.sent} icon={CheckCircle2} tone="teal" /><Metric title="Failed" value={report.summary.failed} icon={XCircle} tone="red" /></section><section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr>{["Transaction", "Donor", "Receipt", "Status", "Attempts", "Last error", "Action"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{report.results.length ? report.results.map((row) => <tr key={row.id} className="align-top hover:bg-slate-50"><Cell><strong>{row.transaction_id}</strong><span>{money(row.amount)}</span></Cell><Cell>{row.donor_email || "Removed donor"}</Cell><Cell>{row.tax_receipt_number}</Cell><Cell><span className={`rounded-full px-3 py-1 text-xs font-bold ${row.delivery_status === "SENT" ? "bg-teal-50 text-teal-700" : row.delivery_status === "FAILED" ? "bg-red-50 text-red-700" : "bg-amber-50 text-amber-700"}`}>{row.delivery_status}</span></Cell><Cell>{row.delivery_attempts}</Cell><Cell><span className="block max-w-xs whitespace-normal text-xs text-red-700">{row.delivery_error || "No delivery error"}</span></Cell><Cell><button type="button" onClick={() => retry(row.id)} disabled={retrying === row.id} className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-xs font-bold text-blue-700 disabled:opacity-50"><RotateCcw size={15} /> {retrying === row.id ? "Queueing..." : "Retry"}</button></Cell></tr>) : <tr><td colSpan="7" className="px-5 py-12 text-center text-sm text-slate-500">No receipt delivery records match this filter.</td></tr>}</tbody></table></section></>}</div>;
}

function Metric({ title, value, icon: Icon, tone = "blue" }) { const colors = { blue: "bg-blue-50 text-blue-700", teal: "bg-teal-50 text-teal-700", red: "bg-red-50 text-red-700" }; return <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className={`mb-3 flex h-10 w-10 items-center justify-center rounded-2xl ${colors[tone]}`}><Icon size={20} /></div><p className="text-sm font-bold text-slate-500">{title}</p><p className="mt-1 text-2xl font-bold text-slate-950">{value}</p></div>; }
function Cell({ children }) { return <td className="min-w-[140px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function money(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0)); }

export default ReceiptDeliveryPage;
