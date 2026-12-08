import { CalendarDays, Download, Eye, HandCoins, IndianRupee, RefreshCw, Search, Users } from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import ActionModal from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";

function CharityDonationHistoryPage() {
  const [donations, setDonations] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [selectedDonation, setSelectedDonation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);

  async function fetchDonations() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/charity/");
      const data = response.data;
      setDonations(Array.isArray(data) ? data : Array.isArray(data.results) ? data.results : []);
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.message || "Unable to load received donations.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { fetchDonations(); }, []);

  async function exportDonations() {
    try {
      setExporting(true);
      const response = await axiosInstance.get("/donations/charity/export.csv", { responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "charity-donations.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to export received donations.");
    } finally {
      setExporting(false);
    }
  }

  const filteredDonations = donations.filter((donation) => {
    if (statusFilter !== "ALL" && donation.status !== statusFilter) return false;
    if (typeFilter !== "ALL" && donation.donation_type !== typeFilter) return false;
    const donationDate = new Date(donation.donated_at || donation.created_at);
    if (fromDate && donationDate < new Date(`${fromDate}T00:00:00`)) return false;
    if (toDate && donationDate > new Date(`${toDate}T23:59:59`)) return false;
    if (!searchTerm.trim()) return true;
    const search = searchTerm.toLowerCase();
    return [donation.transaction_id, donation.donor_email, donation.receiver_name, donation.campaign_title, donation.help_request_title, donation.status]
      .some((value) => String(value || "").toLowerCase().includes(search));
  });

  const donationPage = useClientPagination(filteredDonations);
  const successfulDonations = donations.filter((item) => item.status === "SUCCESS");
  const totalReceived = successfulDonations.reduce((sum, item) => sum + Number(item.amount || 0), 0);
  const uniqueDonors = new Set(successfulDonations.map((item) => item.donor_email).filter(Boolean)).size;

  if (loading) return <LoadingSpinner text="Loading received donations..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Charity</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Received donations</h1><p className="mt-2 text-sm text-slate-500">Track donations received by your organization and campaigns.</p></div>
        <div className="flex flex-col gap-3 sm:flex-row"><button type="button" onClick={exportDonations} disabled={exporting} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50"><Download size={17} /> {exporting ? "Exporting..." : "Export CSV"}</button><button type="button" onClick={fetchDonations} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={17} /> Refresh</button></div>
      </div>
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">{error}</div>}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryCard title="Total received" value={formatMoney(totalReceived)} icon={IndianRupee} />
        <SummaryCard title="Successful donations" value={successfulDonations.length} icon={HandCoins} />
        <SummaryCard title="Unique donors" value={uniqueDonors} icon={Users} />
        <SummaryCard title="All records" value={donations.length} icon={CalendarDays} />
      </section>
      <section className="rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <div className="flex flex-col gap-3 lg:flex-row">
          <div className="relative min-w-0 flex-1"><Search className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={18} /><input value={searchTerm} onChange={(event) => setSearchTerm(event.target.value)} placeholder="Search transaction, donor, campaign..." className="w-full rounded-full border border-slate-300 py-3 pl-11 pr-4 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" /></div>
          <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)} className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none"><option value="ALL">All types</option><option value="CAMPAIGN">Campaign</option><option value="CHARITY">Charity</option><option value="HELP_REQUEST">Help request</option></select>
          <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)} className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none"><option value="ALL">All status</option><option value="SUCCESS">Successful</option><option value="PENDING">Pending</option><option value="FAILED">Failed</option></select>
          <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">From <input type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} aria-label="Received donations from date" className="bg-transparent font-medium outline-none" /></label>
          <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">To <input type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} aria-label="Received donations to date" className="bg-transparent font-medium outline-none" /></label>
        </div>
      </section>
      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4"><h2 className="text-lg font-bold text-slate-950">Donation records</h2><p className="mt-1 text-sm text-slate-500">Showing {filteredDonations.length} matching record(s)</p></div>
        <div className="overflow-x-auto"><table className="min-w-full divide-y divide-slate-200"><thead><tr><TableHead>Transaction</TableHead><TableHead>Donor</TableHead><TableHead>Purpose</TableHead><TableHead>Type</TableHead><TableHead>Amount</TableHead><TableHead>Status</TableHead><TableHead>Date</TableHead><TableHead>Action</TableHead></tr></thead><tbody className="divide-y divide-slate-200">
          {!filteredDonations.length ? <tr><td colSpan="8" className="px-6 py-12 text-center text-sm text-slate-500">No received donation records found.</td></tr> : donationPage.paginatedItems.map((donation) => <tr key={donation.id} className="hover:bg-slate-50"><TableCell><span className="font-bold text-slate-950">{donation.transaction_id}</span></TableCell><TableCell>{donation.is_anonymous ? "Anonymous donor" : donation.donor_email || "N/A"}</TableCell><TableCell>{donation.campaign_title || donation.help_request_title || donation.receiver_name || "General charity support"}</TableCell><TableCell><TypeBadge type={donation.donation_type} /></TableCell><TableCell><span className="font-bold text-slate-950">{formatMoney(donation.amount)}</span></TableCell><TableCell><StatusBadge status={donation.status} /></TableCell><TableCell>{formatDateTime(donation.donated_at || donation.created_at)}</TableCell><TableCell><button type="button" onClick={() => setSelectedDonation(donation)} className="inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"><Eye size={16} /> View</button></TableCell></tr>)}
        </tbody></table></div>
        <div className="px-6 pb-5"><PaginationControls {...donationPage} totalItems={filteredDonations.length} onPageChange={donationPage.setPage} /></div>
      </section>
      <DonationDetailModal donation={selectedDonation} onClose={() => setSelectedDonation(null)} />
    </div>
  );
}

