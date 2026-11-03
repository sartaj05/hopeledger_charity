import { RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const statuses = ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REJECTED"];

function AdminSupportPage() {
  const [tickets, setTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadTickets() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/support/admin/");
      setTickets(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch {
      setError("Unable to load support tickets.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadTickets(); }, []);

  async function updateStatus(ticket, status) {
    try {
      await axiosInstance.patch(`/support/admin/${ticket.id}/`, { status });
      setTickets((current) => current.map((item) => item.id === ticket.id ? { ...item, status } : item));
    } catch {
      setError("Unable to update ticket status.");
    }
  }

  if (loading) return <LoadingSpinner text="Loading support tickets..." />;

  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">SuperAdmin</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Support & grievances</h1><p className="mt-2 text-sm text-slate-500">Review complaints, payment issues, fraud reports, and appeals.</p></div><button onClick={loadTickets} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700"><RefreshCw size={16} /> Refresh</button></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">{error}</div>}<section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr><Head>Ticket</Head><Head>Requester</Head><Head>Category</Head><Head>Priority</Head><Head>Status</Head></tr></thead><tbody className="divide-y divide-slate-200">{tickets.length === 0 ? <tr><td colSpan="5" className="p-10 text-center text-sm text-slate-500">No support tickets found.</td></tr> : tickets.map((ticket) => <tr key={ticket.id}><Cell><p className="font-bold text-slate-950">#{ticket.id} · {ticket.subject}</p><p className="mt-1 max-w-md text-sm text-slate-500">{ticket.description}</p></Cell><Cell>{ticket.requester_email}</Cell><Cell>{ticket.category}</Cell><Cell>{ticket.priority}</Cell><Cell><select value={ticket.status} onChange={(event) => updateStatus(ticket, event.target.value)} className="rounded-full border border-slate-300 bg-white px-3 py-2 text-xs font-bold"><option value={ticket.status}>{ticket.status}</option>{statuses.filter((status) => status !== ticket.status).map((status) => <option key={status} value={status}>{status}</option>)}</select></Cell></tr>)}</tbody></table></section></div>;
}

function Head({ children }) { return <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{children}</th>; }
function Cell({ children }) { return <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">{children}</td>; }

export default AdminSupportPage;
