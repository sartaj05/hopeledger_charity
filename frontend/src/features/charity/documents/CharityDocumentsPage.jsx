import { Download, FileCheck, FileUp, RefreshCw, Upload } from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

const documentTypes = [
  "REGISTRATION_CERTIFICATE",
  "PAN_CARD",
  "NGO_DARPAN",
  "TAX_APPROVAL",
  "BANK_PROOF",
  "OTHER",
];

function CharityDocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [form, setForm] = useState({ document_type: "REGISTRATION_CERTIFICATE", title: "", file: null });
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [downloading, setDownloading] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function loadDocuments() {
    try {
      setLoading(true);
      setError("");
      const response = await axiosInstance.get("/charities/verification-documents/");
      setDocuments(Array.isArray(response.data) ? response.data : response.data.results || []);
    } catch (err) {
      setError(err.response?.data?.detail || err.response?.data?.message || "Unable to load verification documents.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadDocuments();
  }, []);

  function updateForm(event) {
    const { name, value, files } = event.target;
    setForm((current) => ({ ...current, [name]: files ? files[0] : value }));
  }

  function getApiError(err) {
    const data = err.response?.data;
    if (!data) return "Unable to upload document.";
    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.message) return data.message;
    const key = Object.keys(data)[0];
    return Array.isArray(data[key]) ? data[key][0] : data[key];
  }

  async function uploadDocument(event) {
    event.preventDefault();
    if (!form.file) {
      setError("Please choose a document first.");
      return;
    }

    const payload = new FormData();
    payload.append("document_type", form.document_type);
    payload.append("title", form.title);
    payload.append("file", form.file);

    try {
      setUploading(true);
      setError("");
      await axiosInstance.post("/charities/verification-documents/", payload, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setForm({ document_type: "REGISTRATION_CERTIFICATE", title: "", file: null });
      event.target.reset();
      setMessage("Verification document uploaded successfully.");
      await loadDocuments();
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setUploading(false);
    }
  }

  async function downloadDocument(document) {
    try {
      setDownloading(document.id);
      const response = await axiosInstance.get(`/charities/verification-documents/${document.id}/download/`, { responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const anchor = window.document.createElement("a");
      anchor.href = url;
      anchor.download = document.title || "charity-document";
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to download this document.");
    } finally {
      setDownloading(null);
    }
  }

  if (loading) return <LoadingSpinner text="Loading verification documents..." />;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Charity verification</p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">KYC document center</h1>
          <p className="mt-2 text-sm text-slate-500">Upload proof, follow every review decision, and replace rejected documents with a clear record.</p>
        </div>
        <button type="button" onClick={loadDocuments} className="inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"><RefreshCw size={16} /> Refresh</button>
      </div>

      {message && <Notice tone="success">{message}</Notice>}
      {error && <Notice tone="error">{error}</Notice>}

      <div className="grid gap-6 lg:grid-cols-[0.8fr_1.2fr]">
        <form onSubmit={uploadDocument} className="space-y-5 rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700"><FileUp size={28} /></div>
          <div><h2 className="text-xl font-bold text-slate-950">Upload a document</h2><p className="mt-2 text-sm leading-6 text-slate-500">Accepted formats: PDF, JPG, JPEG, PNG. Maximum size: 10 MB.</p></div>
          <label className="block text-sm font-bold text-slate-700">Document type<select name="document_type" value={form.document_type} onChange={updateForm} className="mt-2 w-full rounded-2xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100">{documentTypes.map((type) => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}</select></label>
          <label className="block text-sm font-bold text-slate-700">Title<input name="title" value={form.title} onChange={updateForm} required placeholder="Example: Organization PAN" className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" /></label>
          <label className="block text-sm font-bold text-slate-700">File<input type="file" name="file" onChange={updateForm} accept=".pdf,.jpg,.jpeg,.png" required className="mt-2 w-full rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-4 py-4 text-sm file:mr-4 file:rounded-full file:border-0 file:bg-blue-700 file:px-4 file:py-2 file:font-bold file:text-white" /></label>
          <button type="submit" disabled={uploading} className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"><Upload size={17} /> {uploading ? "Uploading..." : "Upload document"}</button>
        </form>

        <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-200 bg-slate-50 px-6 py-4"><h2 className="text-lg font-bold text-slate-950">Submitted documents</h2><p className="mt-1 text-sm text-slate-500">Reviewers can see these documents during charity approval.</p></div>
          <div className="divide-y divide-slate-200">
            {documents.length === 0 ? <div className="p-10 text-center"><FileCheck className="mx-auto text-slate-300" size={48} /><p className="mt-4 text-sm text-slate-500">No verification documents uploaded yet.</p></div> : documents.map((document) => <DocumentRow key={document.id} document={document} onDownload={downloadDocument} downloading={downloading === document.id} />)}
          </div>
        </section>
      </div>
    </div>
  );
}

function DocumentRow({ document, onDownload, downloading }) {
  const statusStyles = { VERIFIED: "bg-teal-50 text-teal-700", REJECTED: "bg-red-50 text-red-700", PENDING: "bg-amber-50 text-amber-700" };
  return <div className="p-5"><div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start"><div><p className="font-bold text-slate-950">{document.title}</p><p className="mt-1 text-xs font-bold uppercase tracking-wide text-slate-500">{document.document_type?.replaceAll("_", " ")}</p></div><span className={`w-fit rounded-full px-3 py-1 text-xs font-bold ${statusStyles[document.review_status] || "bg-slate-100 text-slate-700"}`}>{document.review_status}</span></div>{document.rejection_reason && <p className="mt-3 rounded-2xl bg-red-50 p-3 text-sm text-red-700">Reason: {document.rejection_reason}</p>}<button type="button" onClick={() => onDownload(document)} disabled={downloading} className="mt-4 inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-50"><Download size={16} /> {downloading ? "Downloading..." : "Download"}</button></div>;
}

function Notice({ tone, children }) { const styles = tone === "success" ? "border-teal-200 bg-teal-50 text-teal-800" : "border-red-200 bg-red-50 text-red-700"; return <div className={`rounded-2xl border px-4 py-3 text-sm font-medium ${styles}`}>{children}</div>; }

export default CharityDocumentsPage;
