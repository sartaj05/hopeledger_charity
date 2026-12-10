import { Bot, Edit3, RefreshCw, Send } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const blankEntry = {
  intent: "PAYMENT_MODE",
  version: "1.0",
  trigger_keywords: "payment mode, donation mode",
  response_english: "",
  response_hindi: "",
  suggested_actions: "Open a payment support ticket",
  ticket_category: "OTHER",
  ticket_priority: "MEDIUM",
  requires_escalation: false,
  priority: 0,
};

const categories = ["PAYMENT", "FRAUD", "ACCOUNT", "DOCUMENT", "CHARITY", "HELP_REQUEST", "OTHER"];

function toList(value) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

function fromEntry(entry) {
  return {
    intent: entry.intent,
    version: entry.version,
    trigger_keywords: (entry.trigger_keywords || []).join(", "),
    response_english: entry.response_english || "",
    response_hindi: entry.response_hindi || "",
    suggested_actions: (entry.suggested_actions || []).join(", "),
    ticket_category: entry.ticket_category,
    ticket_priority: entry.ticket_priority,
    requires_escalation: entry.requires_escalation,
    priority: entry.priority,
  };
}

function ChatbotKnowledgePage() {
  const [entries, setEntries] = useState([]);
  const [form, setForm] = useState(blankEntry);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadEntries() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/chatbot/admin/knowledge-base/");
      setEntries(response.data.results || response.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load chatbot knowledge entries.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadEntries();
  }, []);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function resetForm() {
    setEditingId(null);
    setForm(blankEntry);
  }

  async function save(event) {
    event.preventDefault();
    try {
      setSaving(true);
      setError("");
      setMessage("");
      const payload = {
        ...form,
        trigger_keywords: toList(form.trigger_keywords),
        suggested_actions: toList(form.suggested_actions),
        priority: Number(form.priority) || 0,
      };
      if (editingId) {
        await axiosInstance.patch(`/chatbot/admin/knowledge-base/${editingId}/`, payload);
      } else {
        await axiosInstance.post("/chatbot/admin/knowledge-base/", payload);
      }
      resetForm();
      setMessage("Chatbot knowledge draft saved.");
      await loadEntries();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save the chatbot knowledge draft.");
    } finally {
      setSaving(false);
    }
  }

  async function publish(entry) {
    try {
      setError("");
      setMessage("");
      await axiosInstance.post(`/chatbot/admin/knowledge-base/${entry.id}/publish/`);
      setMessage(`${entry.intent} v${entry.version} is now live for the support assistant.`);
      await loadEntries();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to publish the chatbot knowledge entry.");
    }
  }

  if (loading && entries.length === 0) return <LoadingSpinner text="Loading chatbot knowledge..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Approved support guidance</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">Chatbot knowledge base</h1>
          <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-500">Manage versioned intents, English and Hindi answers, suggested actions, and escalation rules. Only published entries are used by the chatbot.</p>
        </div>
        <button type="button" onClick={loadEntries} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button>
      </div>
      {message && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">{message}</div>}
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}

      <form onSubmit={save} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center justify-between gap-3"><h2 className="flex items-center gap-2 text-xl font-bold text-slate-950"><Bot size={19} /> {editingId ? "Edit knowledge draft" : "Create knowledge draft"}</h2>{editingId && <button type="button" onClick={resetForm} className="text-sm font-bold text-slate-500">Cancel edit</button>}</div>
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          <input required value={form.intent} onChange={(event) => updateField("intent", event.target.value)} placeholder="Intent slug: PAYMENT_MODE" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm" />
          <input required value={form.version} onChange={(event) => updateField("version", event.target.value)} placeholder="Version: 1.0" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm" />
          <input required value={form.trigger_keywords} onChange={(event) => updateField("trigger_keywords", event.target.value)} placeholder="Keywords, comma separated" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm md:col-span-2" />
          <textarea required value={form.response_english} onChange={(event) => updateField("response_english", event.target.value)} placeholder="Approved English answer" className="min-h-28 rounded-2xl border border-slate-300 px-4 py-3 text-sm" />
          <textarea value={form.response_hindi} onChange={(event) => updateField("response_hindi", event.target.value)} placeholder="Approved Hindi answer (optional fallback to English)" className="min-h-28 rounded-2xl border border-slate-300 px-4 py-3 text-sm" />
          <input value={form.suggested_actions} onChange={(event) => updateField("suggested_actions", event.target.value)} placeholder="Suggested actions, comma separated" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm md:col-span-2" />
          <select value={form.ticket_category} onChange={(event) => updateField("ticket_category", event.target.value)} className="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm">{categories.map((category) => <option key={category} value={category}>{category}</option>)}</select>
          <select value={form.ticket_priority} onChange={(event) => updateField("ticket_priority", event.target.value)} className="rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm"><option value="LOW">Low priority</option><option value="MEDIUM">Medium priority</option><option value="HIGH">High priority</option></select>
          <label className="flex items-center gap-3 rounded-2xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-700"><input type="checkbox" checked={form.requires_escalation} onChange={(event) => updateField("requires_escalation", event.target.checked)} /> Map chatbot escalations to this category</label>
          <input type="number" min="0" max="1000" value={form.priority} onChange={(event) => updateField("priority", event.target.value)} placeholder="Match priority" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm" />
        </div>
        <button type="submit" disabled={saving} className="mt-5 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white disabled:bg-blue-300">{saving ? "Saving..." : "Save draft"}</button>
      </form>

      <section className="space-y-4">
        {entries.length === 0 ? <div className="rounded-3xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">No knowledge entries exist yet.</div> : entries.map((entry) => (
          <article key={entry.id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start"><div><p className="text-lg font-bold text-slate-950">{entry.intent} <span className="text-sm font-semibold text-slate-500">v{entry.version}</span></p><p className="mt-1 text-sm text-slate-500">{entry.trigger_keywords?.join(", ")}</p></div><span className={`rounded-full px-3 py-1 text-xs font-bold ${entry.status === "PUBLISHED" ? "bg-emerald-100 text-emerald-800" : entry.status === "ARCHIVED" ? "bg-slate-200 text-slate-700" : "bg-amber-100 text-amber-800"}`}>{entry.status}</span></div>
            <p className="mt-4 text-sm leading-6 text-slate-600">{entry.response_english}</p>
            {entry.response_hindi && <p className="mt-2 text-sm leading-6 text-slate-600">{entry.response_hindi}</p>}
            <div className="mt-4 flex flex-wrap gap-3"><button type="button" onClick={() => { setEditingId(entry.id); setForm(fromEntry(entry)); }} className="inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2.5 text-sm font-bold text-slate-700"><Edit3 size={15} /> Edit</button>{entry.status !== "PUBLISHED" && <button type="button" onClick={() => publish(entry)} className="inline-flex items-center gap-2 rounded-full bg-emerald-600 px-4 py-2.5 text-sm font-bold text-white"><Send size={15} /> Publish</button>}</div>
          </article>
        ))}
      </section>
    </div>
  );
}

export default ChatbotKnowledgePage;
