import {
  BadgeCheck,
  Building2,
  ClipboardList,
  HandCoins,
  PlusCircle,
  RefreshCw,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CharityDashboardPage() {
  const [charity, setCharity] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchDashboardData() {
    try {
      setLoading(true);
      setError("");

      const [charityResponse, campaignResponse] = await Promise.allSettled([
        axiosInstance.get("/charities/me/"),
        axiosInstance.get("/charities/campaigns/"),
      ]);

      if (charityResponse.status === "fulfilled") {
        setCharity(charityResponse.value.data);
      } else {
        setCharity(null);
      }

      if (campaignResponse.status === "fulfilled") {
        const data = campaignResponse.value.data;

        if (Array.isArray(data)) {
          setCampaigns(data);
        } else if (Array.isArray(data.results)) {
          setCampaigns(data.results);
        } else if (Array.isArray(data.campaigns)) {
          setCampaigns(data.campaigns);
        } else {
          setCampaigns([]);
        }
      } else {
        setCampaigns([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load charity dashboard."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading) {
    return <LoadingSpinner text="Loading charity dashboard..." />;
  }

  const approvalStatus = charity?.verification_status || "PROFILE_NOT_SUBMITTED";

  const totalGoal = campaigns.reduce(
    (sum, item) => sum + Number(item.goal_amount || 0),
    0
  );

  const totalReceived = campaigns.reduce(
    (sum, item) => sum + Number(item.received_amount || 0),
    0
  );

  const activeCampaigns = campaigns.filter((item) => item.is_active).length;

  return (
    <div className="space-y-8">
      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Charity Panel
            </p>

            <h1 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
              Manage your charity organization.
            </h1>

            <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
              Submit charity profile, create donation campaigns, and track
              received donation progress from one dashboard. Astonishingly,
              software doing useful things.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link
                to="/charity/profile"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
              >
                <BadgeCheck size={18} />
                Check Registration Status
              </Link>

              <Link
                to="/charity/campaigns/create"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <PlusCircle size={18} />
                Create Campaign
              </Link>

              <button
                type="button"
                onClick={fetchDashboardData}
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <RefreshCw size={18} />
                Refresh
              </button>
            </div>
          </div>

          <StatusPanel charity={charity} status={approvalStatus} />
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Approval Status"
          value={formatStatus(approvalStatus)}
          icon={BadgeCheck}
        />
        <StatCard
          title="Campaigns"
          value={campaigns.length}
          subtitle={`${activeCampaigns} active`}
          icon={ClipboardList}
        />
        <StatCard
          title="Goal Amount"
          value={`₹${totalGoal.toFixed(2)}`}
          icon={HandCoins}
        />
        <StatCard
          title="Received"
          value={`₹${totalReceived.toFixed(2)}`}
          icon={Building2}
        />
      </section>

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <h2 className="text-xl font-bold text-slate-950">
              Recent Campaigns
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Latest campaigns created by your charity.
            </p>
          </div>

          <Link
            to="/charity/campaigns"
            className="inline-flex items-center justify-center rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            View All
          </Link>
        </div>

        {campaigns.length === 0 ? (
          <div className="mt-6 rounded-3xl bg-[#f8fbff] p-8 text-center">
            <ClipboardList className="mx-auto text-slate-300" size={46} />

            <h3 className="mt-4 text-lg font-bold text-slate-950">
              No campaigns yet
            </h3>

            <p className="mt-2 text-sm text-slate-500">
              Create your first charity campaign after your profile setup.
            </p>

            <Link
              to="/charity/campaigns/create"
              className="mt-5 inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
            >
              <PlusCircle size={17} />
              Create Campaign
            </Link>
          </div>
        ) : (
          <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {campaigns.slice(0, 3).map((campaign) => (
              <SmallCampaignCard key={campaign.id} campaign={campaign} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function StatusPanel({ charity, status }) {
  const isApproved = status === "APPROVED";

  return (
    <div className="rounded-3xl bg-[#f8fbff] p-6">
      <div
        className={`flex h-14 w-14 items-center justify-center rounded-2xl ${
          isApproved ? "bg-blue-100 text-blue-700" : "bg-amber-100 text-amber-700"
        }`}
      >
        <Building2 size={28} />
      </div>

      <h2 className="mt-5 text-xl font-bold text-slate-950">
        {isApproved ? "Approved charity" : "Approval required"}
      </h2>

      <p className="mt-2 text-sm leading-7 text-slate-600">
        {isApproved
          ? "Your charity profile is approved and ready for campaign operations."
          : "Submit your charity profile and wait for SuperAdmin approval before public trust features are fully enabled."}
      </p>

      {charity && (
        <div className="mt-5 rounded-2xl bg-white p-4">
          <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
            Organization
          </p>
          <p className="mt-1 text-sm font-bold text-slate-950">
            {charity.organization_name || "N/A"}
          </p>
        </div>
      )}
    </div>
  );
}

function StatCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>

      {subtitle && <p className="mt-1 text-sm text-slate-400">{subtitle}</p>}
    </div>
  );
}

function SmallCampaignCard({ campaign }) {
  const goalAmount = Number(campaign.goal_amount || 0);
  const receivedAmount = Number(campaign.received_amount || 0);

  const progress = goalAmount
    ? Math.min(Math.round((receivedAmount / goalAmount) * 100), 100)
    : 0;

  return (
    <div className="rounded-3xl border border-slate-200 bg-[#f8fbff] p-5">
      <div className="flex items-start justify-between gap-3">
        <h3 className="line-clamp-2 text-base font-bold text-slate-950">
          {campaign.title}
        </h3>

        <span
          className={`rounded-full px-3 py-1 text-xs font-bold ${
            campaign.is_active
              ? "bg-blue-50 text-blue-700"
              : "bg-slate-100 text-slate-600"
          }`}
        >
          {campaign.is_active ? "ACTIVE" : "INACTIVE"}
        </span>
      </div>

      <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-200">
        <div
          className="h-full rounded-full bg-blue-700"
          style={{ width: `${progress}%` }}
        />
      </div>

      <div className="mt-3 flex items-center justify-between text-xs font-bold text-slate-500">
        <span>₹{receivedAmount.toFixed(2)}</span>
        <span>{progress}%</span>
      </div>
    </div>
  );
}

function formatStatus(status) {
  if (!status) {
    return "Not Submitted";
  }

  return status.replaceAll("_", " ");
}

export default CharityDashboardPage;