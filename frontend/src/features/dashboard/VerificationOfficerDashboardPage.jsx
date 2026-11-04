import {
  ArrowRight,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  ClipboardList,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function VerificationOfficerDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function fetchDashboardData() {
    try {
      setRefreshing(true);
      setError("");

      const [overviewResponse, pendingResponse] = await Promise.all([
        axiosInstance.get("/dashboard/overview/"),
        axiosInstance.get("/dashboard/pending-approvals/"),
      ]);

      setOverview(overviewResponse.data.overview || {});
      setPendingApprovals(pendingResponse.data.pending_approvals || {});
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load verification dashboard data."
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
    return <LoadingSpinner text="Loading verification dashboard..." />;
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

  const pending = pendingApprovals || {};
  const totalPending = pending.total_pending_approvals ?? 0;

  return (
    <div className="space-y-8">
      <section className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Verification Officer
          </p>
          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Review workspace
          </h1>
          <p className="mt-2 max-w-2xl text-sm text-slate-500">
            Review submitted evidence and approve trusted charities, campaigns,
            and help requests. Financial, user-management, and security controls
            remain with SuperAdmin.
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

      <section className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <ReviewStat
          title="Total pending"
          value={totalPending}
          subtitle="Items awaiting review"
          icon={ShieldCheck}
          tone="blue"
        />
        <ReviewStat
          title="Charity reviews"
          value={pending.pending_charities ?? 0}
          subtitle={`${pending.pending_charity_accounts ?? 0} accounts · ${pending.pending_charity_profiles ?? 0} profiles`}
          icon={Building2}
          tone="amber"
        />
        <ReviewStat
          title="Campaign reviews"
          value={pending.pending_campaigns ?? 0}
          subtitle="Campaigns awaiting decision"
          icon={ClipboardCheck}
          tone="purple"
        />
        <ReviewStat
          title="Help request reviews"
          value={pending.pending_help_requests ?? 0}
          subtitle={`${overview?.verified_help_requests ?? 0} already verified`}
          icon={ClipboardList}
          tone="teal"
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 border-b border-slate-100 pb-6 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-xl font-bold text-slate-950">Review queue</h2>
            <p className="mt-1 text-sm text-slate-500">
              Open a queue to inspect documents, evidence, and submission details.
            </p>
          </div>
          <div className="flex items-center gap-2 rounded-full bg-emerald-50 px-4 py-2 text-xs font-bold text-emerald-700">
            <CheckCircle2 size={16} />
            Least-privilege access
          </div>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <ReviewLink
            to="/superadmin/charities"
            title="Charity verification"
            count={pending.pending_charities ?? 0}
            description="Review registration and organization documents."
          />
          <ReviewLink
            to="/superadmin/campaigns"
            title="Campaign approval"
            count={pending.pending_campaigns ?? 0}
            description="Check campaign details before publication."
          />
          <ReviewLink
            to="/superadmin/help-requests"
            title="Help request review"
            count={pending.pending_help_requests ?? 0}
            description="Verify beneficiary evidence and consent."
          />
        </div>
      </section>
    </div>
  );
}

function ReviewStat({ title, value, subtitle, icon: Icon, tone }) {
  const tones = {
    blue: "bg-blue-50 text-blue-700",
    amber: "bg-amber-50 text-amber-700",
    purple: "bg-purple-50 text-purple-700",
    teal: "bg-teal-50 text-teal-700",
  };

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-bold text-slate-500">{title}</p>
          <p className="mt-3 text-3xl font-bold text-slate-950">{value}</p>
          <p className="mt-2 text-xs text-slate-400">{subtitle}</p>
        </div>
        <div className={`flex h-12 w-12 items-center justify-center rounded-2xl ${tones[tone]}`}>
          <Icon size={24} />
        </div>
      </div>
    </div>
  );
}

function ReviewLink({ to, title, count, description }) {
  return (
    <Link
      to={to}
      className="group rounded-2xl border border-slate-200 bg-slate-50 p-5 transition hover:-translate-y-0.5 hover:border-blue-300 hover:bg-blue-50"
    >
      <div className="flex items-center justify-between gap-3">
        <h3 className="font-bold text-slate-950">{title}</h3>
        <span className="rounded-full bg-white px-3 py-1 text-sm font-bold text-blue-700 shadow-sm">
          {count}
        </span>
      </div>
      <p className="mt-3 text-sm leading-6 text-slate-500">{description}</p>
      <span className="mt-4 inline-flex items-center gap-2 text-sm font-bold text-blue-700">
        Open queue
        <ArrowRight size={16} className="transition group-hover:translate-x-1" />
      </span>
    </Link>
  );
}

export default VerificationOfficerDashboardPage;
