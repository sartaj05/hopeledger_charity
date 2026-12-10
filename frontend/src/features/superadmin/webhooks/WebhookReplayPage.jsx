import { useEffect, useState } from "react";
import { Play, RefreshCw, ShieldCheck } from "lucide-react";

import axiosInstance from "../../../api/axiosInstance";
import { ConfirmModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function WebhookReplayPage() {
  const [events, setEvents] = useState([]);
  const [target, setTarget] = useState(null);
  const [loading, setLoading] = useState(true);
  const [replaying, setReplaying] = useState(false);
  const [error, setError] = useState("");

  async function loadEvents() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/donations/admin/webhook-replays/");
      setEvents(response.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load webhook events.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadEvents(); }, []);

  async function replayEvent() {
    if (!target) return;
    try {
      setReplaying(true);
      await axiosInstance.post(`/donations/admin/webhook-replays/${target.id}/replay/`);
      setTarget(null);
      await loadEvents();
    } catch (err) {
      setError(err.response?.data?.detail || "Webhook replay failed.");
    } finally {
      setReplaying(false);
    }
  }

  if (loading && !events.length) return <LoadingSpinner text="Loading webhook replay console..." />;
  return <div className="space-y-6"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Payment operations</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Webhook replay console</h1><p className="mt-2 text-sm text-slate-500">Retry failed Razorpay events with stored payloads and idempotency protection.</p></div><button type="button" onClick={loadEvents} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>{error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}<div className="rounded-2xl border border-amber-200 bg-amber-50 px-5 py-4 text-sm font-medium text-amber-800">Only FAILED events can be replayed. Processed, rejected, and in-flight events stay locked.</div><section className="overflow-x-auto rounded-3xl border border-slate-200 bg-white shadow-sm"><table className="min-w-full divide-y divide-slate-200"><thead><tr>{["Event", "Type", "Donation", "Status", "Replays", "Error", "Action"].map((heading) => <th key={heading} className="whitespace-nowrap px-5 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{events.length ? events.map((event) => <tr key={event.id} className="align-top hover:bg-slate-50"><Cell><strong>{event.event_id}</strong><span>{formatDate(event.created_at)}</span></Cell><Cell>{event.event_name}</Cell><Cell>{event.transaction_id || "Unmatched"}</Cell><Cell><span className={`rounded-full px-3 py-1 text-xs font-bold ${event.processing_status === "FAILED" ? "bg-red-50 text-red-700" : "bg-slate-100 text-slate-700"}`}>{event.processing_status}</span></Cell><Cell>{event.replay_count}</Cell><Cell><span className="block max-w-xs whitespace-normal text-xs text-red-700">{event.error_message || "No error message"}</span></Cell><Cell>{event.can_replay ? <button type="button" onClick={() => setTarget(event)} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2 text-xs font-bold text-white hover:bg-blue-800"><Play size={14} /> Replay</button> : <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-400"><ShieldCheck size={14} /> Locked</span>}</Cell></tr>) : <tr><td colSpan="7" className="px-5 py-12 text-center text-sm text-slate-500">No failed or pending webhook events are waiting.</td></tr>}</tbody></table></section><ConfirmModal open={Boolean(target)} title="Replay this Razorpay event?" description={target ? `The stored ${target.event_name} payload for ${target.event_id} will be processed once. A second replay will be blocked after success.` : ""} confirmLabel={replaying ? "Replaying..." : "Replay event"} onCancel={() => setTarget(null)} onConfirm={replayEvent} tone="blue" /></div>;
}

function Cell({ children }) { return <td className="min-w-[130px] px-5 py-4 text-sm text-slate-700"><div className="space-y-1">{children}</div></td>; }
function formatDate(value) { return value ? new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" }) : "N/A"; }

export default WebhookReplayPage;
