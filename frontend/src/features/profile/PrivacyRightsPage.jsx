import { useEffect, useState } from "react";
import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function PrivacyRightsPage() {
  const [settings, setSettings] = useState(null);
  const [requests, setRequests] = useState([]);
  const [requestType, setRequestType] = useState("ACCESS");
  const [details, setDetails] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      setLoading(true);
      const [privacyResponse, requestsResponse] = await Promise.all([
        axiosInstance.get("/accounts/privacy/"),
        axiosInstance.get("/accounts/data-rights/"),
      ]);
      setSettings(privacyResponse.data);
      setRequests(requestsResponse.data.results || requestsResponse.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load privacy controls.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function updateSettings(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      const response = await axiosInstance.patch("/accounts/privacy/", {
        default_donation_anonymous: settings.default_donation_anonymous,
        marketing_opt_in: settings.marketing_opt_in,
        accept_current_policy: true,
      });
      setSettings(response.data);
      setMessage("Privacy preferences saved.");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save privacy preferences.");
    } finally {
      setSaving(false);
    }
  }

  async function submitRequest(event) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setMessage("");
    try {
      await axiosInstance.post("/accounts/data-rights/", {
        request_type: requestType,
        details,
      });
      setDetails("");
      setMessage("Your data-rights request was submitted.");
      await load();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to submit the request.");
    } finally {
      setSaving(false);
    }
  }

  async function downloadExport() {
    const response = await axiosInstance.get("/accounts/data-export/", {
      responseType: "blob",
    });
    const url = URL.createObjectURL(response.data);
    const link = document.createElement("a");
    link.href = url;
    link.download = "hopeledger-personal-data.json";
    link.click();
    URL.revokeObjectURL(url);
  }

  if (loading) return <LoadingSpinner text="Loading privacy controls..." />;

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Privacy</p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">Your data rights</h1>
        <p className="mt-2 text-sm leading-7 text-slate-500">
          Review your choices, download your data, withdraw marketing consent, or submit a deletion/privacy request.
        </p>
      </div>
      {message && <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-800">{message}</div>}
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">{error}</div>}

      <form onSubmit={updateSettings} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-bold text-slate-950">Privacy preferences</h2>
        <label className="mt-5 flex items-center gap-3 text-sm font-semibold text-slate-700">
          <input type="checkbox" checked={settings?.default_donation_anonymous || false} onChange={(event) => setSettings((current) => ({ ...current, default_donation_anonymous: event.target.checked }))} />
          Default new donations to anonymous
        </label>
        <label className="mt-4 flex items-center gap-3 text-sm font-semibold text-slate-700">
          <input type="checkbox" checked={settings?.marketing_opt_in || false} onChange={(event) => setSettings((current) => ({ ...current, marketing_opt_in: event.target.checked }))} />
          Receive optional marketing updates
        </label>
        <div className="mt-5 flex flex-wrap gap-3">
          <button type="submit" disabled={saving} className="rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white disabled:opacity-60">{saving ? "Saving..." : "Save preferences"}</button>
          <button type="button" onClick={downloadExport} className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700">Download my data</button>
        </div>
        <p className="mt-4 text-xs text-slate-500">Policy version accepted: {settings?.privacy_policy_version || "Not accepted"}</p>
      </form>

      <form onSubmit={submitRequest} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-bold text-slate-950">Submit a privacy request</h2>
        <select value={requestType} onChange={(event) => setRequestType(event.target.value)} className="mt-5 w-full rounded-xl border border-slate-300 px-4 py-3 text-sm font-semibold text-slate-700">
          <option value="ACCESS">Access my data</option>
          <option value="EXPORT">Export my data</option>
          <option value="RECTIFICATION">Correct my data</option>
          <option value="DELETE_ACCOUNT">Request account deletion</option>
          <option value="WITHDRAW_CONSENT">Withdraw consent</option>
          <option value="COMPLAINT">Privacy complaint</option>
        </select>
        <textarea value={details} onChange={(event) => setDetails(event.target.value)} className="mt-4 min-h-28 w-full rounded-xl border border-slate-300 px-4 py-3 text-sm text-slate-700" placeholder="Tell us what you need..." />
        <button type="submit" disabled={saving} className="mt-4 rounded-full bg-slate-900 px-5 py-3 text-sm font-bold text-white disabled:opacity-60">Submit request</button>
      </form>

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-bold text-slate-950">Request history</h2>
        <div className="mt-4 space-y-3">
          {requests.length === 0 ? <p className="text-sm text-slate-500">No privacy requests yet.</p> : requests.map((request) => <div key={request.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-slate-50 px-4 py-3 text-sm"><span className="font-bold text-slate-800">{request.request_type}</span><span className="text-slate-500">{request.status}</span></div>)}
        </div>
      </section>
    </div>
  );
}

export default PrivacyRightsPage;
