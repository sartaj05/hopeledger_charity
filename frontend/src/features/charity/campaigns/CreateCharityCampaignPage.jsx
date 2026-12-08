import {
  ArrowLeft,
  CalendarDays,
  ClipboardList,
  ImagePlus,
  IndianRupee,
  Send,
  Target,
  Type,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";

const initialFormData = {
  title: "",
  description: "",
  goal_amount: "",
  start_date: "",
  end_date: "",
};

function CreateCharityCampaignPage() {
  const navigate = useNavigate();
  const { campaignId } = useParams();
  const isEditing = Boolean(campaignId);

  const [formData, setFormData] = useState(initialFormData);
  const [imageFile, setImageFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [loadingCampaign, setLoadingCampaign] = useState(isEditing);

  useEffect(() => {
    if (!campaignId) return;

    async function loadCampaign() {
      try {
        const response = await axiosInstance.get(`/charities/campaigns/${campaignId}/`);
        const campaign = response.data;
        setFormData({
          title: campaign.title || "",
          description: campaign.description || "",
          goal_amount: campaign.goal_amount || "",
          start_date: campaign.start_date || "",
          end_date: campaign.end_date || "",
        });
      } catch (err) {
        setError(getApiError(err));
      } finally {
        setLoadingCampaign(false);
      }
    }

    loadCampaign();
  }, [campaignId]);

  function handleChange(event) {
    const { name, value, type, checked } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  function handleImageChange(event) {
    setImageFile(event.target.files?.[0] || null);
  }

  function getApiError(err) {
    const data = err.response?.data;

    if (!data) {
      return "Unable to create campaign.";
    }

    if (typeof data === "string") {
      return data;
    }

    if (data.detail) {
      return data.detail;
    }

    if (data.message) {
      return data.message;
    }

    const firstKey = Object.keys(data)[0];

    if (firstKey && Array.isArray(data[firstKey])) {
      return data[firstKey][0];
    }

    if (firstKey && typeof data[firstKey] === "string") {
      return data[firstKey];
    }

    return "Unable to create campaign. Please check your details.";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const payload = new FormData();
      payload.append("title", formData.title);
      payload.append("description", formData.description);
      payload.append("goal_amount", Number(formData.goal_amount).toFixed(2));
      if (formData.start_date) payload.append("start_date", formData.start_date);
      if (formData.end_date) payload.append("end_date", formData.end_date);
      if (imageFile) payload.append("image", imageFile);

      const request = isEditing
        ? axiosInstance.patch(`/charities/campaigns/${campaignId}/`, payload, {
            headers: { "Content-Type": "multipart/form-data" },
          })
        : axiosInstance.post("/charities/campaigns/", payload, {
            headers: { "Content-Type": "multipart/form-data" },
          });

      await request;

      navigate("/charity/campaigns");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  if (loadingCampaign) {
    return <div className="rounded-3xl border border-slate-200 bg-white p-10 text-center text-sm font-bold text-slate-600">Loading campaign...</div>;
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link
        to="/charity/campaigns"
        className="inline-flex items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-slate-600 ring-1 ring-slate-200 hover:text-blue-700"
      >
        <ArrowLeft size={16} />
        Back to campaigns
      </Link>

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-8">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <ClipboardList size={28} />
          </div>

          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Create Campaign
          </p>

          <h1 className="mt-3 text-3xl font-bold text-slate-950">
            {isEditing ? "Edit charity campaign" : "Create charity campaign"}
          </h1>

          <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
            Create a donation campaign for your approved charity organization.
            If backend blocks this, your charity profile is probably not
            approved yet. The gatekeeping goblin is doing its job.
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <InputWithIcon
            label="Campaign Title"
            icon={Type}
            name="title"
            value={formData.title}
            onChange={handleChange}
            required
            placeholder="Food support for 100 families"
          />

          <InputWithIcon
            label="Goal Amount"
            icon={IndianRupee}
            type="number"
            name="goal_amount"
            min="1"
            value={formData.goal_amount}
            onChange={handleChange}
            required
            placeholder="50000"
          />

          <div className="grid gap-5 md:grid-cols-2">
            <InputWithIcon
              label="Start Date"
              icon={CalendarDays}
              type="date"
              name="start_date"
              value={formData.start_date}
              onChange={handleChange}
            />
            <InputWithIcon
              label="End Date"
              icon={CalendarDays}
              type="date"
              name="end_date"
              value={formData.end_date}
              onChange={handleChange}
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Campaign Description
            </label>

            <textarea
              name="description"
              value={formData.description}
              onChange={handleChange}
              required
              rows={6}
              placeholder="Explain campaign purpose, who will benefit, and how funds will be used..."
              className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <label className="block rounded-2xl border border-slate-200 bg-[#f8fbff] p-4 text-sm font-bold text-slate-700">
            <span className="flex items-center gap-2"><ImagePlus size={17} className="text-blue-700" /> Cover image</span>
            <input type="file" accept=".jpg,.jpeg,.png,.webp" onChange={handleImageChange} className="mt-3 block w-full text-sm font-medium text-slate-600 file:mr-3 file:rounded-full file:border-0 file:bg-blue-50 file:px-4 file:py-2 file:font-bold file:text-blue-700" />
            <span className="mt-2 block text-xs font-medium text-slate-500">Optional JPG, PNG, or WEBP image up to 5 MB.</span>
          </label>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-4 text-sm font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-blue-300"
          >
            {loading ? (isEditing ? "Saving Campaign..." : "Creating Campaign...") : isEditing ? "Save Campaign" : "Create Campaign"}
            {!loading && <Send size={17} />}
          </button>
        </form>
      </section>

      <section className="rounded-[2rem] border border-blue-100 bg-blue-50 p-6">
        <div className="flex items-start gap-3">
          <div className="rounded-2xl bg-white p-3 text-blue-700">
            <Target size={22} />
          </div>

          <div>
            <h2 className="text-base font-bold text-slate-950">
              Campaign approval note
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-600">
              In this step, campaigns are created by approved charity users.
              Later we can add SuperAdmin campaign verification also, because
              apparently trust systems need seventeen checkpoints to stop chaos.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}

function InputWithIcon({ label, icon: Icon, type = "text", ...props }) {
  return (
    <div>
      <label className="mb-2 block text-sm font-bold text-slate-700">
        {label}
      </label>

      <div className="relative">
        <Icon
          size={18}
          className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
        />

        <input
          type={type}
          className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          {...props}
        />
      </div>
    </div>
  );
}

export default CreateCharityCampaignPage;
