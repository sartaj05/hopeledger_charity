import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CharityKYCAlertsPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/charities/kyc-alerts/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load KYC expiry alerts.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadReport(); }, []);
  if (loading && !report) return <LoadingSpinner text="Checking KYC expiry dates..." />;
  const result = report?.results?.[0];
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Compliance reminders</p><h1 className="mt-2 text-3xl font-bold text-slate-950">KYC expiry alerts</h1><p className="mt-2 text-sm text-slate-500">Keep PAN verification, registration, 80G, and FCRA evidence current.</p></div><button type="button" onClick={loadReport} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}{result && <><section className={`rounded-3xl border p-6 ${result.alert_count ? "border-amber-200 bg-amber-50" : "border-teal-200 bg-teal-50"}`}><div className="flex items-start gap-4">{result.alert_count ? <AlertTriangle className="text-amber-700" size={28} /> : <CheckCircle2 className="text-teal-700" size={28} />}<div><h2 className="text-xl font-bold text-slate-950">{result.alert_count ? `${result.alert_count} KYC action(s) needed` : "KYC records are current"}</h2><p className="mt-1 text-sm text-slate-700">Alerts are raised up to {report.window_days} days before a validity date.</p></div></div></section><section className="grid gap-4 md:grid-cols-2">{result.documents.map((document) => <article key={document.key} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex items-start justify-between gap-3"><div><h3 className="font-bold text-slate-950">{document.label}</h3><p className="mt-1 text-sm text-slate-500">{document.valid_until ? `Valid until ${document.valid_until}` : "Date not recorded"}</p></div><Status status={document.status} /></div><p className="mt-3 text-sm text-slate-600">{document.status === "MISSING" ? "Add the current validity or review date to avoid a compliance gap." : document.status === "EXPIRED" ? "This record is expired and should be renewed before donations continue." : document.status === "DUE_SOON" ? `${document.days_remaining} day(s) remaining.` : "No action currently required."}</p></article>)}</section></>}</div>;
}

function Status({ status }) { const styles = { CURRENT: "bg-teal-50 text-teal-700", DUE_SOON: "bg-amber-50 text-amber-700", EXPIRED: "bg-red-50 text-red-700", MISSING: "bg-slate-100 text-slate-700" }; return <span className={`rounded-full px-3 py-1 text-xs font-bold ${styles[status] || styles.MISSING}`}>{status}</span>; }

export default CharityKYCAlertsPage;
