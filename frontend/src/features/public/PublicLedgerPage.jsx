import {
  ArrowLeft,
  BadgeCheck,
  CalendarDays,
  Download,
  Eye,
  HandCoins,
  HeartHandshake,
  IndianRupee,
  Loader2,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import PaginationControls from "../../components/common/PaginationControls";
import { useClientPagination } from "../../components/common/usePagination";

function PublicLedgerPage() {
  const [ledgerEntries, setLedgerEntries] = useState([]);
  const [selectedEntry, setSelectedEntry] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState("");

  async function fetchLedger() {
    try {
      setLoading(true);
      setError("");

      const params = new URLSearchParams();

      if (typeFilter !== "ALL") {
        params.append("donation_type", typeFilter);
      }

      if (searchTerm.trim()) {
        params.append("search", searchTerm.trim());
      }
      if (dateFrom) params.append("date_from", dateFrom);
      if (dateTo) params.append("date_to", dateTo);

      const url = params.toString()
        ? `/donations/ledger/?${params.toString()}`
        : "/donations/ledger/";

      const response = await axiosInstance.get(url);
      const data = response.data;

      if (Array.isArray(data)) {
        setLedgerEntries(data);
      } else if (Array.isArray(data.results)) {
        setLedgerEntries(data.results);
      } else if (Array.isArray(data.ledger)) {
        setLedgerEntries(data.ledger);
      } else {
        setLedgerEntries([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load public ledger."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchLedger();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [typeFilter]);

  async function handleSearch(event) {
    event.preventDefault();
    await fetchLedger();
  }

  async function exportLedger() {
    try {
      setExporting(true);
      const params = new URLSearchParams();
      if (typeFilter !== "ALL") params.append("donation_type", typeFilter);
      if (searchTerm.trim()) params.append("search", searchTerm.trim());
      if (dateFrom) params.append("date_from", dateFrom);
      if (dateTo) params.append("date_to", dateTo);
      const query = params.toString();
      const response = await axiosInstance.get(
        query ? `/donations/ledger/export.csv?${query}` : "/donations/ledger/export.csv",
        { responseType: "blob" },
      );
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url;
      link.download = "public-donation-ledger.csv";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError("Unable to export the public ledger.");
    } finally {
      setExporting(false);
    }
  }

  async function openLedgerDetail(entry) {
    try {
      setDetailLoading(true);
      setError("");

      const response = await axiosInstance.get(
        `/donations/ledger/${entry.transaction_id}/`
      );

      setSelectedEntry(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load ledger detail."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  const totalAmount = useMemo(() => {
    return ledgerEntries.reduce(
      (sum, item) => sum + Number(item.amount || 0),
      0
    );
  }, [ledgerEntries]);

  const campaignCount = ledgerEntries.filter(
    (item) => item.donation_type === "CAMPAIGN"
  ).length;

  const charityCount = ledgerEntries.filter(
    (item) => item.donation_type === "CHARITY"
  ).length;
  const ledgerPage = useClientPagination(ledgerEntries);

  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white">
              <HeartHandshake size={23} />
            </div>

            <div>
              <h1 className="text-base font-bold text-slate-950 sm:text-lg">
                Charity Trust
              </h1>
              <p className="text-xs font-medium text-slate-500">
                Public Donation Ledger
              </p>
            </div>
          </Link>

          <Link
            to="/"
            className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft size={16} />
            Back Home
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr] lg:items-center">
            <div>
              <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
                Transparency Ledger
              </p>

              <h1 className="mt-3 text-4xl font-bold tracking-tight text-slate-950">
                Trace every public donation record.
              </h1>

              <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
                Search by transaction ID, donor display name, receiver name, or
                donation type. Every successful public donation appears here
                because apparently money needs receipts. Sensible, honestly.
              </p>
            </div>

            <div className="rounded-3xl bg-blue-50 p-6">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white text-blue-700">
                <ShieldCheck size={28} />
              </div>

              <h2 className="mt-5 text-xl font-bold text-slate-950">
                Read-only public trail
              </h2>

              <p className="mt-2 text-sm leading-7 text-slate-600">
                Ledger entries are generated from successful donation records.
                Public users can view them, but cannot edit them.
              </p>
            </div>
          </div>
        </section>

        {error && (
          <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}

        <section className="mt-6 grid gap-5 md:grid-cols-4">
          <SummaryCard
            title="Ledger Entries"
            value={ledgerEntries.length}
            icon={HandCoins}
          />

          <SummaryCard
            title="Total Public Amount"
            value={formatMoney(totalAmount)}
            icon={IndianRupee}
          />

          <SummaryCard
            title="Campaign Donations"
            value={campaignCount}
            icon={BadgeCheck}
          />

          <SummaryCard
            title="Charity Donations"
            value={charityCount}
            icon={CalendarDays}
          />
        </section>

        <section className="mt-6 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <form
            onSubmit={handleSearch}
            className="grid gap-4 lg:grid-cols-[1fr_auto_auto_auto_auto]"
          >
            <div className="relative">
              <Search
                size={18}
                className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
              />

              <input
                type="text"
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                placeholder="Search transaction ID, donor, receiver..."
                className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              />
            </div>

            <select
              value={typeFilter}
              onChange={(event) => setTypeFilter(event.target.value)}
              className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            >
              <option value="ALL">All Donation Types</option>
              <option value="CAMPAIGN">Campaign</option>
              <option value="CHARITY">Charity</option>
              <option value="HELP_REQUEST">Help Request</option>
            </select>

            <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">
              From
              <input type="date" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} aria-label="Ledger from date" className="bg-transparent font-medium outline-none" />
            </label>
            <label className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700">
              To
              <input type="date" value={dateTo} onChange={(event) => setDateTo(event.target.value)} aria-label="Ledger to date" className="bg-transparent font-medium outline-none" />
            </label>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
            >
              {loading ? (
                <>
                  <Loader2 size={17} className="animate-spin" />
                  Searching
                </>
              ) : (
                <>
                  <Search size={17} />
                  Search
                </>
              )}
            </button>
          </form>
        </section>

        <section className="mt-6 overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-lg font-bold text-slate-950">
                  Public Ledger Records
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Showing {ledgerEntries.length} record(s)
                </p>
              </div>

          <div className="flex flex-col gap-3 sm:flex-row">
            <button type="button" onClick={exportLedger} disabled={exporting} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50"><Download size={17} /> {exporting ? "Exporting..." : "Export CSV"}</button>
            <button type="button" onClick={fetchLedger} className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={17} /> Refresh</button>
          </div>
            </div>
          </div>

          {loading ? (
            <div className="p-8">
              <div className="grid gap-4">
                {[1, 2, 3, 4].map((item) => (
                  <div
                    key={item}
                    className="h-20 animate-pulse rounded-2xl bg-slate-100"
                  />
                ))}
              </div>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200">
                <thead className="bg-white">
                  <tr>
                    <TableHead>Transaction ID</TableHead>
                    <TableHead>Donor</TableHead>
                    <TableHead>Receiver</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Amount</TableHead>
                    <TableHead>Date</TableHead>
                    <TableHead>Action</TableHead>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-200 bg-white">
                  {ledgerEntries.length === 0 ? (
                    <tr>
                      <td
                        colSpan="7"
                        className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                      >
                        No public ledger entries found. The transparency page is
                        ready, but the database is being dramatic.
                      </td>
                    </tr>
                  ) : (
                    ledgerPage.paginatedItems.map((entry) => (
                      <tr key={entry.id} className="hover:bg-slate-50">
                        <TableCell>
                          <div className="min-w-[220px]">
                            <p className="font-bold text-slate-950">
                              {entry.transaction_id}
                            </p>
                            <p className="mt-1 text-xs text-slate-500">
                              Ledger #{entry.id}
                            </p>
                          </div>
                        </TableCell>

                        <TableCell>
                          <div className="min-w-[180px]">
                            <p className="font-bold text-slate-950">
                              {entry.donor_display_name || "Anonymous Donor"}
                            </p>
                            <p className="mt-1 text-xs text-slate-500">
                              Public display name
                            </p>
                          </div>
                        </TableCell>

                        <TableCell>
                          <div className="min-w-[240px]">
                            <p className="font-bold text-slate-950">
                              {entry.receiver_display_name || "N/A"}
                            </p>
                            <p className="mt-1 text-xs text-slate-500">
                              Donation receiver
                            </p>
                          </div>
                        </TableCell>

                        <TableCell>
                          <TypeBadge type={entry.donation_type} />
                        </TableCell>

                        <TableCell>
                          <p className="font-bold text-slate-950">
                            {formatMoney(entry.amount)}
                          </p>
                        </TableCell>

                        <TableCell>
                          <div className="min-w-[150px]">
                            {formatDateTime(entry.donated_at)}
                          </div>
                        </TableCell>

                        <TableCell>
                          <button
                            type="button"
                            onClick={() => openLedgerDetail(entry)}
                            disabled={detailLoading}
                            className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                          >
                            <Eye size={16} />
                            View
                          </button>
                        </TableCell>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}
          <PaginationControls {...ledgerPage} totalItems={ledgerEntries.length} onPageChange={ledgerPage.setPage} />
        </section>
      </main>

      <LedgerDetailModal
        entry={selectedEntry}
        loading={detailLoading}
        onClose={() => setSelectedEntry(null)}
      />
    </div>
  );
}

function LedgerDetailModal({ entry, loading, onClose }) {
  if (!entry && !loading) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm">
      <div className="w-full max-w-2xl rounded-[2rem] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Ledger Detail
            </p>
            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Transaction Verification
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={22} />
          </button>
        </div>

        {loading ? (
          <div className="mt-8 flex items-center justify-center gap-3 rounded-3xl bg-slate-50 p-10 text-sm font-bold text-slate-600">
            <Loader2 size={20} className="animate-spin" />
            Loading ledger detail...
          </div>
        ) : (
          <div className="mt-6 space-y-4">
            <DetailBox
              label="Transaction ID"
              value={entry?.transaction_id || "N/A"}
              strong
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <DetailBox
                label="Donation Type"
                value={formatType(entry?.donation_type)}
              />
              <DetailBox label="Amount" value={formatMoney(entry?.amount)} />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <DetailBox
                label="Donor Display Name"
                value={entry?.donor_display_name || "Anonymous Donor"}
              />
              <DetailBox
                label="Receiver Display Name"
                value={entry?.receiver_display_name || "N/A"}
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <DetailBox
                label="Donation Date"
                value={formatDateTime(entry?.donated_at)}
              />
              <DetailBox
                label="Ledger Created"
                value={formatDateTime(entry?.created_at)}
              />
            </div>

            <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm leading-6 text-blue-800">
              This record is public and read-only. It confirms that a successful
              donation generated a ledger entry. Yes, receipts, finally,
              civilization.
            </div>
          </div>
        )}
      </div>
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

function DetailBox({ label, value, strong = false }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p
        className={`mt-1 break-words ${
          strong
            ? "text-lg font-bold text-blue-700"
            : "text-sm font-bold text-slate-950"
        }`}
      >
        {value}
      </p>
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

function formatType(type) {
  if (!type) return "N/A";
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
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default PublicLedgerPage;
