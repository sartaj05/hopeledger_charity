import { Download, FileBarChart2, FileText, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const REPORT_OPTIONS = [
  ["SUMMARY", "Executive summary"],
  ["DONATIONS", "Donations"],
  ["REFUNDS", "Refunds"],
  ["TAX", "80G / Form 10BD-10BE"],
  ["FCRA", "FCRA"],
  ["SETTLEMENTS", "Settlements"],
];

function AdvancedReportsPage() {
  const [reportType, setReportType] = useState("SUMMARY");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState("");

  function queryParams(format) {
    const params = { report: reportType };
    if (dateFrom) params.date_from = dateFrom;
    if (dateTo) params.date_to = dateTo;
    if (format) params.download = format;
    return params;
  }

  async function loadReport() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/dashboard/reports/", {
        params: queryParams(),
      });
      setReport(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to load the advanced report."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReport();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reportType]);

  async function download(format) {
    try {
      setDownloading(format);
      const response = await axiosInstance.get("/dashboard/reports/", {
        params: queryParams(format),
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(response.data);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `hopeledger-${reportType.toLowerCase()}-report.${format}`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.response?.data?.detail || `Unable to download ${format}.`);
    } finally {
      setDownloading("");
    }
  }

  const summary = report?.summary || {};
  const summarySections = Object.entries(summary).filter(
    ([section]) => section !== "period"
  );
  const rows = report?.results || [];
  const columns = rows.length ? Object.keys(rows[0]) : [];

  if (loading && !report) {
    return <LoadingSpinner text="Loading advanced reports..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin reporting
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Advanced reports
          </h1>
          <p className="mt-2 max-w-3xl text-sm text-slate-500">
            One controlled reporting surface for donations, refunds, tax, FCRA,
            and charity settlement evidence.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => download("csv")}
            disabled={Boolean(downloading)}
            className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700 disabled:opacity-50"
          >
            <Download size={16} />
            {downloading === "csv" ? "Preparing..." : "CSV"}
          </button>
          <button
            type="button"
            onClick={() => download("pdf")}
            disabled={Boolean(downloading)}
            className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700 disabled:opacity-50"
          >
            <FileText size={16} />
            {downloading === "pdf" ? "Preparing..." : "PDF"}
          </button>
          <button
            type="button"
            onClick={loadReport}
            className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700"
          >
            <RefreshCw size={16} /> Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
          {error}
        </div>
      )}

      <section className="flex flex-col gap-3 rounded-3xl border border-slate-200 bg-white p-5 shadow-sm md:flex-row md:items-end">
        <label className="flex-1 text-sm font-bold text-slate-700">
          Report
          <select
            value={reportType}
            onChange={(event) => setReportType(event.target.value)}
            className="mt-2 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 font-semibold"
          >
            {REPORT_OPTIONS.map(([value, label]) => (
              <option value={value} key={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm font-bold text-slate-700">
          From
          <input
            type="date"
            value={dateFrom}
            onChange={(event) => setDateFrom(event.target.value)}
            className="mt-2 block rounded-xl border border-slate-300 px-3 py-2.5 font-semibold"
          />
        </label>
        <label className="text-sm font-bold text-slate-700">
          To
          <input
            type="date"
            value={dateTo}
            onChange={(event) => setDateTo(event.target.value)}
            className="mt-2 block rounded-xl border border-slate-300 px-3 py-2.5 font-semibold"
          />
        </label>
        <button
          type="button"
          onClick={loadReport}
          className="rounded-xl bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800"
        >
          Apply range
        </button>
      </section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        {summarySections.map(([section, values]) => (
          <div key={section} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center gap-2 text-sm font-bold uppercase tracking-wide text-slate-500">
              <FileBarChart2 size={16} className="text-blue-700" />
              {section}
            </div>
            <div className="mt-4 space-y-2">
              {Object.entries(values).slice(0, 4).map(([key, value]) => (
                <div key={key} className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-slate-500">{key.replaceAll("_", " ")}</span>
                  <strong className="text-slate-950">{String(value ?? "—")}</strong>
                </div>
              ))}
            </div>
          </div>
        ))}
      </section>

      {reportType !== "SUMMARY" && (
        <section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200">
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
                    {column.replaceAll("_", " ")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {rows.length ? rows.map((row, index) => (
                <tr key={`${row.transaction_id || row.donation_id || index}`} className="align-top hover:bg-slate-50">
                  {columns.map((column) => (
                    <td key={column} className="max-w-xs whitespace-nowrap px-5 py-4 text-sm text-slate-700">
                      {String(row[column] ?? "—")}
                    </td>
                  ))}
                </tr>
              )) : (
                <tr><td colSpan={Math.max(columns.length, 1)} className="px-5 py-12 text-center text-sm text-slate-500">No records match this report range.</td></tr>
              )}
            </tbody>
          </table>
        </section>
      )}
    </div>
  );
}

export default AdvancedReportsPage;
