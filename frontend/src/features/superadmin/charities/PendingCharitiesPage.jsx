import { useEffect, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CheckCircle2,
  Loader2,
  Mail,
  MapPin,
  Phone,
  RefreshCw,
  Search,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import axiosInstance from "../../../api/axiosInstance";
import { PromptModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function PendingCharitiesPage() {
  const [pendingCharities, setPendingCharities] = useState([]);
  const [approvedCharities, setApprovedCharities] = useState([]);
  const [rejectedCharities, setRejectedCharities] = useState([]);
  const [summary, setSummary] = useState(null);

  const [activeTab, setActiveTab] = useState("PENDING");
  const [searchTerm, setSearchTerm] = useState("");

  const [loading, setLoading] = useState(true);
  const [actionLoadingKey, setActionLoadingKey] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [rejectTarget, setRejectTarget] = useState(null);

  async function fetchCharityAccounts() {
    try {
      setLoading(true);
      setError("");
      setSuccess("");

      const response = await axiosInstance.get(
        "/accounts/admin/charity-accounts/"
      );

      setPendingCharities(response.data.pending || []);
      setApprovedCharities(response.data.approved || []);
      setRejectedCharities(response.data.rejected || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load charity registration records."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCharityAccounts();
  }, []);

  async function handleApprove(userId) {
    try {
      setActionLoadingKey(`approve-${userId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/accounts/admin/pending-charities/${userId}/approve/`
      );

      setSuccess(
        "Charity account and organization profile approved successfully."
      );

      await fetchCharityAccounts();
      setActiveTab("APPROVED");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to approve charity registration."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function handleReject(userId, rejectionReason) {
    try {
      setActionLoadingKey(`reject-${userId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/accounts/admin/pending-charities/${userId}/reject/`,
        {
          rejection_reason: rejectionReason.trim(),
        }
      );

      setSuccess("Charity registration rejected successfully.");

      await fetchCharityAccounts();
      setActiveTab("REJECTED");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to reject charity registration."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function handlePaymentOnboarding(charityId, payload) {
    try {
      setActionLoadingKey(`onboarding-${charityId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(
        `/charities/admin/${charityId}/payment-onboarding/`,
        payload
      );

      setSuccess("Charity payment onboarding status updated.");
      await fetchCharityAccounts();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to update charity payment onboarding."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function handleFCRA(charityId, payload) {
    try {
      setActionLoadingKey(`fcra-${charityId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/charities/admin/${charityId}/fcra/`, payload);

      setSuccess("Charity FCRA controls updated.");
      await fetchCharityAccounts();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to update charity FCRA controls."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  function getCurrentList() {
    if (activeTab === "APPROVED") {
      return approvedCharities;
    }

    if (activeTab === "REJECTED") {
      return rejectedCharities;
    }

    return pendingCharities;
  }

  const filteredCharities = getCurrentList().filter((item) => {
    if (!searchTerm.trim()) {
      return true;
    }

    const value = searchTerm.toLowerCase();

    return (
      item.username?.toLowerCase().includes(value) ||
      item.email?.toLowerCase().includes(value) ||
      item.phone_number?.toLowerCase().includes(value) ||
      item.charity_registration_number?.toLowerCase().includes(value) ||
      item.organization_name?.toLowerCase().includes(value) ||
      item.organization_registration_number?.toLowerCase().includes(value) ||
      item.contact_person_name?.toLowerCase().includes(value) ||
      item.contact_email?.toLowerCase().includes(value) ||
      item.contact_phone?.toLowerCase().includes(value) ||
      item.city?.toLowerCase().includes(value) ||
      item.state?.toLowerCase().includes(value)
    );
  });

  if (loading) {
    return <LoadingSpinner text="Loading charity registrations..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Charity Registrations
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Approve charity account and organization profile together from one
            list.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchCharityAccounts}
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

      <section className="grid gap-5 md:grid-cols-3">
        <SummaryCard
          title="Pending Registrations"
          value={summary?.pending_count ?? pendingCharities.length}
          icon={ShieldCheck}
          tone="amber"
        />

        <SummaryCard
          title="Approved Registrations"
          value={summary?.approved_count ?? approvedCharities.length}
          icon={BadgeCheck}
          tone="blue"
        />

        <SummaryCard
          title="Rejected Registrations"
          value={summary?.rejected_count ?? rejectedCharities.length}
          icon={XCircle}
          tone="red"
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
          <div className="flex flex-wrap gap-3">
            <TabButton
              active={activeTab === "PENDING"}
              onClick={() => setActiveTab("PENDING")}
              label={`Pending (${pendingCharities.length})`}
            />

            <TabButton
              active={activeTab === "APPROVED"}
              onClick={() => setActiveTab("APPROVED")}
              label={`Approved (${approvedCharities.length})`}
            />

            <TabButton
              active={activeTab === "REJECTED"}
              onClick={() => setActiveTab("REJECTED")}
              label={`Rejected (${rejectedCharities.length})`}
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
              placeholder="Search name, email, reg no, city..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>
        </div>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">
            {activeTab === "PENDING" && "Pending Charity Registration List"}
            {activeTab === "APPROVED" && "Approved Charity Registration List"}
            {activeTab === "REJECTED" && "Rejected Charity Registration List"}
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            Showing {filteredCharities.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>Charity Reg. No</TableHead>
                <TableHead>Organization</TableHead>
                <TableHead>Account User</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Location</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Payment onboarding</TableHead>
                <TableHead>FCRA controls</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredCharities.length === 0 ? (
                <tr>
                  <td
                    colSpan="10"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No charity registration records found.
                  </td>
                </tr>
              ) : (
                filteredCharities.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="space-y-2">
                        <span className="inline-flex rounded-2xl bg-blue-50 px-3 py-2 text-sm font-bold text-blue-700">
                          {item.charity_registration_number || "N/A"}
                        </span>

                        {item.organization_registration_number && (
                          <p className="text-xs font-semibold text-slate-500">
                            NGO: {item.organization_registration_number}
                          </p>
                        )}
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[260px]">
                        <div className="flex items-start gap-3">
                          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                            <Building2 size={19} />
                          </div>

                          <div>
                            <p className="font-bold text-slate-950">
                              {item.organization_name || "Profile not created"}
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              Contact: {item.contact_person_name || "N/A"}
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              Profile Status:{" "}
                              <span className="font-bold">
                                {item.profile_status || "N/A"}
                              </span>
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              PAN: {item.organization_pan_number || "Not provided"}
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              NGO Darpan: {item.ngo_darpan_id || "Not provided"}
                            </p>

                            <p className="mt-1 text-xs text-slate-500">
                              Tax reference: {item.tax_approval_number || "Not provided"}
                            </p>
                          </div>
                        </div>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[180px]">
                        <p className="font-bold text-slate-950">
                          {item.username || "N/A"}
                        </p>

                        <p className="mt-1 text-xs text-slate-500">
                          Charity account
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[230px] space-y-1">
                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Mail size={14} className="text-slate-400" />
                          {item.contact_email || item.email || "N/A"}
                        </p>

                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Phone size={14} className="text-slate-400" />
                          {item.contact_phone || item.phone_number || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[160px]">
                        <p className="flex items-center gap-2 text-sm font-bold text-slate-900">
                          <MapPin size={14} className="text-slate-400" />
                          {item.city || "N/A"}
                        </p>

                        <p className="mt-1 text-sm text-slate-500">
                          {item.state || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={item.status} />
                    </TableCell>

                    <TableCell>{formatDate(item.created_at)}</TableCell>

                    <TableCell>
                      <PaymentOnboardingEditor
                        item={item}
                        loading={actionLoadingKey === `onboarding-${item.charity_profile_id}`}
                        onSubmit={handlePaymentOnboarding}
                      />
                    </TableCell>

                    <TableCell>
                      <FCRAEditor
                        item={item}
                        loading={actionLoadingKey === `fcra-${item.charity_profile_id}`}
                        onSubmit={handleFCRA}
                      />
                    </TableCell>

                    <TableCell>
                      {activeTab === "PENDING" ? (
                        <div className="flex min-w-[260px] gap-2">
                          <button
                            type="button"
                            onClick={() => setRejectTarget(item.id)}
                            disabled={Boolean(actionLoadingKey)}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
                          >
                            {actionLoadingKey === `reject-${item.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <XCircle size={16} />
                            )}
                            Reject
                          </button>

                          <button
                            type="button"
                            onClick={() => handleApprove(item.id)}
                            disabled={Boolean(actionLoadingKey)}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                          >
                            {actionLoadingKey === `approve-${item.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <CheckCircle2 size={16} />
                            )}
                            Approve All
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
      <PromptModal
        open={Boolean(rejectTarget)}
        title="Reject charity registration"
        description="Provide a clear reason. This reason will be saved with the rejected registration."
        placeholder="Enter rejection reason..."
        submitLabel="Reject Registration"
        onCancel={() => setRejectTarget(null)}
        onSubmit={(reason) => {
          const userId = rejectTarget;
          setRejectTarget(null);
          handleReject(userId, reason);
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

function StatusBadge({ status }) {
  const styles = {
    PENDING: "bg-amber-50 text-amber-700",
    APPROVED: "bg-blue-50 text-blue-700",
    REJECTED: "bg-red-50 text-red-700",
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

function PaymentOnboardingEditor({ item, loading, onSubmit }) {
  const [status, setStatus] = useState(
    item.payment_onboarding_status || "NOT_STARTED"
  );
  const [accountId, setAccountId] = useState(
    item.payment_merchant_account_id || ""
  );

  useEffect(() => {
    setStatus(item.payment_onboarding_status || "NOT_STARTED");
    setAccountId(item.payment_merchant_account_id || "");
  }, [item.payment_merchant_account_id, item.payment_onboarding_status]);

  if (!item.charity_profile_id) {
    return <span className="text-xs font-semibold text-slate-400">Profile required</span>;
  }

  return (
    <div className="min-w-[260px] space-y-2">
      <select
        value={status}
        onChange={(event) => setStatus(event.target.value)}
        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
        disabled={loading}
      >
        <option value="NOT_STARTED">Not started</option>
        <option value="PENDING">Pending provider review</option>
        <option value="ACTIVE">Active receiving merchant</option>
        <option value="SUSPENDED">Suspended</option>
      </select>
      <input
        value={accountId}
        onChange={(event) => setAccountId(event.target.value)}
        placeholder="Razorpay linked account ID"
        className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700"
        disabled={loading}
      />
      <button
        type="button"
        onClick={() =>
          onSubmit(item.charity_profile_id, {
            payment_onboarding_status: status,
            payment_merchant_account_id: accountId.trim(),
          })
        }
        disabled={loading}
        className="w-full rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-700 disabled:opacity-60"
      >
        {loading ? "Saving..." : "Save onboarding"}
      </button>
    </div>
  );
}

function FCRAEditor({ item, loading, onSubmit }) {
  const [status, setStatus] = useState(item.fcra_status || "NOT_APPLICABLE");
  const [registrationNumber, setRegistrationNumber] = useState(
    item.fcra_registration_number || ""
  );
  const [priorPermissionReference, setPriorPermissionReference] = useState(
    item.fcra_prior_permission_reference || ""
  );
  const [acceptsForeign, setAcceptsForeign] = useState(
    Boolean(item.accepts_foreign_donations)
  );

  useEffect(() => {
    setStatus(item.fcra_status || "NOT_APPLICABLE");
    setRegistrationNumber(item.fcra_registration_number || "");
    setPriorPermissionReference(item.fcra_prior_permission_reference || "");
    setAcceptsForeign(Boolean(item.accepts_foreign_donations));
  }, [
    item.accepts_foreign_donations,
    item.fcra_prior_permission_reference,
    item.fcra_registration_number,
    item.fcra_status,
  ]);

  if (!item.charity_profile_id) {
    return <span className="text-xs font-semibold text-slate-400">Profile required</span>;
  }

  return (
    <div className="min-w-[260px] space-y-2">
      <select
        value={status}
        onChange={(event) => setStatus(event.target.value)}
        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700"
        disabled={loading}
      >
        <option value="NOT_APPLICABLE">Not applicable</option>
        <option value="PENDING">Pending review</option>
        <option value="REGISTERED">FCRA registered</option>
        <option value="PRIOR_PERMISSION">Prior permission</option>
        <option value="SUSPENDED">Suspended</option>
      </select>
      <input
        value={registrationNumber}
        onChange={(event) => setRegistrationNumber(event.target.value)}
        placeholder="FCRA registration number"
        className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700"
        disabled={loading}
      />
      <input
        value={priorPermissionReference}
        onChange={(event) => setPriorPermissionReference(event.target.value)}
        placeholder="Prior permission reference"
        className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs font-semibold text-slate-700"
        disabled={loading}
      />
      <label className="flex items-center gap-2 text-xs font-semibold text-slate-600">
        <input
          type="checkbox"
          checked={acceptsForeign}
          onChange={(event) => setAcceptsForeign(event.target.checked)}
          disabled={loading}
        />
        Accept foreign contributions
      </label>
      <button
        type="button"
        onClick={() =>
          onSubmit(item.charity_profile_id, {
            fcra_status: status,
            fcra_registration_number: registrationNumber.trim(),
            fcra_prior_permission_reference: priorPermissionReference.trim(),
            accepts_foreign_donations: acceptsForeign,
          })
        }
        disabled={loading}
        className="w-full rounded-xl bg-slate-900 px-3 py-2 text-xs font-bold text-white hover:bg-slate-700 disabled:opacity-60"
      >
        {loading ? "Saving..." : "Save FCRA controls"}
      </button>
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

export default PendingCharitiesPage;
