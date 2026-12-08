import {
  ClipboardList,
  Edit3,
  IndianRupee,
  PlusCircle,
  RefreshCw,
  Search,
  Target,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CharityCampaignsPage() {
  const [campaigns, setCampaigns] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchCampaigns() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/charities/campaigns/");

      const data = response.data;

      if (Array.isArray(data)) {
        setCampaigns(data);
      } else if (Array.isArray(data.results)) {
        setCampaigns(data.results);
      } else if (Array.isArray(data.campaigns)) {
        setCampaigns(data.campaigns);
      } else {
        setCampaigns([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load charity campaigns."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCampaigns();
  }, []);

  const filteredCampaigns = campaigns.filter((campaign) => {
    if (!searchTerm.trim()) {
      return true;
    }

    const value = searchTerm.toLowerCase();

    return (
      campaign.title?.toLowerCase().includes(value) ||
      campaign.description?.toLowerCase().includes(value)
    );
  });

  const totalGoal = campaigns.reduce(
    (sum, item) => sum + Number(item.goal_amount || 0),
    0
  );

  const totalReceived = campaigns.reduce(
    (sum, item) => sum + Number(item.received_amount || 0),
    0
  );

  if (loading) {
    return <LoadingSpinner text="Loading charity campaigns..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Campaigns
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Charity Campaigns
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Manage campaigns created by your charity organization.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={fetchCampaigns}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <Link
            to="/charity/campaigns/create"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-blue-800"
          >
            <PlusCircle size={17} />
            New Campaign
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-3">
        <SummaryCard
          title="Total Campaigns"
          value={campaigns.length}
          icon={ClipboardList}
        />

        <SummaryCard
          title="Goal Amount"
          value={`₹${totalGoal.toFixed(2)}`}
          icon={Target}
        />

        <SummaryCard
          title="Received Amount"
          value={`₹${totalReceived.toFixed(2)}`}
          icon={IndianRupee}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="relative">
          <Search
            size={18}
            className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
          />

          <input
            type="text"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            placeholder="Search campaign title or description..."
            className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          />
        </div>
      </section>

      {filteredCampaigns.length === 0 ? (
        <section className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <ClipboardList className="mx-auto text-slate-300" size={52} />

          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No campaigns found
          </h2>

          <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
            Create your first campaign to start collecting donations for a
            specific cause. The blank page era must end eventually.
          </p>

          <Link
            to="/charity/campaigns/create"
            className="mt-6 inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
          >
            <PlusCircle size={17} />
            Create Campaign
          </Link>
        </section>
      ) : (
        <section className="grid gap-5 xl:grid-cols-2">
          {filteredCampaigns.map((campaign) => (
            <CampaignCard key={campaign.id} campaign={campaign} />
          ))}
        </section>
      )}
    </div>
  );
}

function CampaignCard({ campaign }) {
  const goalAmount = Number(campaign.goal_amount || 0);
  const receivedAmount = Number(campaign.received_amount || 0);

  const progress = goalAmount
    ? Math.min(Math.round((receivedAmount / goalAmount) * 100), 100)
    : 0;

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <ClipboardList size={24} />
          </div>

          <h2 className="text-xl font-bold text-slate-950">
            {campaign.title}
          </h2>

          <p className="mt-2 line-clamp-3 text-sm leading-6 text-slate-500">
            {campaign.description}
          </p>
        </div>

        <StatusBadge isActive={campaign.is_active} />
      </div>

      <div className="mt-6 rounded-2xl bg-[#f8fbff] p-5">
        <div className="flex items-center justify-between">
          <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
            Funding Progress
          </p>

          <p className="text-sm font-bold text-blue-700">{progress}%</p>
        </div>

        <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-200">
          <div
            className="h-full rounded-full bg-blue-700"
            style={{ width: `${progress}%` }}
          />
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <AmountBox label="Goal" value={`₹${goalAmount.toFixed(2)}`} />
          <AmountBox label="Received" value={`₹${receivedAmount.toFixed(2)}`} />
        </div>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2">
        <InfoBox label="Created" value={formatDate(campaign.created_at)} />
        <InfoBox label="Updated" value={formatDate(campaign.updated_at)} />
      </div>

      {["PENDING", "REJECTED"].includes(campaign.status) && (
        <Link
          to={`/charity/campaigns/${campaign.id}/edit`}
          className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-5 py-3 text-sm font-bold text-blue-700 hover:bg-blue-100"
        >
          <Edit3 size={17} />
          Edit and resubmit
        </Link>
      )}
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function StatusBadge({ isActive }) {
  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        isActive ? "bg-blue-50 text-blue-700" : "bg-slate-100 text-slate-600"
      }`}
    >
      {isActive ? "ACTIVE" : "INACTIVE"}
    </span>
  );
}

function AmountBox({ label, value }) {
  return (
    <div className="rounded-2xl bg-white p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 text-sm font-bold text-slate-950">{value}</p>
    </div>
  );
}

function InfoBox({ label, value }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-1 text-sm font-bold text-slate-950">{value}</p>
    </div>
  );
}

function formatDate(value) {
  if (!value) {
    return "N/A";
  }

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default CharityCampaignsPage;
