import { RefreshCw, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function FCRAStatusPage() {
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadRecords() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/fcra-verifications/");
      setRecords(response.data?.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load FCRA verification status.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRecords();
  }, []);

  if (loading && records.length === 0) return <LoadingSpinner text="Loading FCRA status..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Donation compliance</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Foreign-source donation status</h1>
          <p className="mt-2 text-sm leading-6 text-slate-500">Track charity FCRA review before a foreign-source payment can proceed.</p>
        </div>
        <button type="button" onClick={loadRecords} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button>
      </div>
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      {records.length === 0 ? (
        <section className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm"><ShieldCheck className="mx-auto text-slate-300" size={48} /><h2 className="mt-4 text-xl font-bold text-slate-950">No foreign-source donations</h2><p className="mt-2 text-sm text-slate-500">Your FCRA verification records will appear here after a foreign-source donation is submitted.</p></section>
      ) : records.map((record) => (
        <article key={record.id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex items-start justify-between gap-4"><div><p className="text-lg font-bold text-slate-950">{record.transaction_id}</p><p className="mt-1 text-sm text-slate-500">{record.charity_name || "Receiving charity"} · {record.source_country_code}</p></div><span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-700">{record.status}</span></div><p className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm leading-6 text-slate-700">{record.review_note || "Awaiting charity or authorized reviewer action."}</p></article>
      ))}
    </div>
  );
}

export default FCRAStatusPage;
