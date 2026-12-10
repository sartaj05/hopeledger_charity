import {
  CalendarDays,
  Download,
  HandCoins,
  IndianRupee,
  RefreshCw,
  Search,
  RotateCcw,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";
import { PromptModal } from "../../../components/common/ActionModal";

function MyDonationHistoryPage() {
  const [donations, setDonations] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [receiptLoadingId, setReceiptLoadingId] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [refundTarget, setRefundTarget] = useState(null);
  const [refundLoading, setRefundLoading] = useState(false);
  const [receiptRetryingId, setReceiptRetryingId] = useState(null);

  async function fetchDonations() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/donations/my/");
      const data = response.data;

      if (Array.isArray(data)) {
        setDonations(data);
      } else if (Array.isArray(data.results)) {
        setDonations(data.results);
      } else if (Array.isArray(data.donations)) {
        setDonations(data.donations);
      } else {
        setDonations([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load donation history."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchDonations();
  }, []);

  async function downloadReceipt(donation) {
    try {
      setReceiptLoadingId(donation.id);
      const response = await axiosInstance.get(
        `/donations/my/${donation.id}/receipt.pdf/`,
        { responseType: "blob" },
      );
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = `receipt-${donation.transaction_id}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to download donation receipt.");
    } finally {
      setReceiptLoadingId(null);
    }
  }

  async function exportDonations() {
    try {
      setExporting(true);
      const response = await axiosInstance.get("/donations/my/export.csv", {
        responseType: "blob",
      });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "my-donations.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to export donation history.");
    } finally {
      setExporting(false);
    }
  }

  async function requestRefund(reason) {
    if (!refundTarget) return;
    try {
      setRefundLoading(true);
      await axiosInstance.post(`/donations/my/${refundTarget.id}/refund-request/`, { reason });
      setRefundTarget(null);
      await fetchDonations();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to submit refund request.");
    } finally {
      setRefundLoading(false);
    }
  }

  async function retryReceipt(donation) {
    try {
      setReceiptRetryingId(donation.id);
      await axiosInstance.post(`/donations/my/${donation.id}/receipt-delivery/retry/`);
      await fetchDonations();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to queue receipt resend.");
    } finally {
      setReceiptRetryingId(null);
    }
  }

  const filteredDonations = donations.filter((donation) => {
    const matchesType =
      typeFilter === "ALL" || donation.donation_type === typeFilter;
    const matchesStatus =
      statusFilter === "ALL" || donation.status === statusFilter;
    const donationDate = new Date(donation.donated_at || donation.created_at);
    const matchesFromDate = !fromDate || donationDate >= new Date(`${fromDate}T00:00:00`);
    const matchesToDate = !toDate || donationDate <= new Date(`${toDate}T23:59:59`);

    if (!matchesType || !matchesStatus || !matchesFromDate || !matchesToDate) return false;

    if (!searchTerm.trim()) return true;

    const value = searchTerm.toLowerCase();

    return (
      donation.transaction_id?.toLowerCase().includes(value) ||
      donation.receiver_name?.toLowerCase().includes(value) ||
      donation.receiver_type?.toLowerCase().includes(value) ||
      donation.campaign_title?.toLowerCase().includes(value) ||
      donation.charity_name?.toLowerCase().includes(value) ||
      donation.status?.toLowerCase().includes(value)
    );
  });

  const totalAmount = donations.reduce(
    (sum, item) => sum + Number(item.amount || 0),
    0
  );

  const successfulDonations = donations.filter(
    (item) => item.status === "SUCCESS"
  ).length;
  const donationPage = useClientPagination(filteredDonations);

  if (loading) {
    return <LoadingSpinner text="Loading donation history..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            My Donations
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Donation History
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Track your campaign, charity, and help request donations.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button type="button" onClick={exportDonations} disabled={exporting} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50">
            <Download size={17} /> {exporting ? "Exporting..." : "Export CSV"}
          </button>
          <button type="button" onClick={fetchDonations} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">
            <RefreshCw size={17} /> Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-3">
        <SummaryCard
          title="Total Donations"
          value={donations.length}
          icon={HandCoins}
        />

        <SummaryCard
          title="Successful"
          value={successfulDonations}
          icon={CalendarDays}
        />

        <SummaryCard
          title="Total Amount"
          value={formatMoney(totalAmount)}
          icon={IndianRupee}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="relative w-full lg:max-w-md">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search transaction, receiver, campaign..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <div className="flex flex-wrap gap-3">
            <FilterButton
              label="All"
              active={typeFilter === "ALL"}
              onClick={() => setTypeFilter("ALL")}
            />
            <FilterButton
              label="Campaign"
              active={typeFilter === "CAMPAIGN"}
              onClick={() => setTypeFilter("CAMPAIGN")}
            />
            <FilterButton
              label="Charity"
              active={typeFilter === "CHARITY"}
              onClick={() => setTypeFilter("CHARITY")}
            />
            <FilterButton
              label="Help Request"
              active={typeFilter === "HELP_REQUEST"}
              onClick={() => setTypeFilter("HELP_REQUEST")}
            />
            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              aria-label="Filter donations by status"
              className="rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            >
              <option value="ALL">All statuses</option>
              <option value="SUCCESS">Successful</option>
              <option value="PENDING">Pending</option>
              <option value="FAILED">Failed</option>
              <option value="CANCELLED">Cancelled</option>
              <option value="REFUNDED">Refunded</option>
            </select>
            <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">
              From
              <input type="date" value={fromDate} onChange={(event) => setFromDate(event.target.value)} aria-label="Donations from date" className="bg-transparent font-medium outline-none" />
            </label>
            <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">
              To
              <input type="date" value={toDate} onChange={(event) => setToDate(event.target.value)} aria-label="Donations to date" className="bg-transparent font-medium outline-none" />
            </label>
          </div>
        </div>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            My Donation Records
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {filteredDonations.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Transaction</TableHead>
                <TableHead>Receiver</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Date</TableHead>
                <TableHead>Ledger</TableHead>
                <TableHead>Receipt</TableHead>
                <TableHead>Refund</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredDonations.length === 0 ? (
                <tr>
                  <td
                    colSpan="9"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No donation records found. The ledger awaits your financial
                    hero arc.
                  </td>
                </tr>
              ) : (
                donationPage.paginatedItems.map((donation) => (
                  <tr key={donation.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="min-w-[220px]">
                        <p className="font-bold text-slate-950">
                          {donation.transaction_id}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          ID #{donation.id}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[230px]">
                        <p className="font-bold text-slate-950">
                          {donation.receiver_name ||
                            donation.campaign_title ||
                            donation.charity_name ||
                            "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {donation.receiver_type || "Receiver"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <TypeBadge type={donation.donation_type} />
                    </TableCell>

                    <TableCell>
                      <p className="font-bold text-slate-950">
                        {formatMoney(donation.amount)}
                      </p>
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={donation.status} />
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[150px]">
                        {formatDateTime(donation.donated_at)}
                      </div>
                    </TableCell>

                    <TableCell>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-bold ${
                          donation.is_public
                            ? "bg-blue-50 text-blue-700"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {donation.is_public ? "PUBLIC" : "PRIVATE"}
                      </span>
                    </TableCell>

                    <TableCell>
                      {(["SUCCESS", "REFUNDED"].includes(donation.status)) ? (
                        <>
                        <button
                          type="button"
                          onClick={() => downloadReceipt(donation)}
                          disabled={receiptLoadingId === donation.id}
                          className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-xs font-bold text-blue-700 hover:bg-blue-100 disabled:opacity-60"
                        >
                          <Download size={15} />
                          {receiptLoadingId === donation.id ? "Preparing..." : "Receipt"}
                        </button>
                        {donation.tax_receipt_number && ["FAILED", "SENT"].includes(donation.tax_receipt_delivery_status) && (
                          <button type="button" onClick={() => retryReceipt(donation)} disabled={receiptRetryingId === donation.id} className="mt-2 inline-flex items-center gap-2 rounded-full border border-slate-300 px-3 py-1.5 text-xs font-bold text-slate-700 disabled:opacity-50">
                            <RotateCcw size={13} /> {receiptRetryingId === donation.id ? "Queueing..." : "Resend email"}
                          </button>
                        )}
                        {donation.tax_receipt_number && <span className="mt-1 block text-[11px] font-bold text-slate-500">Email: {donation.tax_receipt_delivery_status || "PENDING"}</span>}
                        </>
                      ) : (
                        <span className="text-xs font-bold text-slate-400">Not available</span>
                      )}
                    </TableCell>

                    <TableCell>
                      {donation.status === "SUCCESS" ? (
                        <button type="button" onClick={() => setRefundTarget(donation)} className="inline-flex items-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2 text-xs font-bold text-red-700 hover:bg-red-100">
                          <RotateCcw size={15} /> Request
                        </button>
                      ) : (
                        <span className="text-xs font-bold text-slate-400">Not available</span>
                      )}
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <PaginationControls {...donationPage} totalItems={filteredDonations.length} onPageChange={donationPage.setPage} />
      </section>
      <PromptModal
        open={Boolean(refundTarget)}
        title="Request a donation refund"
        description={refundTarget ? `Your request for ${formatMoney(refundTarget.amount)} on ${refundTarget.transaction_id} will go through charity and admin review.` : ""}
        placeholder="Please explain why you are requesting this refund."
        submitLabel={refundLoading ? "Submitting..." : "Submit request"}
        onCancel={() => { if (!refundLoading) setRefundTarget(null); }}
        onSubmit={requestRefund}
      />
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function FilterButton({ label, active, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full px-5 py-2.5 text-sm font-bold transition ${
        active
          ? "bg-blue-700 text-white"
          : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
      }`}
    >
      {label}
    </button>
  );
}

function TableHead({ children }) {
  return (
    <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
      {children}
    </th>
  );
}

function TableCell({ children }) {
  return (
    <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">
      {children}
    </td>
  );
}

function TypeBadge({ type }) {
  const styles = {
    CAMPAIGN: "bg-blue-50 text-blue-700",
    CHARITY: "bg-purple-50 text-purple-700",
    HELP_REQUEST: "bg-amber-50 text-amber-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[type] || "bg-slate-100 text-slate-700"
      }`}
    >
      {type || "N/A"}
    </span>
  );
}

function StatusBadge({ status }) {
  const styles = {
    SUCCESS: "bg-blue-50 text-blue-700",
    PENDING: "bg-amber-50 text-amber-700",
    FAILED: "bg-red-50 text-red-700",
    CANCELLED: "bg-slate-100 text-slate-700",
    REFUNDED: "bg-purple-50 text-purple-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[status] || "bg-slate-100 text-slate-700"
      }`}
    >
      {status || "N/A"}
    </span>
  );
}

function formatMoney(value) {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default MyDonationHistoryPage;
