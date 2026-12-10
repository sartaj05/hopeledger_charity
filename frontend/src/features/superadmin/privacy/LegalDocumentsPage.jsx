import { Edit3, FileText, Plus, RefreshCw, Send } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const blankDocument = {
  slug: "privacy",
  version: "2026-12",
  title: "Privacy notice",
  summary: "",
  sections: [{ heading: "Overview", body: "" }],
};

function LegalDocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [form, setForm] = useState(blankDocument);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function loadDocuments() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/accounts/admin/legal/");
      setDocuments(response.data.results || response.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to load legal documents.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  function updateSection(index, field, value) {
    setForm((current) => ({
      ...current,
      sections: current.sections.map((section, sectionIndex) => sectionIndex === index ? { ...section, [field]: value } : section),
    }));
  }

  async function save(event) {
    event.preventDefault();
    try {
      setSaving(true);
      setError("");
      setMessage("");
      if (editingId) {
        await axiosInstance.patch(`/accounts/admin/legal/${editingId}/`, form);
      } else {
        await axiosInstance.post("/accounts/admin/legal/", form);
      }
      setForm(blankDocument);
      setEditingId(null);
      setMessage("Legal document draft saved.");
      await loadDocuments();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to save the legal document.");
    } finally {
      setSaving(false);
    }
  }

  async function publish(document) {
    try {
      setError("");
      await axiosInstance.post(`/accounts/admin/legal/${document.id}/publish/`);
      setMessage(`${document.title} v${document.version} is now published.`);
      await loadDocuments();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to publish the legal document.");
    }
  }

  function edit(document) {
    setEditingId(document.id);
    setForm({
      slug: document.slug,
      version: document.version,
      title: document.title,
      summary: document.summary,
      sections: document.sections?.length ? document.sections : blankDocument.sections,
    });
  }

  if (loading && documents.length === 0) return <LoadingSpinner text="Loading legal documents..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Compliance publishing</p><h1 className="mt-2 text-3xl font-bold text-slate-950">Legal documents</h1><p className="mt-2 text-sm leading-6 text-slate-500">Draft and publish versioned Privacy, Terms, Refund, and Grievance documents for all public clients.</p></div><button type="button" onClick={loadDocuments} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700"><RefreshCw size={17} /> Refresh</button></div>
      {message && <div className="rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">{message}</div>}
      {error && <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</div>}
      <form onSubmit={save} className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"><div className="flex items-center justify-between gap-3"><h2 className="flex items-center gap-2 text-xl font-bold text-slate-950"><FileText size={19} /> {editingId ? "Edit document draft" : "Create document draft"}</h2>{editingId && <button type="button" onClick={() => { setEditingId(null); setForm(blankDocument); }} className="text-sm font-bold text-slate-500">Cancel edit</button>}</div><div className="mt-5 grid gap-4 md:grid-cols-2"><input required value={form.slug} onChange={(event) => setForm({ ...form, slug: event.target.value })} placeholder="Slug: privacy" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm" /><input required value={form.version} onChange={(event) => setForm({ ...form, version: event.target.value })} placeholder="Version: 2026-12" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm" /><input required value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} placeholder="Title" className="rounded-2xl border border-slate-300 px-4 py-3 text-sm md:col-span-2" /></div><textarea required value={form.summary} onChange={(event) => setForm({ ...form, summary: event.target.value })} placeholder="Plain-language summary" className="mt-4 min-h-24 w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm" /><div className="mt-4 space-y-3">{form.sections.map((section, index) => <div key={index} className="grid gap-3 rounded-2xl bg-slate-50 p-4 md:grid-cols-2"><input required value={section.heading} onChange={(event) => updateSection(index, "heading", event.target.value)} placeholder="Section heading" className="rounded-xl border border-slate-300 px-3 py-2.5 text-sm" /><textarea required value={section.body} onChange={(event) => updateSection(index, "body", event.target.value)} placeholder="Section body" className="min-h-24 rounded-xl border border-slate-300 px-3 py-2.5 text-sm" /></div>)}</div><button type="button" onClick={() => setForm({ ...form, sections: [...form.sections, { heading: "", body: "" }] })} className="mt-4 inline-flex items-center gap-2 text-sm font-bold text-blue-700"><Plus size={16} /> Add section</button><div><button type="submit" disabled={saving} className="mt-5 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white disabled:bg-blue-300">{saving ? "Saving..." : "Save draft"}</button></div></form>
      <section className="space-y-4">{documents.length === 0 ? <div className="rounded-3xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">No legal drafts exist yet.</div> : documents.map((document) => <article key={document.id} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm"><div className="flex flex-col justify-between gap-4 md:flex-row md:items-start"><div><p className="text-lg font-bold text-slate-950">{document.title}</p><p className="mt-1 text-sm text-slate-500">/{document.slug} · version {document.version}</p></div><span className={`rounded-full px-3 py-1 text-xs font-bold ${document.status === "PUBLISHED" ? "bg-emerald-100 text-emerald-800" : document.status === "ARCHIVED" ? "bg-slate-200 text-slate-700" : "bg-amber-100 text-amber-800"}`}>{document.status}</span></div><p className="mt-4 text-sm leading-6 text-slate-600">{document.summary}</p><div className="mt-4 flex flex-wrap gap-3"><button type="button" onClick={() => edit(document)} className="inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2.5 text-sm font-bold text-slate-700"><Edit3 size={15} /> Edit</button>{document.status !== "PUBLISHED" && <button type="button" onClick={() => publish(document)} className="inline-flex items-center gap-2 rounded-full bg-emerald-600 px-4 py-2.5 text-sm font-bold text-white"><Send size={15} /> Publish</button>}</div></article>)}</section>
    </div>
  );
}

export default LegalDocumentsPage;
