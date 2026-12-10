import { RefreshCw, ShieldCheck, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function DPDPRetentionPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [executing, setExecuting] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/accounts/admin/dpdp-retention/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load the DPDP retention report.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReport();
  }, []);

  async function executeCleanup() {
    if (!window.confirm("Run the retention cleanup for eligible transient records? Legal records will remain protected.")) return;
    try {
      setExecuting(true);
      setError("");
      setMessage("");
      const response = await axiosInstance.post("/accounts/admin/dpdp-retention/");
      setReport(response.data);
      setMessage("DPDP retention cleanup completed. Protected legal records were not removed.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to execute the DPDP retention cleanup.");
    } finally {
      setExecuting(false);
    }
  }

  if (loading && !report) return <LoadingSpinner text="Loading DPDP retention report..." />;

  const eligible = report?.eligible_for_cleanup || {};
  const protectedCounts = report?.legal_record_exceptions?.counts || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">DPDP operations</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Retention automation</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-500">Review the dry-run report before executing transient-data cleanup. The job preserves donation, payment, tax, FCRA, webhook, audit, grievance, and data-rights records.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button>
          <button type="button" onClick={executeCleanup} disabled={executing} className="inline-flex items-center gap-2 rounded-full bg-red-600 px-5 py-2.5 text-sm font-bold text-white disabled:bg-red-300"><Trash2 size={17} /> {executing ? "Running..." : "Run cleanup"}</button>
        </div>
      </div>
      {message && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">{message}</div>}
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      <section className="grid gap-4 md:grid-cols-3">
        <Metric label="Retention window" value={`${report?.retention_days || 0} days`} tone="blue" />
        <Metric label="Cleanup candidates" value={Object.values(eligible).reduce((total, value) => total + Number(value || 0), 0)} tone="amber" />
        <Metric label="Protected models" value={Object.keys(protectedCounts).length} tone="green" />
      </section>
      <section className="grid gap-5 lg:grid-cols-2">
        <article className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-950"><Trash2 size={19} className="text-amber-600" /> Eligible transient records</h2>
          <p className="mt-2 text-sm text-slate-500">Cutoff: {report?.cutoff ? new Date(report.cutoff).toLocaleString("en-IN") : "—"}</p>
          <div className="mt-5 space-y-3">{Object.entries(eligible).map(([key, value]) => <div key={key} className="flex items-center justify-between rounded-2xl bg-slate-50 px-4 py-3 text-sm"><span className="font-semibold text-slate-700">{key.replaceAll("_", " ")}</span><span className="font-black text-slate-950">{value}</span></div>)}</div>
        </article>
        <article className="rounded-3xl border border-emerald-200 bg-emerald-50 p-6 shadow-sm">
          <h2 className="flex items-center gap-2 text-xl font-bold text-emerald-950"><ShieldCheck size={19} /> Legal-record exceptions</h2>
          <p className="mt-2 text-sm leading-6 text-emerald-900">{report?.legal_record_exceptions?.message}</p>
          <div className="mt-5 space-y-3">{Object.entries(protectedCounts).map(([key, value]) => <div key={key} className="flex items-center justify-between rounded-2xl bg-white/70 px-4 py-3 text-sm"><span className="font-semibold text-emerald-900">{key.replaceAll("_", " ")}</span><span className="font-black text-emerald-950">{value}</span></div>)}</div>
        </article>
      </section>
    </div>
  );
}

function Metric({ label, value, tone }) {
  const styles = { blue: "bg-blue-50 text-blue-700", amber: "bg-amber-50 text-amber-700", green: "bg-emerald-50 text-emerald-700" };
  return <div className={`rounded-3xl p-5 ${styles[tone]}`}><p className="text-xs font-bold uppercase tracking-wide">{label}</p><p className="mt-2 text-3xl font-black">{value}</p></div>;
}

export default DPDPRetentionPage;
