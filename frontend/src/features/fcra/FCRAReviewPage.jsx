import { Check, RefreshCw, ShieldCheck, X } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function FCRAReviewPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [drafts, setDrafts] = useState({});

  async function loadRecords() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/fcra-verifications/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load FCRA verification records.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRecords();
  }, []);

  function updateDraft(id, field, value) {
    setDrafts((current) => ({
      ...current,
      [id]: { ...current[id], [field]: value },
    }));
  }

  async function review(record, action) {
    const draft = drafts[record.id] || {};
    try {
      setBusyId(record.id);
      setError("");
      await axiosInstance.post(`/donations/fcra-verifications/${record.id}/review/`, {
        action,
        document_reference: draft.document_reference || "",
        review_note: draft.review_note || "",
      });
      await loadRecords();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save the FCRA review.");
    } finally {
      setBusyId(null);
    }
  }

  if (loading && !report) return <LoadingSpinner text="Loading FCRA verification records..." />;

  const records = report?.results || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Foreign-source controls</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">FCRA donor verification</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-500">
            Review the donor declaration and any supporting document reference before a foreign-source payment order is created.
          </p>
        </div>
        <button type="button" onClick={loadRecords} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">
          <RefreshCw size={17} /> Refresh
        </button>
      </div>

      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}

      <section className="grid gap-4 md:grid-cols-4">
        <Metric label="Total" value={report?.summary?.total || 0} />
        <Metric label="Pending" value={report?.summary?.pending || 0} tone="amber" />
        <Metric label="Approved" value={report?.summary?.approved || 0} tone="green" />
        <Metric label="Rejected" value={report?.summary?.rejected || 0} tone="red" />
      </section>

      {records.length === 0 ? (
        <section className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <ShieldCheck className="mx-auto text-slate-300" size={48} />
          <h2 className="mt-4 text-xl font-bold text-slate-950">No FCRA records</h2>
          <p className="mt-2 text-sm text-slate-500">Foreign-source declarations will appear here when submitted.</p>
        </section>
      ) : (
        <section className="space-y-4">
          {records.map((record) => {
            const draft = drafts[record.id] || {};
            const pending = record.status === "PENDING";
            return (
              <article key={record.id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-col justify-between gap-3 md:flex-row md:items-start">
                  <div>
                    <p className="text-lg font-bold text-slate-950">{record.transaction_id}</p>
                    <p className="mt-1 text-sm text-slate-500">{record.charity_name || "Receiving charity"} · {record.donor_email}</p>
                  </div>
                  <Status status={record.status} />
                </div>
                <div className="mt-4 grid gap-3 md:grid-cols-3">
                  <Info label="Source country" value={record.source_country_code} />
                  <Info label="Submitted" value={new Date(record.created_at).toLocaleString("en-IN")} />
                  <Info label="Review document" value={record.document_reference || "Not recorded"} />
                </div>
                <div className="mt-4 rounded-2xl bg-slate-50 p-4 text-sm leading-6 text-slate-700">{record.donor_declaration}</div>
                {pending && (
                  <div className="mt-4 grid gap-3 md:grid-cols-2">
                    <input value={draft.document_reference || ""} onChange={(event) => updateDraft(record.id, "document_reference", event.target.value)} placeholder="Document reference (optional)" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-600" />
                    <input value={draft.review_note || ""} onChange={(event) => updateDraft(record.id, "review_note", event.target.value)} placeholder="Review note (optional)" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-600" />
                    <div className="flex flex-wrap gap-3 md:col-span-2">
                      <button type="button" disabled={busyId === record.id} onClick={() => review(record, "APPROVE")} className="inline-flex items-center gap-2 rounded-full bg-emerald-600 px-5 py-2.5 text-sm font-bold text-white disabled:bg-emerald-300"><Check size={16} /> Approve for payment</button>
                      <button type="button" disabled={busyId === record.id} onClick={() => review(record, "REJECT")} className="inline-flex items-center gap-2 rounded-full bg-red-600 px-5 py-2.5 text-sm font-bold text-white disabled:bg-red-300"><X size={16} /> Reject and block</button>
                    </div>
                  </div>
                )}
                {record.review_note && <p className="mt-4 text-sm text-slate-600"><span className="font-bold">Review note:</span> {record.review_note}</p>}
              </article>
            );
          })}
        </section>
      )}
    </div>
  );
}

function Metric({ label, value, tone = "blue" }) {
  const styles = { blue: "bg-blue-50 text-blue-700", amber: "bg-amber-50 text-amber-700", green: "bg-emerald-50 text-emerald-700", red: "bg-red-50 text-red-700" };
  return <div className={`rounded-3xl p-5 ${styles[tone]}`}><p className="text-xs font-bold uppercase tracking-wide">{label}</p><p className="mt-2 text-3xl font-black">{value}</p></div>;
}

function Info({ label, value }) {
  return <div className="rounded-2xl bg-slate-50 p-3"><p className="text-xs font-bold uppercase tracking-wide text-slate-500">{label}</p><p className="mt-1 text-sm font-bold text-slate-800">{value}</p></div>;
}

function Status({ status }) {
  const styles = { PENDING: "bg-amber-100 text-amber-800", APPROVED: "bg-emerald-100 text-emerald-800", REJECTED: "bg-red-100 text-red-800", BLOCKED: "bg-slate-200 text-slate-800" };
  return <span className={`inline-flex rounded-full px-3 py-1 text-xs font-bold ${styles[status] || styles.BLOCKED}`}>{status}</span>;
}

export default FCRAReviewPage;
