import { useEffect, useState } from "react";
import { Download, FileCheck2, RefreshCw } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import ActionModal from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CharityTaxCompliancePage() {
  const [records, setRecords] = useState([]);
  const [charity, setCharity] = useState(null);
  const [target, setTarget] = useState(null);
  const [form10bd, setForm10bd] = useState("");
  const [form10be, setForm10be] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");

  async function loadRecords() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/charity/tax-compliance/");
      setRecords(response.data.results || []);
      setCharity(response.data.charity || null);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load tax compliance records.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadRecords(); }, []);

  function openFiling(record) {
    setTarget(record);
    setForm10bd(record.form_10bd_reference || "");
    setForm10be(record.form_10be_number || "");
  }

  async function saveFiling() {
    if (!target) return;
    try {
      setSaving(true);
      await axiosInstance.post(`/donations/charity/tax-compliance/${target.donation}/file/`, { form_10bd_reference: form10bd, form_10be_number: form10be });
      setTarget(null);
      await loadRecords();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save tax filing details.");
    } finally {
      setSaving(false);
    }
  }

  async function exportRecords() {
    try {
      setExporting(true);
      const response = await axiosInstance.get("/donations/charity/tax-compliance/export.csv", { responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "charity-form-10bd-10be-preparation.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to export tax records.");
    } finally {
      setExporting(false);
    }
  }

  if (loading && !records.length) return <LoadingSpinner text="Loading Form 10BD/10BE records..." />;
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Income-tax compliance</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Form 10BD / 10BE dashboard</h1><p className="mt-2 text-sm text-slate-500">Prepare donor records, record filed Form 10BD references, and issue the official Form 10BE number.</p></div><div className="flex gap-3"><button type="button" onClick={exportRecords} disabled={exporting} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700"><Download size={16} /> {exporting ? "Exporting..." : "Export CSV"}</button><button type="button" onClick={loadRecords} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={16} /> Refresh</button></div></div>{charity && <div className="rounded-2xl border border-blue-100 bg-blue-50 px-5 py-4 text-sm text-blue-800"><strong>{charity.name}</strong> · 80G eligible: <strong>{charity.is_80g_eligible ? "Yes" : "No"}</strong> · approval: <strong>{charity.tax_approval_number || "Missing"}</strong></div>}{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}<section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr>{["Financial year", "Donation", "Donor", "Amount", "Form 10BD", "Form 10BE", "Action"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{records.length ? records.map((record) => <tr key={record.id} className="align-top hover:bg-slate-50"><Cell><strong>{record.financial_year}</strong></Cell><Cell><strong>{record.donation}</strong></Cell><Cell><strong>{record.donor_name}</strong><span>{record.donor_email}</span><span>PAN: {record.donor_pan_number || "Missing"}</span></Cell><Cell>{money(record.donation_amount)}</Cell><Cell><span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">{record.form_10bd_status}</span><span>{record.form_10bd_reference || "No filing reference"}</span></Cell><Cell><span className="rounded-full bg-purple-50 px-3 py-1 text-xs font-bold text-purple-700">{record.form_10be_status}</span><span>{record.form_10be_number || "Not issued"}</span></Cell><Cell>{record.form_10bd_status === "READY" || record.form_10bd_status === "REPORTED" ? <button type="button" onClick={() => openFiling(record)} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2 text-xs font-bold text-white"><FileCheck2 size={15} /> Record filing</button> : <span className="text-xs font-bold text-amber-700">Complete missing data</span>}</Cell></tr>) : <tr><td colSpan="7" className="px-5 py-12 text-center text-sm text-slate-500">No eligible 80G donation records are ready.</td></tr>}</tbody></table></section><ActionModal open={Boolean(target)} title="Record Form 10BD / 10BE" description="Enter the references from your filed statutory records. HopeLedger does not generate or substitute the official government filing." onClose={() => setTarget(null)} tone="blue" actions={<><button type="button" onClick={() => setTarget(null)} className="rounded-full border border-slate-300 px-5 py-2.5 text-sm font-bold text-slate-700">Cancel</button><button type="button" disabled={saving || !form10bd.trim() || !form10be.trim()} onClick={saveFiling} className="rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white disabled:bg-blue-300">{saving ? "Saving..." : "Save filing"}</button></>}><div className="mt-5 space-y-4"><label className="block text-sm font-bold text-slate-700">Form 10BD filing reference<input value={form10bd} onChange={(event) => setForm10bd(event.target.value)} className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 font-medium outline-none focus:border-blue-600" /></label><label className="block text-sm font-bold text-slate-700">Official Form 10BE number<input value={form10be} onChange={(event) => setForm10be(event.target.value)} className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 font-medium outline-none focus:border-blue-600" /></label></div></ActionModal></div>;
}

function Cell({ children }) { return <td className="min-w-[140px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function money(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0)); }

export default CharityTaxCompliancePage;
