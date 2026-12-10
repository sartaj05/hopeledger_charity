import { useEffect, useState } from "react";
import { ArrowDownToLine, Banknote, CircleDollarSign, RefreshCw, WalletCards } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CharityPayoutLedgerPage() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadLedger() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/charity/payout-ledger/");
      setReport(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load payout ledger.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLedger();
  }, []);

  if (loading && !report) return <LoadingSpinner text="Loading payout ledger..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Charity settlement</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Payout ledger</h1><p className="mt-2 text-sm text-slate-500">A clear trail from donor payment to merchant settlement, fees, and refunds.</p></div>
        <button type="button" onClick={loadLedger} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={17} /> Refresh</button>
      </div>
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      {report && <>
        <section className="rounded-3xl border border-blue-100 bg-blue-50 p-5"><p className="text-sm font-bold text-blue-800">{report.charity.name}</p><p className="mt-1 text-sm text-blue-700">Merchant account: <strong>{report.charity.merchant_account_id || "Not onboarded"}</strong> · status: <strong>{report.charity.merchant_status}</strong></p></section>
        <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <Metric title="Gross received" value={money(report.summary.gross_amount)} icon={CircleDollarSign} />
          <Metric title="Fees" value={money(report.summary.fees)} icon={Banknote} />
          <Metric title="Refunds" value={money(report.summary.refunds)} icon={RefreshCw} />
          <Metric title="Settled" value={money(report.summary.settled_amount)} icon={WalletCards} />
          <Metric title="Pending" value={money(report.summary.pending_amount)} icon={ArrowDownToLine} />
        </section>
        <section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr>{["Transaction", "Purpose", "Gross", "Fees", "Refund", "Transfer", "Settlement"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{report.results.length ? report.results.map((row) => <tr key={row.transaction_id} className="hover:bg-slate-50"><Cell><strong>{row.transaction_id}</strong><span>{row.donation_type}</span></Cell><Cell>{row.campaign_title || "General charity donation"}</Cell><Cell>{money(row.gross_amount)}</Cell><Cell>{money(row.total_fees)}<span>Gateway {money(row.gateway_fee)} · Platform {money(row.platform_fee)}</span></Cell><Cell>{money(row.refund_amount)}</Cell><Cell>{row.transfer_count ? `${money(row.transfer_amount)} (${row.transfer_count})` : "Not recorded"}</Cell><Cell><span className={`rounded-full px-3 py-1 text-xs font-bold ${row.settlement_status === "SETTLED" ? "bg-teal-50 text-teal-700" : row.settlement_status === "REFUNDED" ? "bg-purple-50 text-purple-700" : "bg-amber-50 text-amber-700"}`}>{row.settlement_status}</span></Cell></tr>) : <tr><td colSpan="7" className="px-5 py-12 text-center text-sm text-slate-500">No payout records are available yet.</td></tr>}</tbody></table></section>
      </>}
    </div>
  );
}

function Metric({ title, value, icon: Icon }) { return <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="mb-3 flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-700"><Icon size={20} /></div><p className="text-sm font-bold text-slate-500">{title}</p><p className="mt-1 text-2xl font-bold text-slate-950">{value}</p></div>; }
function Cell({ children }) { return <td className="min-w-[140px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function money(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(Number(value || 0)); }

export default CharityPayoutLedgerPage;
