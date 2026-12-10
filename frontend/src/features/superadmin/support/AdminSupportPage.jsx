import { AlertTriangle, RefreshCw, Send } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const statuses = ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REJECTED"];

function AdminSupportPage() {
  const [tickets, setTickets] = useState([]);
  const [selectedTicket, setSelectedTicket] = useState(null);
  const [slaReport, setSlaReport] = useState(null);
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(true);
  const [replying, setReplying] = useState(false);
  const [error, setError] = useState("");

  async function loadTickets() {
    try {
      setLoading(true);
      setError("");
      const [response, reportResponse] = await Promise.all([
        axiosInstance.get("/support/admin/"),
        axiosInstance.get("/support/admin/sla-report/"),
      ]);
      const nextTickets = Array.isArray(response.data)
        ? response.data
        : response.data.results || [];
      setTickets(nextTickets);
      setSlaReport(reportResponse.data);
      setSelectedTicket((current) =>
        current ? nextTickets.find((ticket) => ticket.id === current.id) || current : current
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load support tickets.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTickets();
  }, []);

  async function updateStatus(ticket, nextStatus) {
    try {
      const response = await axiosInstance.patch(`/support/admin/${ticket.id}/`, {
        status: nextStatus,
      });
      setTickets((current) => current.map((item) => item.id === ticket.id ? response.data : item));
      setSelectedTicket((current) => current?.id === ticket.id ? response.data : current);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update ticket status.");
    }
  }

  async function assignTicket(ticket, assignedTo) {
    try {
      const response = await axiosInstance.patch(`/support/admin/${ticket.id}/`, {
        assigned_to: assignedTo ? Number(assignedTo) : null,
      });
      setTickets((current) => current.map((item) => item.id === ticket.id ? response.data : item));
      setSelectedTicket((current) => current?.id === ticket.id ? response.data : current);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to assign ticket.");
    }
  }

  async function submitReply(event) {
    event.preventDefault();
    if (!selectedTicket || !reply.trim()) return;

    try {
      setReplying(true);
      setError("");
      await axiosInstance.post(`/support/${selectedTicket.id}/reply/`, { body: reply.trim() });
      setReply("");
      await loadTickets();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to send the reply.");
    } finally {
      setReplying(false);
    }
  }

  if (loading) return <LoadingSpinner text="Loading support tickets..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">SuperAdmin</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Support & grievances</h1>
          <p className="mt-2 text-sm text-slate-500">Review complaints, assign officers, reply to requesters, and track grievance SLAs.</p>
        </div>
        <button type="button" onClick={loadTickets} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={16} /> Refresh</button>
      </div>

      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">{error}</div>}

      <section className="grid gap-4 md:grid-cols-5">
        <Metric label="Open" value={slaReport?.summary?.open || 0} />
        <Metric label="In progress" value={slaReport?.summary?.in_progress || 0} />
        <Metric label="Resolved" value={slaReport?.summary?.resolved || 0} tone="green" />
        <Metric label="Breached" value={slaReport?.summary?.breached || 0} tone="red" />
        <Metric label="Escalated" value={slaReport?.summary?.escalated || 0} tone="amber" />
      </section>

      <section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200">
          <thead><tr><Head>Ticket</Head><Head>Requester</Head><Head>Category</Head><Head>Priority</Head><Head>Status</Head><Head>SLA</Head><Head>Officer</Head></tr></thead>
          <tbody className="divide-y divide-slate-200">
            {tickets.length === 0 ? (
              <tr><td colSpan="7" className="p-10 text-center text-sm text-slate-500">No support tickets found.</td></tr>
            ) : tickets.map((ticket) => (
              <tr key={ticket.id} className="hover:bg-slate-50">
                <Cell>
                  <button type="button" onClick={() => setSelectedTicket(ticket)} className="text-left">
                    <p className="font-bold text-blue-700 hover:text-blue-900">#{ticket.id} · {ticket.subject}</p>
                    <p className="mt-1 max-w-md text-sm text-slate-500">{ticket.description}</p>
                  </button>
                </Cell>
                <Cell>{ticket.requester_email}</Cell>
                <Cell>{ticket.category}</Cell>
                <Cell>{ticket.priority}</Cell>
                <Cell>
                  <select value={ticket.status} onChange={(event) => updateStatus(ticket, event.target.value)} className="rounded-full border border-slate-300 bg-white px-3 py-2 text-xs font-bold">
                    {statuses.map((status) => <option key={status} value={status}>{status}</option>)}
                  </select>
                </Cell>
                <Cell>
                  <span className={`inline-flex items-center gap-1 rounded-full px-3 py-1 text-xs font-bold ${ticket.sla_status === "ESCALATED" ? "bg-red-100 text-red-800" : ticket.sla_status === "BREACHED" ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"}`}>
                    {ticket.sla_status === "ESCALATED" && <AlertTriangle size={13} />}
                    {ticket.sla_status || "ON_TRACK"}
                  </span>
                  <p className="mt-1 text-xs text-slate-500">{formatDateTime(ticket.sla_due_at)}</p>
                </Cell>
                <Cell>
                  <select value={ticket.assigned_to || ""} onChange={(event) => assignTicket(ticket, event.target.value)} className="max-w-44 rounded-full border border-slate-300 bg-white px-3 py-2 text-xs font-bold">
                    <option value="">Unassigned</option>
                    {(slaReport?.officers || []).map((officer) => <option key={officer.id} value={officer.id}>{officer.email}</option>)}
                  </select>
                </Cell>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {selectedTicket && (
        <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex flex-col justify-between gap-3 border-b border-slate-200 pb-5 sm:flex-row sm:items-start">
            <div>
              <p className="text-xs font-bold uppercase tracking-wide text-blue-700">Ticket #{selectedTicket.id}</p>
              <h2 className="mt-2 text-2xl font-bold text-slate-950">{selectedTicket.subject}</h2>
              <p className="mt-1 text-sm text-slate-500">{selectedTicket.requester_email} · {selectedTicket.status}</p>
            </div>
            <button type="button" onClick={() => setSelectedTicket(null)} className="rounded-full border border-slate-300 px-4 py-2 text-sm font-bold text-slate-600 hover:bg-slate-50">Close thread</button>
          </div>
          <div className="mt-5 rounded-2xl bg-slate-50 p-4 text-sm text-slate-600"><span className="font-bold">SLA due:</span> {formatDateTime(selectedTicket.sla_due_at)} · <span className="font-bold">First response:</span> {formatDateTime(selectedTicket.first_response_at)} · <span className="font-bold">Escalation:</span> {selectedTicket.escalation_level || 0}</div>
          <div className="mt-5 space-y-3">
            <MessageCard message={{ body: selectedTicket.description, author_email: selectedTicket.requester_email, created_at: selectedTicket.created_at }} original />
            {(selectedTicket.messages || []).map((item) => <MessageCard key={item.id} message={item} />)}
          </div>
          <form onSubmit={submitReply} className="mt-6 flex flex-col gap-3 border-t border-slate-200 pt-5 sm:flex-row">
            <input value={reply} onChange={(event) => setReply(event.target.value)} required placeholder="Reply to the requester" className="min-w-0 flex-1 rounded-full border border-slate-300 px-5 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
            <button type="submit" disabled={replying || !reply.trim()} className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"><Send size={16} /> {replying ? "Sending..." : "Send reply"}</button>
          </form>
        </section>
      )}
    </div>
  );
}

function MessageCard({ message, original = false }) {
  return <div className={`rounded-2xl p-4 ${original ? "bg-blue-50" : "bg-slate-50"}`}><div className="flex items-center justify-between gap-3 text-xs font-bold text-slate-500"><span>{message.author_email || "Support team"}</span><span>{formatDateTime(message.created_at)}</span></div><p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-slate-700">{message.body}</p></div>;
}

function Head({ children }) { return <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{children}</th>; }
function Cell({ children }) { return <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">{children}</td>; }
function Metric({ label, value, tone = "blue" }) { const styles = { blue: "bg-blue-50 text-blue-700", green: "bg-emerald-50 text-emerald-700", red: "bg-red-50 text-red-700", amber: "bg-amber-50 text-amber-700" }; return <div className={`rounded-3xl p-5 ${styles[tone]}`}><p className="text-xs font-bold uppercase tracking-wide">{label}</p><p className="mt-2 text-3xl font-black">{value}</p></div>; }
function formatDateTime(value) { return value ? new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "N/A"; }

export default AdminSupportPage;
