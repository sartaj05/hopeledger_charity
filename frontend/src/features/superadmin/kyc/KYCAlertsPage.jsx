import { useEffect, useState } from "react";
import { CalendarClock, RefreshCw, Save, ShieldAlert } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import ActionModal from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

// The compact read-only view remains available for future role-specific reuse.
// eslint-disable-next-line no-unused-vars
function KYCAlertsPage() {
  const [report, setReport] = useState(null);
  const [target, setTarget] = useState(null);
  const [dates, setDates] = useState({});
  const [loading, setLoading] = useState(true);
  // eslint-disable-next-line no-unused-vars
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/charities/kyc-alerts/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load charity KYC alerts.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadReport(); }, []);

  function editDates(item) {
    const next = {};
    item.documents.forEach((document) => { next[document.key] = document.valid_until || ""; });
    setDates(next);
    setTarget(item);
  }

  // eslint-disable-next-line no-unused-vars
  async function saveDates() {
    if (!target) return;
    try {
      setSaving(true);
      await axiosInstance.patch(`/charities/admin/${target.charity_id}/kyc-expiry/`, dates);
      setTarget(null);
      await loadReport();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save KYC dates.");
    } finally {
      setSaving(false);
    }
  }

  if (loading && !report) return <LoadingSpinner text="Loading charity KYC alerts..." />;
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">SuperAdmin controls</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Charity KYC expiry alerts</h1><p className="mt-2 text-sm text-slate-500">Review missing or expiring evidence and maintain internal validity dates.</p></div><button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}{report && <><section className="grid gap-4 md:grid-cols-4"><Metric title="Charities" value={report.summary.charities} /><Metric title="With alerts" value={report.summary.charities_with_alerts} tone="amber" /><Metric title="Expired" value={report.summary.expired} tone="red" /><Metric title="Missing" value={report.summary.missing} tone="slate" /></section><section className="space-y-4">{report.results.map((item) => <article key={item.charity_id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-start"><div><p className="text-lg font-bold text-slate-950">{item.charity_name}</p><p className="mt-1 text-sm text-slate-500">{item.alert_count ? `${item.alert_count} alert(s)` : "No alerts"}</p></div><button type="button" onClick={() => editDates(item)} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white"><CalendarClock size={16} /> Edit dates</button></div><div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">{item.documents.map((document) => <div key={document.key} className="rounded-2xl bg-slate-50 p-4"><div className="flex items-center justify-between gap-2"><p className="text-sm font-bold text-slate-800">{document.label}</p><Status status={document.status} /></div><p className="mt-2 text-xs text-slate-500">{document.valid_until || "Not recorded"}</p></div>)}</div></article>)}</section></>}</div>;
}

function Metric({ title, value, tone = "blue" }) { const styles = { blue: "bg-blue-50 text-blue-700", amber: "bg-amber-50 text-amber-700", red: "bg-red-50 text-red-700", slate: "bg-slate-100 text-slate-700" }; return <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className={`mb-3 flex h-10 w-10 items-center justify-center rounded-2xl ${styles[tone]}`}><ShieldAlert size={20} /></div><p className="text-sm font-bold text-slate-500">{title}</p><p className="mt-1 text-2xl font-bold text-slate-950">{value}</p></div>; }
function Status({ status }) { const styles = { CURRENT: "bg-teal-50 text-teal-700", DUE_SOON: "bg-amber-50 text-amber-700", EXPIRED: "bg-red-50 text-red-700", MISSING: "bg-slate-200 text-slate-700" }; return <span className={`rounded-full px-2 py-1 text-[10px] font-bold ${styles[status] || styles.MISSING}`}>{status}</span>; }

function DateField({ label, field, dates, setDates }) { return <label className="block text-sm font-bold text-slate-700">{label}<input type="date" value={dates[field] || ""} onChange={(event) => setDates((current) => ({ ...current, [field]: event.target.value }))} className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 font-medium outline-none focus:border-blue-600" /></label>; }

export default function KYCAlertsPageWithModal() {
  return <KYCAlertsPageWithEditor />;
}

function KYCAlertsPageWithEditor() {
  const [target, setTarget] = useState(null);
  const [dates, setDates] = useState({});
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  async function loadReport() { try { setLoading(true); const response = await axiosInstance.get("/charities/kyc-alerts/"); setReport(response.data); } catch (err) { setError(err.response?.data?.detail || "Unable to load charity KYC alerts."); } finally { setLoading(false); } }
  useEffect(() => { loadReport(); }, []);
  function editDates(item) { const next = {}; item.documents.forEach((document) => { next[document.key] = document.valid_until || ""; }); setDates(next); setTarget(item); }
  async function saveDates() { if (!target) return; try { setSaving(true); await axiosInstance.patch(`/charities/admin/${target.charity_id}/kyc-expiry/`, dates); setTarget(null); await loadReport(); } catch (err) { setError(err.response?.data?.detail || "Unable to save KYC dates."); } finally { setSaving(false); } }
  if (loading && !report) return <LoadingSpinner text="Loading charity KYC alerts..." />;
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">SuperAdmin controls</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Charity KYC expiry alerts</h1><p className="mt-2 text-sm text-slate-500">Review missing or expiring evidence and maintain internal validity dates.</p></div><button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}{report && <><section className="grid gap-4 md:grid-cols-4"><Metric title="Charities" value={report.summary.charities} /><Metric title="With alerts" value={report.summary.charities_with_alerts} tone="amber" /><Metric title="Expired" value={report.summary.expired} tone="red" /><Metric title="Missing" value={report.summary.missing} tone="slate" /></section><section className="space-y-4">{report.results.map((item) => <article key={item.charity_id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-start"><div><p className="text-lg font-bold text-slate-950">{item.charity_name}</p><p className="mt-1 text-sm text-slate-500">{item.alert_count ? `${item.alert_count} alert(s)` : "No alerts"}</p></div><button type="button" onClick={() => editDates(item)} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white"><CalendarClock size={16} /> Edit dates</button></div><div className="mt-4 grid gap-3 md:grid-cols-2 xl:grid-cols-4">{item.documents.map((document) => <div key={document.key} className="rounded-2xl bg-slate-50 p-4"><div className="flex items-center justify-between gap-2"><p className="text-sm font-bold text-slate-800">{document.label}</p><Status status={document.status} /></div><p className="mt-2 text-xs text-slate-500">{document.valid_until || "Not recorded"}</p></div>)}</div></article>)}</section></>}{target && <ActionModal open title={`Edit KYC dates · ${target.charity_name}`} description="PAN uses an internal review date because PAN itself does not expire." onClose={() => setTarget(null)} tone="blue" actions={<><button type="button" onClick={() => setTarget(null)} className="rounded-full border border-slate-300 px-5 py-2.5 text-sm font-bold text-slate-700">Cancel</button><button type="button" onClick={saveDates} disabled={saving} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white disabled:bg-blue-300"><Save size={15} /> {saving ? "Saving..." : "Save dates"}</button></>}><div className="mt-5 grid gap-4 sm:grid-cols-2"><DateField label="PAN verification review" field="pan_verification_due_at" dates={dates} setDates={setDates} /><DateField label="Registration valid until" field="registration_valid_until" dates={dates} setDates={setDates} /><DateField label="80G valid until" field="tax_approval_valid_until" dates={dates} setDates={setDates} /><DateField label="FCRA valid until" field="fcra_valid_until" dates={dates} setDates={setDates} /></div></ActionModal>}</div>;
}
