import { LifeBuoy, Send } from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

const categories = ["PAYMENT", "FRAUD", "ACCOUNT", "DOCUMENT", "CHARITY", "HELP_REQUEST", "OTHER"];

function UserSupportPage() {
  const [tickets, setTickets] = useState([]);
  const [form, setForm] = useState({ category: "OTHER", subject: "", description: "", priority: "MEDIUM" });
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadTickets() {
    try {
      setLoading(true);
      const response = await axiosInstance.get("/support/my/");
      setTickets(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch {
      setError("Unable to load your support tickets.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadTickets(); }, []);

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submitTicket(event) {
    event.preventDefault();
    try {
      setSubmitting(true);
      setError("");
      await axiosInstance.post("/support/my/", form);
      setForm({ category: "OTHER", subject: "", description: "", priority: "MEDIUM" });
      setMessage("Support ticket submitted successfully.");
      await loadTickets();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to submit support ticket.");
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <LoadingSpinner text="Loading support center..." />;

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Support</p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">Help & grievance center</h1>
        <p className="mt-2 text-sm text-slate-500">Report payment issues, fraud, document problems, or account concerns.</p>
      </div>
      {message && <div className="rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm font-medium text-teal-800">{message}</div>}
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">{error}</div>}

      <form onSubmit={submitTicket} className="space-y-5 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-3"><div className="rounded-2xl bg-blue-50 p-3 text-blue-700"><LifeBuoy size={24} /></div><h2 className="text-xl font-bold text-slate-950">Create a support ticket</h2></div>
        <div className="grid gap-4 md:grid-cols-3">
          <Select label="Category" name="category" value={form.category} onChange={updateField} options={categories} />
          <Select label="Priority" name="priority" value={form.priority} onChange={updateField} options={["LOW", "MEDIUM", "HIGH"]} />
          <input required name="subject" value={form.subject} onChange={updateField} placeholder="Short subject" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
        </div>
        <textarea required name="description" value={form.description} onChange={updateField} rows={5} placeholder="Explain the issue with transaction ID or request ID when available..." className="w-full rounded-2xl border border-slate-300 p-4 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
        <button disabled={submitting} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:opacity-60"><Send size={16} />{submitting ? "Submitting..." : "Submit Ticket"}</button>
      </form>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4"><h2 className="text-lg font-bold text-slate-950">Your tickets</h2></div>
        <div className="divide-y divide-slate-200">{tickets.length === 0 ? <p className="p-8 text-center text-sm text-slate-500">No support tickets yet.</p> : tickets.map((ticket) => <div key={ticket.id} className="flex flex-col gap-3 p-5 md:flex-row md:items-center md:justify-between"><div><p className="font-bold text-slate-950">#{ticket.id} · {ticket.subject}</p><p className="mt-1 text-sm text-slate-500">{ticket.category} · {ticket.priority}</p><p className="mt-2 text-sm text-slate-600">{ticket.description}</p></div><span className="w-fit rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">{ticket.status}</span></div>)}</div>
      </section>
    </div>
  );
}

function Select({ label, options, ...props }) { return <label className="block text-sm font-bold text-slate-700">{label}<select {...props} className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 font-medium outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100">{options.map((option) => <option key={option} value={option}>{option.replaceAll("_", " ")}</option>)}</select></label>; }

export default UserSupportPage;
