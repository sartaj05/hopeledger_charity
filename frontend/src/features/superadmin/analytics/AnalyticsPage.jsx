import {
  Activity,
  AlertTriangle,
  BadgeCheck,
  BarChart3,
  Building2,
  FileClock,
  HandCoins,
  HeartHandshake,
  IndianRupee,
  RefreshCw,
  ShieldCheck,
  Target,
  Users,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function AnalyticsPage() {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [periodDays, setPeriodDays] = useState(7);

  async function fetchAnalytics() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get(
        `/dashboard/analytics/?days=${periodDays}`
      );
      setAnalytics(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load analytics."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchAnalytics();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [periodDays]);

  const overview = analytics?.overview || {};
  const breakdowns = analytics?.breakdowns || {};
  const trends = analytics?.trends || {};
  const audit = analytics?.audit || {};

  const totalDailyDonationAmount = useMemo(() => {
    return (trends.daily_donations || []).reduce(
      (sum, item) => sum + Number(item.amount || 0),
      0
    );
  }, [trends.daily_donations]);

  const successfulDonationCount = Number(overview.total_donations || 0);
  const averageDonation = successfulDonationCount
    ? Number(overview.total_donation_amount || 0) / successfulDonationCount
    : 0;
  const campaignGoalAmount = Number(overview.campaign_goal_amount || 0);
  const campaignCollectedAmount = Number(
    overview.campaign_collected_amount || 0
  );
  const campaignFundingPercentage = campaignGoalAmount
    ? Math.min((campaignCollectedAmount / campaignGoalAmount) * 100, 100)
    : 0;

  if (loading) {
    return <LoadingSpinner text="Loading analytics..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Analytics Dashboard
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Platform overview, donation trends, role breakdowns, campaign
            status, fraud alerts, and audit activity.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <label className="flex items-center gap-3 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700">
            <span className="text-xs uppercase tracking-wide text-slate-500">Period</span>
            <select
              value={periodDays}
              onChange={(event) => setPeriodDays(Number(event.target.value))}
              className="bg-transparent outline-none"
            >
              <option value={7}>Last 7 days</option>
              <option value={30}>Last 30 days</option>
              <option value={90}>Last 90 days</option>
            </select>
          </label>

          <button
            type="button"
            onClick={fetchAnalytics}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-5">
        <SummaryCard
          title="Total Users"
          value={overview.total_users || 0}
          subtitle={`${overview.active_users || 0} active`}
          icon={Users}
        />

        <SummaryCard
          title="Successful Donations"
          value={successfulDonationCount}
          subtitle="Verified payment records"
          icon={HandCoins}
        />

        <SummaryCard
          title="Average Donation"
          value={formatMoney(averageDonation)}
          subtitle="Per successful donation"
          icon={IndianRupee}
        />

        <SummaryCard
          title="Donation Success"
          value={formatPercent(overview.donation_success_rate)}
          subtitle={`${overview.pending_donations || 0} pending · ${overview.failed_donations || 0} failed`}
          icon={Target}
        />

        <SummaryCard
          title="Open Fraud Alerts"
          value={overview.open_fraud_alerts || 0}
          subtitle="Needs review"
          icon={AlertTriangle}
          tone="red"
        />
      </section>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Approved Charities"
          value={overview.approved_charities || 0}
          subtitle={`${overview.total_charities || 0} total charities`}
          icon={Building2}
        />

        <SummaryCard
          title="Active Campaigns"
          value={overview.active_campaigns || 0}
          subtitle={`${overview.total_campaigns || 0} total campaigns`}
          icon={Target}
        />

        <SummaryCard
          title="Donation Amount"
          value={formatMoney(overview.total_donation_amount)}
          subtitle={`${overview.total_donations || 0} successful donations`}
          icon={IndianRupee}
        />

        <SummaryCard
          title="Help Requests"
          value={overview.total_help_requests || 0}
          subtitle={`${overview.pending_help_requests || 0} pending`}
          icon={HeartHandshake}
        />

        <SummaryCard
          title="Blocked Users"
          value={overview.blocked_users || 0}
          subtitle="Restricted accounts"
          icon={ShieldCheck}
          tone="amber"
        />

        <SummaryCard
          title="Audit Logs"
          value={audit.total_logs || 0}
          subtitle={`${audit.last_30_days || 0} in last 30 days`}
          icon={FileClock}
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Panel
          title={`Donation Trend · Last ${trends.period_days || periodDays} Days`}
          description={`Total in chart: ${formatMoney(totalDailyDonationAmount)}`}
          icon={BarChart3}
        >
          <VerticalBarChart
            data={trends.daily_donations || []}
            valueKey="amount"
            labelKey="label"
            valueFormatter={formatMoney}
          />
        </Panel>

        <Panel
          title="Donation Type Breakdown"
          description="Successful donations grouped by receiver type."
          icon={HandCoins}
        >
          <HorizontalBarChart
            data={breakdowns.donations_by_type || []}
            labelKey="label"
            valueKey="amount"
            valueFormatter={formatMoney}
          />
        </Panel>

        <Panel
          title="Campaign Funding"
          description="Collected amount against total campaign goals."
          icon={Target}
        >
          <div className="flex items-end justify-between gap-4">
            <div>
              <p className="text-3xl font-bold text-slate-950">
                {formatPercent(campaignFundingPercentage)}
              </p>
              <p className="mt-1 text-sm text-slate-500">
                {formatMoney(campaignCollectedAmount)} of {formatMoney(campaignGoalAmount)}
              </p>
            </div>
            <Target className="text-blue-700" size={34} />
          </div>
          <div className="mt-6 h-4 overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-blue-700 transition-all"
              style={{ width: `${campaignFundingPercentage}%` }}
            />
          </div>
        </Panel>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Panel
          title="Users by Role"
          description="Normal users, charities, verification officers, and SuperAdmins."
          icon={Users}
        >
          <HorizontalBarChart
            data={breakdowns.users_by_role || []}
            labelKey="label"
            valueKey="value"
          />
        </Panel>

        <Panel
          title="Charity Status"
          description="Charity profile verification state."
          icon={Building2}
        >
          <HorizontalBarChart
            data={breakdowns.charities_by_status || []}
            labelKey="label"
            valueKey="value"
          />
        </Panel>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Panel
          title="Campaign Status"
          description="Pending, active, rejected, and completed campaigns."
          icon={Target}
        >
          <HorizontalBarChart
            data={breakdowns.campaigns_by_status || []}
            labelKey="label"
            valueKey="value"
          />
        </Panel>

        <Panel
          title="Fraud Alert Status"
          description="Current fraud alert review state."
          icon={Activity}
        >
          <HorizontalBarChart
            data={breakdowns.fraud_by_status || []}
            labelKey="label"
            valueKey="value"
          />
        </Panel>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <Panel
          title="Help Request Status"
          description="Current status distribution of help requests."
          icon={HeartHandshake}
        >
          <HorizontalBarChart
            data={breakdowns.help_requests_by_status || []}
            labelKey="label"
            valueKey="value"
          />
        </Panel>

        <Panel
          title="Audit Health"
          description="SuperAdmin action tracking summary."
          icon={BadgeCheck}
        >
          <div className="grid gap-4 sm:grid-cols-3">
            <MiniMetric label="Total Logs" value={audit.total_logs || 0} />
            <MiniMetric label="Last 30 Days" value={audit.last_30_days || 0} />
            <MiniMetric
              label="High/Critical"
              value={audit.high_or_critical || 0}
            />
          </div>

          <p className="mt-5 rounded-2xl bg-blue-50 p-4 text-sm leading-6 text-blue-800">
            Audit logs help prove which SuperAdmin performed important actions.
            Tiny detail, unless someone clicks the wrong button and suddenly
            everyone wants accountability.
          </p>
        </Panel>
      </section>
    </div>
  );
}

function SummaryCard({ title, value, subtitle, icon: Icon, tone = "blue" }) {
  const toneStyles = {
    blue: "bg-blue-50 text-blue-700",
    red: "bg-red-50 text-red-700",
    amber: "bg-amber-50 text-amber-700",
  };

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div
        className={`mb-4 flex h-12 w-12 items-center justify-center rounded-2xl ${
          toneStyles[tone] || toneStyles.blue
        }`}
      >
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
      <p className="mt-1 text-xs font-medium text-slate-500">{subtitle}</p>
    </div>
  );
}

function Panel({ title, description, icon: Icon, children }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-6 flex items-start justify-between gap-4 border-b border-slate-100 pb-5">
        <div>
          <h2 className="text-lg font-bold text-slate-950">{title}</h2>
          <p className="mt-1 text-sm text-slate-500">{description}</p>
        </div>

        <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
          <Icon size={22} />
        </div>
      </div>

      {children}
    </div>
  );
}

