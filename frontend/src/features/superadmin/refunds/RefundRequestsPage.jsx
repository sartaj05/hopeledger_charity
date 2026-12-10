import { useEffect, useState } from "react";
import { CheckCircle2, RefreshCw, XCircle } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import { ConfirmModal, PromptModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function RefundRequestsPage() {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [target, setTarget] = useState(null);
  const [action, setAction] = useState("");
  const [decisionLoading, setDecisionLoading] = useState(false);

  async function loadRequests() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/admin/refund-requests/");
      setRequests(response.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load refund requests.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadRequests(); }, []);

  async function decide(note = "") {
    if (!target) return;
    try {
      setDecisionLoading(true);
      await axiosInstance.post(`/donations/admin/refund-requests/${target.id}/decision/`, { action, note });
      setTarget(null);
      setAction("");
      await loadRequests();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update refund request.");
    } finally {
      setDecisionLoading(false);
    }
  }

  if (loading && !requests.length) return <LoadingSpinner text="Loading refund approvals..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Risk-controlled payments</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Refund approvals</h1><p className="mt-2 text-sm text-slate-500">Review donor requests after charity review and authorize the gateway refund.</p></div><button type="button" onClick={loadRequests} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      <section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr>{["Transaction", "Donor", "Amount", "Reason", "Status", "Action"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{requests.length ? requests.map((item) => <tr key={item.id} className="align-top hover:bg-slate-50"><Cell><strong>{item.transaction_id}</strong><span>Request #{item.id}</span></Cell><Cell>{item.requester_email || "Removed donor"}</Cell><Cell>{money(item.amount)}</Cell><Cell><span className="block max-w-xs whitespace-normal">{item.reason}</span></Cell><Cell><span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">{item.status}</span>{item.failure_message && <span className="mt-2 block max-w-xs whitespace-normal text-xs text-red-700">{item.failure_message}</span>}</Cell><Cell><div className="flex flex-wrap gap-2"><button type="button" onClick={() => { setTarget(item); setAction("approve"); }} className="inline-flex items-center gap-1 rounded-full bg-teal-700 px-3 py-2 text-xs font-bold text-white hover:bg-teal-800"><CheckCircle2 size={14} /> Approve & refund</button><button type="button" onClick={() => { setTarget(item); setAction("reject"); }} className="inline-flex items-center gap-1 rounded-full border border-red-200 bg-red-50 px-3 py-2 text-xs font-bold text-red-700 hover:bg-red-100"><XCircle size={14} /> Reject</button></div></Cell></tr>) : <tr><td colSpan="6" className="px-5 py-12 text-center text-sm text-slate-500">No refund requests are waiting for admin action.</td></tr>}</tbody></table></section>
      <ConfirmModal open={Boolean(target && action === "approve")} title="Approve and process refund?" description={target ? `This will call the configured payment gateway for ${money(target.amount)} and record the result for ${target.transaction_id}.` : ""} confirmLabel={decisionLoading ? "Processing..." : "Approve & refund"} onCancel={() => setTarget(null)} onConfirm={() => decide()} tone="blue" />
      <PromptModal open={Boolean(target && action === "reject")} title="Reject refund request" description="Record a reason that will be visible in the audit trail." placeholder="Why is this refund request rejected?" submitLabel={decisionLoading ? "Saving..." : "Reject request"} onCancel={() => setTarget(null)} onSubmit={decide} />
    </div>
  );
}

function Cell({ children }) { return <td className="min-w-[140px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function money(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0)); }

export default RefundRequestsPage;
