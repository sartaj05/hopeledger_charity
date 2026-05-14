import { useEffect, useState } from "react";
import {
  HandCoins,
  IndianRupee,
  Loader2,
  RefreshCw,
  Search,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function DonationRecordsPage() {
  const [donations, setDonations] = useState([]);
  const [summary, setSummary] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function fetchDonations() {
    try {
      setRefreshing(true);
      setError("");

      const params = new URLSearchParams();

      if (statusFilter) {
        params.append("status", statusFilter);
      }

      if (typeFilter) {
        params.append("donation_type", typeFilter);
      }

      const [donationsResponse, summaryResponse] = await Promise.all([
        axiosInstance.get(`/donations/admin/?${params.toString()}`),
        axiosInstance.get("/donations/admin/summary/"),
      ]);

      setDonations(donationsResponse.data || []);
      setSummary(summaryResponse.data || null);
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load donation records.";

      setError(apiError);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    fetchDonations();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, typeFilter]);

  const filteredDonations = donations.filter((donation) => {
    if (!searchTerm.trim()) {
      return true;
    }

    const value = searchTerm.toLowerCase();

    return (
      donation.transaction_id?.toLowerCase().includes(value) ||
      donation.donor_email?.toLowerCase().includes(value) ||
      donation.receiver_name?.toLowerCase().includes(value) ||
      donation.receiver_type?.toLowerCase().includes(value)
    );
  });

  if (loading) {
    return <LoadingSpinner text="Loading donation records..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
            SuperAdmin
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Donation Records
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            View all donation records created by the platform.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchDonations}
          disabled={refreshing}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          {refreshing ? (
            <Loader2 size={17} className="animate-spin" />
          ) : (
            <RefreshCw size={17} />
          )}
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Donations"
          value={summary?.total_donations ?? 0}
          icon={HandCoins}
        />
        <SummaryCard
          title="Total Amount"
          value={`₹${summary?.total_amount ?? "0.00"}`}
          icon={IndianRupee}
        />
        <SummaryCard
          title="Help Request Donations"
          value={`₹${summary?.total_help_request_donations ?? "0.00"}`}
          icon={HandCoins}
        />
        <SummaryCard
          title="Charity Donations"
          value={`₹${summary?.total_charity_donations ?? "0.00"}`}
          icon={IndianRupee}
        />
      </div>

      <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-4 lg:grid-cols-[1fr_180px_180px]">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />
            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search transaction, donor, receiver..."
              className="w-full rounded-2xl border border-slate-300 py-3 pl-11 pr-4 text-sm outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="rounded-2xl border border-slate-300 px-4 py-3 text-sm font-bold text-slate-700 outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
          >
            <option value="">All Status</option>
            <option value="SUCCESS">Success</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
            <option value="CANCELLED">Cancelled</option>
            <option value="REFUNDED">Refunded</option>
          </select>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
            className="rounded-2xl border border-slate-300 px-4 py-3 text-sm font-bold text-slate-700 outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
          >
            <option value="">All Types</option>
            <option value="HELP_REQUEST">Help Request</option>
            <option value="CHARITY">Charity</option>
          </select>
        </div>
      </div>

      <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-slate-50">
              <tr>
                <TableHead>Transaction</TableHead>
                <TableHead>Donor</TableHead>
                <TableHead>Receiver</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Date</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredDonations.length === 0 ? (
                <tr>
                  <td
                    colSpan="7"
                    className="px-6 py-10 text-center text-sm font-medium text-slate-500"
                  >
                    No donation records found. The ledger is either clean or
                    painfully empty.
                  </td>
                </tr>
              ) : (
                filteredDonations.map((donation) => (
                  <tr key={donation.id} className="hover:bg-slate-50">
                    <TableCell>
                      <span className="font-bold text-slate-900">
                        {donation.transaction_id}
                      </span>
                    </TableCell>

                    <TableCell>{donation.donor_email}</TableCell>

                    <TableCell>
                      <div>
                        <p className="font-bold text-slate-900">
                          {donation.receiver_name}
                        </p>
                        <p className="text-xs text-slate-500">
                          {donation.receiver_type}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                        {donation.donation_type}
                      </span>
                    </TableCell>

                    <TableCell>
                      <span className="font-bold text-slate-900">
                        ₹{donation.amount}
                      </span>
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={donation.status} />
                    </TableCell>

                    <TableCell>{formatDate(donation.donated_at)}</TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
        <Icon size={24} />
      </div>
      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function TableHead({ children }) {
  return (
    <th className="px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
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

function StatusBadge({ status }) {
  const styles = {
    SUCCESS: "bg-emerald-50 text-emerald-700",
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
      {status}
    </span>
  );
}

function formatDate(value) {
  if (!value) {
    return "N/A";
  }

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default DonationRecordsPage;