function HorizontalBarChart({
  data,
  labelKey,
  valueKey,
  valueFormatter = defaultFormatter,
}) {
  const maxValue = Math.max(
    ...data.map((item) => Number(item[valueKey] || 0)),
    1
  );

  if (!data.length) {
    return (
      <div className="rounded-2xl bg-slate-50 p-8 text-center text-sm font-medium text-slate-500">
        No analytics data available yet.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {data.map((item) => {
        const value = Number(item[valueKey] || 0);
        const percent = Math.max((value / maxValue) * 100, value > 0 ? 5 : 0);

        return (
          <div key={item[labelKey]}>
            <div className="mb-2 flex items-center justify-between gap-4">
              <p className="text-sm font-bold text-slate-700">
                {formatLabel(item[labelKey])}
              </p>
              <p className="text-sm font-bold text-slate-950">
                {valueFormatter(value)}
              </p>
            </div>

            <div className="h-3 overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-blue-700"
                style={{ width: `${percent}%` }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

function VerticalBarChart({
  data,
  labelKey,
  valueKey,
  valueFormatter = defaultFormatter,
}) {
  const [activeLabel, setActiveLabel] = useState(null);
  const maxValue = Math.max(
    ...data.map((item) => Number(item[valueKey] || 0)),
    1
  );

  if (!data.length) {
    return (
      <div className="rounded-2xl bg-slate-50 p-8 text-center text-sm font-medium text-slate-500">
        No trend data found.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-3xl bg-slate-50">
      <div className="flex h-72 min-w-[680px] items-end gap-3 p-5">
        {data.map((item) => {
        const value = Number(item[valueKey] || 0);
        const height = Math.max((value / maxValue) * 100, value > 0 ? 6 : 2);

          return (
            <div
              key={item[labelKey]}
              className={`relative flex h-full flex-1 cursor-pointer flex-col items-center justify-end rounded-2xl px-1 transition ${activeLabel === item[labelKey] ? "bg-blue-50" : "hover:bg-slate-100"}`}
              onMouseEnter={() => setActiveLabel(item[labelKey])}
              onFocus={() => setActiveLabel(item[labelKey])}
              onMouseLeave={() => setActiveLabel(null)}
              onBlur={() => setActiveLabel(null)}
              tabIndex="0"
              aria-label={`${item[labelKey]}: ${valueFormatter(value)}`}
            >
              {activeLabel === item[labelKey] && (
                <div className="absolute left-1/2 top-2 z-20 -translate-x-1/2 whitespace-nowrap rounded-xl bg-slate-950 px-3 py-2 text-xs font-bold text-white shadow-lg">
                  {item[labelKey]} · {valueFormatter(value)}
                </div>
              )}
              <div className="mb-2 text-center text-[11px] font-bold text-slate-500">
                {valueFormatter(value)}
              </div>

              <div
                className="w-full rounded-t-2xl bg-blue-700"
                style={{ height: `${height}%` }}
              />

              <div className="mt-3 text-center text-xs font-bold text-slate-500">
                {item[labelKey]}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function MiniMetric({ label, value }) {
  return (
    <div className="rounded-2xl bg-slate-50 p-5">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function formatMoney(value) {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function defaultFormatter(value) {
  return Number(value || 0).toLocaleString("en-IN");
}

function formatPercent(value) {
  return `${Number(value || 0).toLocaleString("en-IN", {
    maximumFractionDigits: 1,
  })}%`;
}

function formatLabel(value) {
  if (!value) return "N/A";
  return String(value).replaceAll("_", " ");
}

export default AnalyticsPage;
