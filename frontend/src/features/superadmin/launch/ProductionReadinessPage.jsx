import { useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, ShieldAlert, XCircle } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function ProductionReadinessPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/dashboard/production-readiness/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load production readiness.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReport();
  }, []);

  if (loading && !report) return <LoadingSpinner text="Checking launch readiness..." />;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Operations</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Production launch cockpit</h1>
          <p className="mt-2 text-sm text-slate-500">Fail-closed readiness evidence for India live launch.</p>
        </div>
        <button type="button" onClick={loadReport} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50">
          <RefreshCw size={16} /> Refresh checks
        </button>
      </div>

      {error && <Notice tone="error">{error}</Notice>}
      {report && (
        <>
          <section className={`rounded-3xl border p-6 ${report.ready ? "border-teal-200 bg-teal-50" : "border-red-200 bg-red-50"}`}>
            <div className="flex items-start gap-4">
              {report.ready ? <CheckCircle2 className="text-teal-700" size={30} /> : <ShieldAlert className="text-red-700" size={30} />}
              <div>
                <h2 className="text-xl font-bold text-slate-950">{report.ready ? "Ready for configured launch" : "Launch blocked"}</h2>
                <p className="mt-1 text-sm text-slate-700">Payment mode: <strong>{report.payment_mode}</strong></p>
                {!report.ready && <p className="mt-2 text-sm font-semibold text-red-800">{report.failure_summary}</p>}
              </div>
            </div>
          </section>

          <section className="grid gap-4 md:grid-cols-2">
            {report.checks.map((check) => (
              <article key={`${check.key}-${check.detail}`} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-center justify-between gap-3">
                  <h3 className="font-bold text-slate-950">{check.label}</h3>
                  {check.status === "PASS" ? <CheckCircle2 className="text-teal-600" size={20} /> : <XCircle className="text-red-600" size={20} />}
                </div>
                <p className="mt-2 text-sm text-slate-600">{check.detail}</p>
              </article>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

function Notice({ tone, children }) {
  return <div className={`rounded-2xl border px-4 py-3 text-sm font-semibold ${tone === "error" ? "border-red-200 bg-red-50 text-red-700" : "border-teal-200 bg-teal-50 text-teal-700"}`}>{children}</div>;
}

export default ProductionReadinessPage;
