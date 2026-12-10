import { LifeBuoy, MessageCircle, RefreshCw, Send } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

const categories = [
  "PAYMENT",
  "FRAUD",
  "ACCOUNT",
  "DOCUMENT",
  "CHARITY",
  "HELP_REQUEST",
  "OTHER",
];

const emptyForm = {
  category: "OTHER",
  subject: "",
  description: "",
  priority: "MEDIUM",
};

function UserSupportPage() {
  const [tickets, setTickets] = useState([]);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [form, setForm] = useState(emptyForm);
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [replying, setReplying] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadTickets() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/support/my/");
      setTickets(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load your support tickets.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTickets();
  }, []);

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function openTicket(ticket) {
    try {
      setDetailLoading(true);
      setError("");
      const response = await axiosInstance.get(`/support/my/${ticket.id}/`);
      setSelectedTicket(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load this conversation.");
    } finally {
      setDetailLoading(false);
    }
  }

  async function submitTicket(event) {
    event.preventDefault();
    try {
      setSubmitting(true);
      setError("");
      await axiosInstance.post("/support/my/", form);
      setForm(emptyForm);
      setMessage("Support ticket submitted successfully.");
      await loadTickets();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to submit support ticket.");
    } finally {
      setSubmitting(false);
    }
  }

  async function submitReply(event) {
    event.preventDefault();
    if (!selectedTicket || !reply.trim()) return;

    try {
      setReplying(true);
      setError("");
      await axiosInstance.post(`/support/${selectedTicket.id}/reply/`, {
        body: reply.trim(),
      });
      setReply("");
      await openTicket(selectedTicket);
      await loadTickets();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to send your reply.");
    } finally {
      setReplying(false);
    }
  }

  if (loading) return <LoadingSpinner text="Loading support center..." />;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Support
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Help & grievance center
          </h1>
          <p className="mt-2 text-sm text-slate-500">
            Report an issue, follow replies, and keep the full conversation in one place.
          </p>
        </div>
        <button
          type="button"
          onClick={loadTickets}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {message && <Notice tone="success">{message}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}

      <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <form onSubmit={submitTicket} className="space-y-5 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-3">
            <div className="rounded-2xl bg-blue-50 p-3 text-blue-700"><LifeBuoy size={24} /></div>
            <h2 className="text-xl font-bold text-slate-950">Create a ticket</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Category" name="category" value={form.category} onChange={updateField} options={categories} />
            <Select label="Priority" name="priority" value={form.priority} onChange={updateField} options={["LOW", "MEDIUM", "HIGH"]} />
          </div>
          <Field label="Subject" name="subject" value={form.subject} onChange={updateField} required placeholder="Short subject" />
          <label className="block text-sm font-bold text-slate-700">
            Description
            <textarea
              required
              name="description"
              value={form.description}
              onChange={updateField}
              rows={6}
              placeholder="Explain the issue with a transaction ID or request ID when available."
              className="mt-2 w-full rounded-2xl border border-slate-300 p-4 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </label>
          <button disabled={submitting} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:opacity-60">
            <Send size={16} /> {submitting ? "Submitting..." : "Submit ticket"}
          </button>
        </form>

        <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
            <h2 className="text-lg font-bold text-slate-950">Your tickets</h2>
            <p className="mt-1 text-sm text-slate-500">Select a ticket to view and continue the conversation.</p>
          </div>
          <div className="divide-y divide-slate-200">
            {tickets.length === 0 ? (
              <p className="p-8 text-center text-sm text-slate-500">No support tickets yet.</p>
            ) : tickets.map((ticket) => (
              <button
                key={ticket.id}
                type="button"
                onClick={() => openTicket(ticket)}
                className="flex w-full items-start justify-between gap-4 p-5 text-left hover:bg-slate-50"
              >
                <div className="min-w-0">
                  <p className="truncate font-bold text-slate-950">#{ticket.id} · {ticket.subject}</p>
                  <p className="mt-1 text-sm text-slate-500">{ticket.category} · {ticket.priority} · SLA {ticket.sla_status || "ON_TRACK"}</p>
                  <p className="mt-2 line-clamp-2 text-sm text-slate-600">{ticket.description}</p>
                </div>
                <span className="shrink-0 rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">{ticket.status}</span>
              </button>
            ))}
          </div>
        </section>
      </div>

      {detailLoading && <LoadingSpinner text="Loading conversation..." />}
      {selectedTicket && !detailLoading && (
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-col justify-between gap-3 border-b border-slate-200 pb-5 sm:flex-row sm:items-start">
            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-blue-700">Ticket #{selectedTicket.id}</p>
              <h2 className="mt-2 text-2xl font-bold text-slate-950">{selectedTicket.subject}</h2>
              <p className="mt-1 text-sm text-slate-500">{selectedTicket.category} · {selectedTicket.priority} · {selectedTicket.status} · SLA {selectedTicket.sla_status || "ON_TRACK"}</p>
            </div>
            <button type="button" onClick={() => setSelectedTicket(null)} className="rounded-full border border-slate-300 px-4 py-2 text-sm font-bold text-slate-600 hover:bg-slate-50">Close</button>
          </div>

          <div className="mt-5 space-y-3">
            <MessageCard message={{ body: selectedTicket.description, author_email: "You", created_at: selectedTicket.created_at }} original />
            {(selectedTicket.messages || []).map((item) => <MessageCard key={item.id} message={item} />)}
          </div>

          <form onSubmit={submitReply} className="mt-6 flex flex-col gap-3 border-t border-slate-200 pt-5 sm:flex-row">
            <input
              value={reply}
              onChange={(event) => setReply(event.target.value)}
              required
              placeholder="Write a reply to support"
              className="min-w-0 flex-1 rounded-full border border-slate-300 px-5 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
            <button type="submit" disabled={replying || !reply.trim()} className="inline-flex items-center justify-center gap-2 rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white hover:bg-slate-800 disabled:bg-slate-300">
              <MessageCircle size={16} /> {replying ? "Sending..." : "Reply"}
            </button>
          </form>
        </section>
      )}
    </div>
  );
}

function MessageCard({ message, original = false }) {
  return (
    <div className={`rounded-2xl p-4 ${original ? "bg-blue-50" : "bg-slate-50"}`}>
      <div className="flex items-center justify-between gap-3 text-xs font-bold text-slate-500">
        <span>{message.author_email || "Support team"}</span>
        <span>{formatDateTime(message.created_at)}</span>
      </div>
      <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">{message.body}</p>
    </div>
  );
}

function Field({ label, ...props }) {
  return <label className="block text-sm font-bold text-slate-700">{label}<input {...props} className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" /></label>;
}

function Select({ label, options, ...props }) {
  return <label className="block text-sm font-bold text-slate-700">{label}<select {...props} className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100">{options.map((option) => <option key={option} value={option}>{option.replaceAll("_", " ")}</option>)}</select></label>;
}

function Notice({ tone, children }) {
  const styles = tone === "success" ? "border-teal-200 bg-teal-50 text-teal-800" : "border-red-200 bg-red-50 text-red-700";
  return <div className={`rounded-2xl border px-4 py-3 text-sm font-medium ${styles}`}>{children}</div>;
}

function formatDateTime(value) {
  if (!value) return "N/A";
  return new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
}

export default UserSupportPage;
