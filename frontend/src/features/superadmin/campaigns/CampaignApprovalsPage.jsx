import { useEffect, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CheckCircle2,
  ClipboardList,
  IndianRupee,
  Loader2,
  RefreshCw,
  Search,
  Target,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import { ConfirmModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function CampaignApprovalsPage() {
  const [pendingCampaigns, setPendingCampaigns] = useState([]);
  const [activeCampaigns, setActiveCampaigns] = useState([]);
  const [rejectedCampaigns, setRejectedCampaigns] = useState([]);
  const [completedCampaigns, setCompletedCampaigns] = useState([]);
  const [summary, setSummary] = useState(null);

  const [activeTab, setActiveTab] = useState("PENDING");
  const [searchTerm, setSearchTerm] = useState("");

  const [loading, setLoading] = useState(true);
  const [actionLoadingKey, setActionLoadingKey] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [rejectTarget, setRejectTarget] = useState(null);

  async function fetchCampaigns() {
    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const response = await axiosInstance.get("/charities/admin/campaigns/");

      setPendingCampaigns(response.data.pending || []);
      setActiveCampaigns(response.data.active || []);
      setRejectedCampaigns(response.data.rejected || []);
      setCompletedCampaigns(response.data.completed || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load campaign approval records."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCampaigns();
  }, []);

  async function handleApprove(campaignId) {
    try {
      setActionLoadingKey(`approve-${campaignId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/charities/admin/campaigns/${campaignId}/approve/`
      );

      setSuccess("Campaign approved successfully. It is now public.");
      await fetchCampaigns();
      setActiveTab("ACTIVE");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to approve campaign."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function handleReject(campaignId) {
    try {
      setActionLoadingKey(`reject-${campaignId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/charities/admin/campaigns/${campaignId}/reject/`
      );

      setSuccess("Campaign rejected successfully.");
      await fetchCampaigns();
      setActiveTab("REJECTED");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to reject campaign."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  function getCurrentList() {
    if (activeTab === "ACTIVE") return activeCampaigns;
    if (activeTab === "REJECTED") return rejectedCampaigns;
    if (activeTab === "COMPLETED") return completedCampaigns;
    return pendingCampaigns;
  }

  const filteredCampaigns = getCurrentList().filter((campaign) => {
    if (!searchTerm.trim()) return true;

    const value = searchTerm.toLowerCase();

    return (
      campaign.title?.toLowerCase().includes(value) ||
      campaign.description?.toLowerCase().includes(value) ||
      campaign.charity_name?.toLowerCase().includes(value) ||
      campaign.status?.toLowerCase().includes(value)
    );
  });

  if (loading) {
    return <LoadingSpinner text="Loading campaign approvals..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Campaign Approvals
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Review charity campaigns before making them public for donations.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchCampaigns}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-medium text-blue-700">
          {success}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-4">
        <SummaryCard
          title="Pending"
          value={summary?.pending_count ?? pendingCampaigns.length}
          icon={ClipboardList}
          tone="amber"
        />

        <SummaryCard
          title="Active Public"
          value={summary?.active_count ?? activeCampaigns.length}
          icon={BadgeCheck}
          tone="blue"
        />

        <SummaryCard
          title="Rejected"
          value={summary?.rejected_count ?? rejectedCampaigns.length}
          icon={XCircle}
          tone="red"
        />

        <SummaryCard
          title="Total"
          value={summary?.total_count ?? 0}
          icon={Target}
          tone="slate"
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex flex-wrap gap-3">
            <TabButton
              active={activeTab === "PENDING"}
              onClick={() => setActiveTab("PENDING")}
              label={`Pending (${pendingCampaigns.length})`}
            />

            <TabButton
              active={activeTab === "ACTIVE"}
              onClick={() => setActiveTab("ACTIVE")}
              label={`Active (${activeCampaigns.length})`}
            />

            <TabButton
              active={activeTab === "REJECTED"}
              onClick={() => setActiveTab("REJECTED")}
              label={`Rejected (${rejectedCampaigns.length})`}
            />

            <TabButton
              active={activeTab === "COMPLETED"}
              onClick={() => setActiveTab("COMPLETED")}
              label={`Completed (${completedCampaigns.length})`}
            />
          </div>

          <div className="relative w-full xl:max-w-md">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search campaign, charity, status..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>
        </div>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            {activeTab === "PENDING" && "Pending Campaign List"}
            {activeTab === "ACTIVE" && "Active Public Campaign List"}
            {activeTab === "REJECTED" && "Rejected Campaign List"}
            {activeTab === "COMPLETED" && "Completed Campaign List"}
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Showing {filteredCampaigns.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Campaign</TableHead>
                <TableHead>Charity</TableHead>
                <TableHead>Goal</TableHead>
                <TableHead>Collected</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Public</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredCampaigns.length === 0 ? (
                <tr>
                  <td
                    colSpan="8"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No campaigns found in this list.
                  </td>
                </tr>
              ) : (
                filteredCampaigns.map((campaign) => (
                  <tr key={campaign.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="min-w-[280px]">
                        <p className="font-bold text-slate-950">
                          {campaign.title}
                        </p>

                        <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-500">
                          {campaign.description}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="flex min-w-[200px] items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                          <Building2 size={18} />
                        </div>

                        <p className="font-bold text-slate-950">
                          {campaign.charity_name || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <Amount value={campaign.goal_amount} />
                    </TableCell>

                    <TableCell>
                      <Amount
                        value={
                          campaign.received_amount || campaign.collected_amount
                        }
                      />
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={campaign.status} />
                    </TableCell>

                    <TableCell>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-bold ${
                          campaign.is_public
                            ? "bg-blue-50 text-blue-700"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        {campaign.is_public ? "PUBLIC" : "PRIVATE"}
                      </span>
                    </TableCell>

                    <TableCell>{formatDate(campaign.created_at)}</TableCell>

                    <TableCell>
                      {activeTab === "PENDING" ? (
                        <div className="flex min-w-[240px] gap-2">
                          <button
                            type="button"
                            onClick={() => setRejectTarget(campaign.id)}
                            disabled={Boolean(actionLoadingKey)}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
                          >
                            {actionLoadingKey === `reject-${campaign.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <XCircle size={16} />
                            )}
                            Reject
                          </button>

                          <button
                            type="button"
                            onClick={() => handleApprove(campaign.id)}
                            disabled={Boolean(actionLoadingKey)}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                          >
                            {actionLoadingKey === `approve-${campaign.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <CheckCircle2 size={16} />
                            )}
                            Approve
                          </button>
                        </div>
                      ) : (
                        <span className="text-sm font-bold text-slate-400">
                          No action
                        </span>
                      )}
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
      <ConfirmModal
        open={Boolean(rejectTarget)}
        title="Reject this campaign?"
        description="The campaign will be marked as rejected and will not be visible publicly."
        confirmLabel="Reject Campaign"
        onCancel={() => setRejectTarget(null)}
        onConfirm={() => {
          const campaignId = rejectTarget;
          setRejectTarget(null);
          handleReject(campaignId);
        }}
      />
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon, tone }) {
  const styles = {
    amber: "bg-amber-50 text-amber-700",
    blue: "bg-blue-50 text-blue-700",
    red: "bg-red-50 text-red-700",
    slate: "bg-slate-100 text-slate-700",
  };

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div
        className={`mb-4 flex h-12 w-12 items-center justify-center rounded-2xl ${
          styles[tone] || styles.blue
        }`}
      >
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-3xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function TabButton({ active, onClick, label }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded-full px-5 py-2.5 text-sm font-bold transition ${
        active
          ? "bg-blue-700 text-white"
          : "border border-slate-300 bg-white text-slate-600 hover:bg-slate-50"
      }`}
    >
      {label}
    </button>
  );
}

function TableHead({ children }) {
  return (
    <th className="whitespace-nowrap px-6 py-4 text-left text-xs font-bold uppercase tracking-wide text-slate-500">
      {children}
    </th>
  );
}

function TableCell({ children }) {
  return (
    <td className="whitespace-nowrap px-6 py-4 text-sm text-slate-600">
      {children}
    </td>
  );
}

function Amount({ value }) {
  return (
    <p className="flex items-center gap-1 font-bold text-slate-950">
      <IndianRupee size={14} />
      {Number(value || 0).toFixed(2)}
    </p>
  );
}

function StatusBadge({ status }) {
  const styles = {
    PENDING: "bg-amber-50 text-amber-700",
    ACTIVE: "bg-blue-50 text-blue-700",
    REJECTED: "bg-red-50 text-red-700",
    COMPLETED: "bg-green-50 text-green-700",
    DRAFT: "bg-slate-100 text-slate-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[status] || "bg-slate-100 text-slate-700"
      }`}
    >
      {status || "N/A"}
    </span>
  );
}

function formatDate(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default CampaignApprovalsPage;
