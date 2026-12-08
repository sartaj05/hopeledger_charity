import {
  CalendarDays,
  ClipboardList,
  Download,
  HandCoins,
  IndianRupee,
  RefreshCw,
  Search,
  Target,
  User,
  RotateCcw,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";
import { ConfirmModal } from "../../../components/common/ActionModal";

function DonationRecordsPage() {
  const [donations, setDonations] = useState([]);
  const [summary, setSummary] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refundTarget, setRefundTarget] = useState(null);
  const [refundLoading, setRefundLoading] = useState(false);
  const [exporting, setExporting] = useState(false);

  async function fetchDonationRecords() {
    try {
      setLoading(true);
      setError("");

      const queryParams = new URLSearchParams();

      if (typeFilter !== "ALL") {
        queryParams.append("donation_type", typeFilter);
      }

      if (statusFilter !== "ALL") {
        queryParams.append("status", statusFilter);
      }

      const donationUrl = queryParams.toString()
        ? `/donations/admin/?${queryParams.toString()}`
        : "/donations/admin/";

      const [donationResponse, summaryResponse] = await Promise.all([
        axiosInstance.get(donationUrl),
        axiosInstance.get("/donations/admin/summary/"),
      ]);

      const donationData = donationResponse.data;

      if (Array.isArray(donationData)) {
        setDonations(donationData);
      } else if (Array.isArray(donationData.results)) {
        setDonations(donationData.results);
      } else if (Array.isArray(donationData.donations)) {
        setDonations(donationData.donations);
      } else {
        setDonations([]);
      }

      setSummary(summaryResponse.data || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load donation records."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleRefund() {
    if (!refundTarget) return;

    try {
      setRefundLoading(true);
      setError("");
      await axiosInstance.post(`/donations/admin/${refundTarget.id}/refund/`);
      setRefundTarget(null);
      await fetchDonationRecords();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to refund donation."
      );
    } finally {
      setRefundLoading(false);
    }
  }

  async function exportDonationRecords() {
    try {
      setExporting(true);
      const queryParams = new URLSearchParams();
      if (typeFilter !== "ALL") queryParams.append("donation_type", typeFilter);
      if (statusFilter !== "ALL") queryParams.append("status", statusFilter);
      if (searchTerm.trim()) queryParams.append("search", searchTerm.trim());
      const query = queryParams.toString();
      const response = await axiosInstance.get(
        query ? `/donations/admin/export.csv?${query}` : "/donations/admin/export.csv",
        { responseType: "blob" },
      );
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "admin-donations.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to export donation records.");
    } finally {
      setExporting(false);
    }
  }

  useEffect(() => {
    fetchDonationRecords();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [typeFilter, statusFilter]);

  const filteredDonations = donations.filter((donation) => {
    if (!searchTerm.trim()) {
      return true;
    }

    const value = searchTerm.toLowerCase();

    return (
      donation.transaction_id?.toLowerCase().includes(value) ||
      donation.donor_email?.toLowerCase().includes(value) ||
      donation.receiver_name?.toLowerCase().includes(value) ||
      donation.receiver_type?.toLowerCase().includes(value) ||
      donation.campaign_title?.toLowerCase().includes(value) ||
      donation.charity_name?.toLowerCase().includes(value) ||
      donation.donation_type?.toLowerCase().includes(value) ||
      donation.status?.toLowerCase().includes(value)
    );
  });
  const donationPage = useClientPagination(filteredDonations);

  const localTotalAmount = donations.reduce(
    (sum, item) => sum + Number(item.amount || 0),
    0
  );

  if (loading) {
    return <LoadingSpinner text="Loading donation records..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Donation Records
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Track campaign, charity, and help request donations from one custom
            dashboard.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button type="button" onClick={exportDonationRecords} disabled={exporting} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50">
            <Download size={17} />
            {exporting ? "Exporting..." : "Export CSV"}
          </button>
          <button type="button" onClick={fetchDonationRecords} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Donations"
          value={summary?.total_donations ?? donations.length}
          icon={HandCoins}
        />

        <SummaryCard
          title="Total Amount"
          value={formatMoney(summary?.total_amount ?? localTotalAmount)}
          icon={IndianRupee}
        />

        <SummaryCard
          title="Campaign Donations"
          value={formatMoney(summary?.total_campaign_donations ?? 0)}
          icon={Target}
        />

        <SummaryCard
          title="Charity Donations"
          value={formatMoney(summary?.total_charity_donations ?? 0)}
          icon={ClipboardList}
        />
      </section>

      <section className="grid gap-5 md:grid-cols-2">
        <SummaryCard
          title="Help Request Donations"
          value={formatMoney(summary?.total_help_request_donations ?? 0)}
          icon={User}
        />

        <SummaryCard
          title="Current List Amount"
          value={formatMoney(localTotalAmount)}
          icon={CalendarDays}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-4 xl:grid-cols-[1fr_auto_auto] xl:items-center">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search transaction, donor, receiver, campaign..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Types</option>
            <option value="CAMPAIGN">Campaign</option>
            <option value="CHARITY">Charity</option>
            <option value="HELP_REQUEST">Help Request</option>
          </select>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Status</option>
            <option value="SUCCESS">Success</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
            <option value="CANCELLED">Cancelled</option>
            <option value="REFUNDED">Refunded</option>
          </select>
        </div>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            All Donation Records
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
                <TableHead>Donor</TableHead>
                <TableHead>Receiver</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Ledger</TableHead>
                <TableHead>Date</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredDonations.length === 0 ? (
                <tr>
                  <td
                    colSpan="9"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No donation records found. The money trail is currently
                    quieter than a production server before demo day.
                  </td>
                </tr>
              ) : (
                donationPage.paginatedItems.map((donation) => (
                  <tr key={donation.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="min-w-[220px]">
                        <p className="font-bold text-slate-950">
                          {donation.transaction_id || "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          Record ID #{donation.id}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[230px]">
                        <p className="font-bold text-slate-950">
                          {donation.donor_email || "Anonymous / Removed User"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          Donor account
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[260px]">
                        <p className="font-bold text-slate-950">
                          {donation.receiver_name ||
                            donation.campaign_title ||
                            donation.charity_name ||
                            "N/A"}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {donation.receiver_type || getReceiverTypeLabel(donation)}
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
                      <div className="min-w-[160px]">
                        {formatDateTime(donation.donated_at)}
                      </div>
                    </TableCell>

                    <TableCell>
                      {donation.status === "SUCCESS" ? (
                        <button
                          type="button"
                          onClick={() => setRefundTarget(donation)}
                          className="inline-flex items-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2 text-xs font-bold text-red-700 hover:bg-red-100"
                        >
                          <RotateCcw size={15} />
                          Refund
                        </button>
                      ) : (
                        <span className="text-xs font-bold text-slate-400">No action</span>
                      )}
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="px-6 pb-5">
          <PaginationControls {...donationPage} totalItems={filteredDonations.length} onPageChange={donationPage.setPage} />
        </div>
      </section>

      <ConfirmModal
        open={Boolean(refundTarget)}
        title="Refund this donation?"
        description={
          refundTarget
            ? `This will refund ${formatMoney(refundTarget.amount)} for ${refundTarget.transaction_id}, reverse the recipient total, and hide the ledger entry.`
            : ""
        }
        confirmLabel={refundLoading ? "Refunding..." : "Confirm Refund"}
        onCancel={() => {
          if (!refundLoading) setRefundTarget(null);
        }}
        onConfirm={handleRefund}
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
      {formatType(type)}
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

function getReceiverTypeLabel(donation) {
  if (donation.donation_type === "CAMPAIGN") {
    return "Charity Campaign";
  }

  if (donation.donation_type === "CHARITY") {
    return "Charity Organization";
  }

  if (donation.donation_type === "HELP_REQUEST") {
    return "Individual Help Request";
  }

  return "Receiver";
}

function formatType(type) {
  if (!type) {
    return "N/A";
  }

  return type.replaceAll("_", " ");
}

function formatMoney(value) {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(amount);
}

function formatDateTime(value) {
  if (!value) {
    return "N/A";
  }

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default DonationRecordsPage;
