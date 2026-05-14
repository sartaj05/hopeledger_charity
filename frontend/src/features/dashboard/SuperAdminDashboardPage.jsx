import { useEffect, useState } from "react";
import {
  Building2,
  ClipboardList,
  HandCoins,
  IndianRupee,
  Users,
} from "lucide-react";
import axiosInstance from "../../api/axiosInstance";
import LoadingSpinner from "../../components/common/LoadingSpinner";

function StatCard({ title, value, icon: Icon, subtitle }) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <h3 className="mt-2 text-3xl font-bold text-slate-900">{value}</h3>
          {subtitle && <p className="mt-2 text-xs text-slate-400">{subtitle}</p>}
        </div>

        <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
          <Icon size={24} />
        </div>
      </div>
    </div>
  );
}

function SuperAdminDashboardPage() {
  const [overview, setOverview] = useState(null);
  const [pendingApprovals, setPendingApprovals] = useState(null);
  const [recentActivity, setRecentActivity] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchDashboardData() {
    try {
      setLoading(true);
      setError("");

      const [overviewResponse, pendingResponse, activityResponse] =
        await Promise.all([
          axiosInstance.get("/dashboard/overview/"),
          axiosInstance.get("/dashboard/pending-approvals/"),
          axiosInstance.get("/dashboard/recent-activity/?limit=8"),
        ]);

      setOverview(overviewResponse.data.overview);
      setPendingApprovals(pendingResponse.data.pending_approvals);
      setRecentActivity(activityResponse.data.recent_activity || []);
    } catch (err) {
      const apiError =
        err.response?.data?.detail ||
        err.response?.data?.message ||
        "Unable to load dashboard data.";

      setError(apiError);
    } finally {
      setLoading(false);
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
      <div className="rounded-2xl bg-red-50 p-6 text-red-700">
        <h3 className="font-bold">Dashboard Error</h3>
        <p className="mt-1 text-sm">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <section>
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-slate-900">
            Dashboard Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Platform health, approvals, donations, and recent activity.
          </p>
        </div>

        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total Users"
            value={overview?.total_users ?? 0}
            icon={Users}
            subtitle={`${overview?.total_normal_users ?? 0} normal users`}
          />

          <StatCard
            title="Charities"
            value={overview?.total_charities ?? 0}
            icon={Building2}
            subtitle={`${overview?.approved_charities ?? 0} approved`}
          />

          <StatCard
            title="Help Requests"
            value={overview?.total_help_requests ?? 0}
            icon={ClipboardList}
            subtitle={`${overview?.verified_help_requests ?? 0} verified`}
          />

          <StatCard
            title="Donation Amount"
            value={`₹${overview?.total_donation_amount ?? "0.00"}`}
            icon={IndianRupee}
            subtitle={`${overview?.total_donations ?? 0} successful donations`}
          />
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <div className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 xl:col-span-1">
          <h2 className="text-lg font-bold text-slate-900">
            Pending Approvals
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Items waiting for SuperAdmin decision.
          </p>

          <div className="mt-6 space-y-4">
            <div className="flex items-center justify-between rounded-xl bg-orange-50 px-4 py-4">
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  Pending Charities
                </p>
                <p className="text-xs text-slate-500">
                  Charity verification requests
                </p>
              </div>
              <span className="text-2xl font-bold text-orange-600">
                {pendingApprovals?.pending_charities ?? 0}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-purple-50 px-4 py-4">
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  Pending Help Requests
                </p>
                <p className="text-xs text-slate-500">
                  Public help request verification
                </p>
              </div>
              <span className="text-2xl font-bold text-purple-600">
                {pendingApprovals?.pending_help_requests ?? 0}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-xl bg-blue-50 px-4 py-4">
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  Total Pending
                </p>
                <p className="text-xs text-slate-500">
                  Needs admin attention
                </p>
              </div>
              <span className="text-2xl font-bold text-blue-600">
                {pendingApprovals?.total_pending_approvals ?? 0}
              </span>
            </div>
          </div>
        </div>

        <div className="rounded-2xl bg-white p-6 shadow-sm ring-1 ring-slate-200 xl:col-span-2">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-slate-900">
                Recent Activity
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Latest platform actions and records.
              </p>
            </div>

            <HandCoins className="text-blue-600" size={24} />
          </div>

          {recentActivity.length === 0 ? (
            <div className="rounded-xl bg-slate-50 p-6 text-center text-sm text-slate-500">
              No recent activity found.
            </div>
          ) : (
            <div className="space-y-4">
              {recentActivity.map((activity, index) => (
                <div
                  key={`${activity.activity_type}-${index}`}
                  className="rounded-xl border border-slate-200 px-4 py-3"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        {activity.title}
                      </p>
                      <p className="mt-1 text-sm text-slate-500">
                        {activity.description}
                      </p>
                    </div>
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-500">
                      {activity.activity_type}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

export default SuperAdminDashboardPage;