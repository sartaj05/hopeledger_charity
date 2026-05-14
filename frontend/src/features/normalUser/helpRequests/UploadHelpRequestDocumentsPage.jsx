import { useState } from "react";
import { ArrowLeft, FileUp, Upload } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";

const documentTypes = [
  "ID_PROOF",
  "MEDICAL_BILL",
  "EDUCATION_PROOF",
  "INCOME_PROOF",
  "OTHER",
];

function UploadHelpRequestDocumentsPage() {
  const { requestId } = useParams();
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    document_type: "OTHER",
    title: "",
    file: null,
  });

  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  function handleChange(event) {
    const { name, value, files } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: files ? files[0] : value,
    }));
  }

  function getApiError(err) {
    const data = err.response?.data;

    if (!data) return "Unable to upload document.";
    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.message) return data.message;
    if (data.file) return data.file[0];
    if (data.title) return data.title[0];
    if (data.document_type) return data.document_type[0];

    return "Unable to upload document.";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!formData.file) {
      setError("Please select a file.");
      return;
    }

    setLoading(true);

    try {
      const payload = new FormData();

      payload.append("document_type", formData.document_type);
      payload.append("title", formData.title);
      payload.append("file", formData.file);

      await axiosInstance.post(
        `/help-requests/my/${requestId}/documents/upload/`,
        payload,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
        }
      );

      setSuccess("Document uploaded successfully.");
      setFormData({
        document_type: "OTHER",
        title: "",
        file: null,
      });

      event.target.reset();
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <Link
        to="/user/help-requests"
        className="inline-flex items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-slate-600 ring-1 ring-slate-200 hover:text-emerald-700"
      >
        <ArrowLeft size={16} />
        Back to requests
      </Link>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-8">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
            <FileUp size={28} />
          </div>

          <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
            Documents
          </p>

          <h1 className="mt-3 text-3xl font-bold text-slate-950">
            Upload supporting document
          </h1>

          <p className="mt-3 text-sm leading-7 text-slate-500">
            Upload proof for help request #{requestId}. Allowed files: PDF, JPG,
            JPEG, PNG. Max size 5 MB.
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}

        {success && (
          <div className="mb-5 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700">
            {success}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Document Type
            </label>
            <select
              name="document_type"
              value={formData.document_type}
              onChange={handleChange}
              className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
            >
              {documentTypes.map((type) => (
                <option key={type} value={type}>
                  {type}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Document Title
            </label>
            <input
              type="text"
              name="title"
              value={formData.title}
              onChange={handleChange}
              required
              placeholder="Example: Hospital bill"
              className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none focus:border-emerald-600 focus:ring-4 focus:ring-emerald-100"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              File
            </label>
            <input
              type="file"
              name="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={handleChange}
              required
              className="w-full rounded-2xl border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm font-medium text-slate-700 outline-none file:mr-4 file:rounded-full file:border-0 file:bg-emerald-700 file:px-4 file:py-2 file:text-sm file:font-bold file:text-white hover:bg-slate-100"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-emerald-700 px-6 py-4 text-sm font-bold text-white hover:bg-emerald-800 disabled:bg-emerald-300"
          >
            {loading ? "Uploading..." : "Upload Document"}
            <Upload size={17} />
          </button>
        </form>

        <button
          type="button"
          onClick={() => navigate("/user/help-requests")}
          className="mt-4 w-full rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          Done, go to my requests
        </button>
      </div>
    </div>
  );
}

export default UploadHelpRequestDocumentsPage;