function DonationDetailModal({ donation, onClose }) { return <ActionModal open={Boolean(donation)} title="Donation details" description={donation?.transaction_id || ""} onClose={onClose} tone="blue" actions={<button type="button" onClick={onClose} className="rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-blue-800">Close</button>}>{donation && <div className="mt-5 grid gap-3 sm:grid-cols-2"><Detail label="Amount" value={formatMoney(donation.amount)} /><Detail label="Status" value={donation.status} /><Detail label="Donor" value={donation.is_anonymous ? "Anonymous donor" : donation.donor_email || "N/A"} /><Detail label="Type" value={donation.donation_type} /><Detail label="Purpose" value={donation.campaign_title || donation.help_request_title || donation.receiver_name || "General charity support"} /><Detail label="Date" value={formatDateTime(donation.donated_at || donation.created_at)} /><div className="sm:col-span-2"><Detail label="Message" value={donation.message || "No donor message provided."} /></div></div>}</ActionModal>; }
function SummaryCard({ title, value, icon: Icon }) { return <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-50 text-blue-700"><Icon size={22} /></div><p className="text-sm font-bold text-slate-500">{title}</p><p className="mt-2 text-2xl font-bold text-slate-950">{value}</p></div>; }
function Detail({ label, value }) { return <div className="rounded-2xl bg-slate-50 p-4"><p className="text-xs font-bold uppercase tracking-wide text-slate-500">{label}</p><p className="mt-1 break-words text-sm font-bold text-slate-900">{value}</p></div>; }
function TableHead({ children }) { return <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{children}</th>; }
function TableCell({ children }) { return <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">{children}</td>; }
function TypeBadge({ type }) { return <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">{String(type || "N/A").replaceAll("_", " ")}</span>; }
function StatusBadge({ status }) { const styles = { SUCCESS: "brand-teal-surface", PENDING: "bg-amber-50 text-amber-700", FAILED: "bg-red-50 text-red-700" }; return <span className={`rounded-full px-3 py-1 text-xs font-bold ${styles[status] || "bg-slate-100 text-slate-700"}`}>{status || "N/A"}</span>; }
function formatMoney(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(Number(value || 0)); }
function formatDateTime(value) { return value ? new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "N/A"; }

export default CharityDonationHistoryPage;
