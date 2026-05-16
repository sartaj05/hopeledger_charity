import {
  Activity,
  Building2,
  ClipboardList,
  HandCoins,
  IndianRupee,
  RefreshCw,
  ShieldCheck,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function SuperAdminDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState(null);
  const [recentActivity, setRecentActivity] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function fetchDashboardData() {
    try {
      setRefreshing(true);
      setError("");

      const [overviewResponse, pendingResponse, activityResponse] =
        await Promise.all([
          axiosInstance.get("/dashboard/overview/"),
          axiosInstance.get("/dashboard/pending-approvals/"),
          axiosInstance.get("/dashboard/recent-activity/?limit=10"),
        ]);

      setOverview(overviewResponse.data.overview || {});
      setPendingApprovals(pendingResponse.data.pending_approvals || {});

      // IMPORTANT:
      // Backend returns recent_activity, not results, activities, or data.
      setRecentActivity(activityResponse.data.recent_activity || []);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load dashboard data."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading) {
    return <LoadingSpinner text="Loading SuperAdmin dashboard..." />;
  }

  if (error) {
    return (
      <div className="rounded-3xl border border-red-200 bg-red-50 p-8">
        <h1 className="text-xl font-bold text-red-700">Dashboard Error</h1>
        <p className="mt-2 text-sm text-red-600">{error}</p>

        <button
          type="button"
          onClick={fetchDashboardData}
          className="mt-5 inline-flex items-center gap-2 rounded-full bg-red-600 px-5 py-3 text-sm font-bold text-white hover:bg-red-700"
        >
          <RefreshCw size={17} />
          Retry
        </button>
      </div>
    );
  }

  const totalUsers = overview?.total_users ?? 0;
  const totalCharityUsers = overview?.total_charity_users ?? 0;
  const approvedCharities = overview?.approved_charities ?? 0;
  const totalHelpRequests = overview?.total_help_requests ?? 0;
  const verifiedHelpRequests = overview?.verified_help_requests ?? 0;
  const totalDonations = overview?.total_donations ?? 0;
  const donationAmount = overview?.total_donation_amount ?? "0.00";

  const pendingCharities = pendingApprovals?.pending_charities ?? 0;
  const pendingCharityAccounts =
    pendingApprovals?.pending_charity_accounts ?? 0;
  const pendingCharityProfiles =
    pendingApprovals?.pending_charity_profiles ?? 0;
  const pendingHelpRequests = pendingApprovals?.pending_help_requests ?? 0;
  const totalPending = pendingApprovals?.total_pending_approvals ?? 0;

  return (
    <div className="space-y-8">
      <section className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Dashboard Overview
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Platform health, approvals, donations, and recent notifications.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchDashboardData}
          disabled={refreshing}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
        >
          <RefreshCw size={17} className={refreshing ? "animate-spin" : ""} />
          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </section>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total Users"
          value={totalUsers}
          subtitle={`${overview?.total_normal_users ?? 0} normal users`}
          icon={Users}
        />

        <StatCard
          title="Charity Users"
          value={totalCharityUsers}
          subtitle={`${approvedCharities} approved charities`}
          icon={Building2}
        />

        <StatCard
          title="Help Requests"
          value={totalHelpRequests}
          subtitle={`${verifiedHelpRequests} verified`}
          icon={ClipboardList}
        />

        <StatCard
          title="Donation Amount"
          value={`₹${donationAmount}`}
          subtitle={`${totalDonations} successful donations`}
          icon={IndianRupee}
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-[0.9fr_1.4fr]">
        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-6">
            <h2 className="text-xl font-bold text-slate-950">
              Pending Approvals
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Items waiting for SuperAdmin decision.
            </p>
          </div>

          <div className="space-y-4">
            <PendingCard
              title="Pending Charities"
              subtitle={`${pendingCharityAccounts} account(s), ${pendingCharityProfiles} profile(s)`}
              value={pendingCharities}
              tone="amber"
            />

            <PendingCard
              title="Pending Help Requests"
              subtitle="Public help request verification"
              value={pendingHelpRequests}
              tone="purple"
            />

            <PendingCard
              title="Total Pending"
              subtitle="Needs admin attention"
              value={totalPending}
              tone="blue"
            />
          </div>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="mb-6 flex items-start justify-between gap-4">
            <div>
              <h2 className="text-xl font-bold text-slate-950">
                Recent Notifications
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Latest platform actions and approval updates.
              </p>
            </div>

            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
              <Activity size={23} />
            </div>
          </div>

          {recentActivity.length === 0 ? (
            <div className="rounded-2xl border border-slate-200 bg-slate-50 p-8 text-center">
              <ShieldCheck className="mx-auto text-slate-300" size={42} />
              <h3 className="mt-4 text-lg font-bold text-slate-950">
                No notifications yet
              </h3>
              <p className="mt-2 text-sm text-slate-500">
                New user registrations, charity approvals, help requests, and
                donations will appear here. The silence is suspicious, but not
                illegal.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {recentActivity.map((item, index) => (
                <ActivityItem key={`${item.activity_type}-${index}`} item={item} />
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

function StatCard({ title, value, subtitle, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-bold text-slate-500">{title}</p>
          <p className="mt-3 text-3xl font-bold text-slate-950">{value}</p>
          <p className="mt-2 text-sm text-slate-400">{subtitle}</p>
        </div>

        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
          <Icon size={24} />
        </div>
      </div>
    </div>
  );
}

function PendingCard({ title, subtitle, value, tone }) {
  const styles = {
    amber: "bg-amber-50 text-amber-700",
    purple: "bg-purple-50 text-purple-700",
    blue: "bg-blue-50 text-blue-700",
  };

  return (
    <div
      className={`flex items-center justify-between rounded-2xl p-5 ${
        styles[tone] || styles.blue
      }`}
    >
      <div>
        <p className="text-sm font-bold text-slate-950">{title}</p>
        <p className="mt-1 text-xs font-medium opacity-80">{subtitle}</p>
      </div>

      <p className="text-2xl font-bold">{value}</p>
    </div>
  );
}

function ActivityItem({ item }) {
  const tone = getActivityTone(item.activity_type);

  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-5 py-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-sm font-bold text-slate-950">{item.title}</p>

          <p className="mt-1 text-sm leading-6 text-slate-500">
            {item.description}
          </p>

          <p className="mt-2 text-xs font-medium text-slate-400">
            {formatDate(item.created_at)}
          </p>
        </div>

        <span
          className={`w-fit rounded-full px-3 py-1 text-xs font-bold ${tone}`}
        >
          {formatActivityType(item.activity_type)}
        </span>
      </div>
    </div>
  );
}

function getActivityTone(type) {
  const tones = {
    CHARITY_REGISTRATION_PENDING: "bg-amber-50 text-amber-700",
    CHARITY_REGISTRATION_APPROVED: "bg-blue-50 text-blue-700",
    CHARITY_REGISTRATION_REJECTED: "bg-red-50 text-red-700",
    CHARITY_PROFILE_SUBMITTED: "bg-indigo-50 text-indigo-700",
    HELP_REQUEST_CREATED: "bg-purple-50 text-purple-700",
    DONATION_CREATED: "bg-green-50 text-green-700",
    USER_REGISTERED: "bg-slate-100 text-slate-700",
    SUPERADMIN_CREATED: "bg-slate-100 text-slate-700",
  };

  return tones[type] || "bg-slate-100 text-slate-700";
}

function formatActivityType(type) {
  if (!type) {
    return "ACTIVITY";
  }

  return type.replaceAll("_", " ");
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

export default SuperAdminDashboardPage;