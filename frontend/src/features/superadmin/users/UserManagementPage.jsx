import {
  BadgeCheck,
  Ban,
  Building2,
  CheckCircle2,
  Eye,
  Loader2,
  Mail,
  Phone,
  RefreshCw,
  Search,
  ShieldCheck,
  User,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import axiosInstance from "../../../api/axiosInstance";
import { ConfirmModal } from "../../../components/common/ActionModal";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import PaginationControls from "../../../components/common/PaginationControls";
import { useClientPagination } from "../../../components/common/usePagination";

function UserManagementPage() {
  const [users, setUsers] = useState([]);
  const [summary, setSummary] = useState(null);
  const [selectedUser, setSelectedUser] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [roleFilter, setRoleFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoadingKey, setActionLoadingKey] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [blockTarget, setBlockTarget] = useState(null);
  const userPage = useClientPagination(users);

  async function fetchUsers() {
    try {
      setLoading(true);
      setError("");

      const params = new URLSearchParams();

      if (searchTerm.trim()) {
        params.append("search", searchTerm.trim());
      }

      if (roleFilter !== "ALL") {
        params.append("role", roleFilter);
      }

      if (statusFilter !== "ALL") {
        params.append("status", statusFilter);
      }

      const url = params.toString()
        ? `/accounts/admin/users/?${params.toString()}`
        : "/accounts/admin/users/";

      const response = await axiosInstance.get(url);

      setUsers(response.data.results || []);
      setSummary(response.data.summary || null);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load users."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchUsers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [roleFilter, statusFilter]);

  async function handleSearch(event) {
    event.preventDefault();
    await fetchUsers();
  }

  async function openUserDetail(userId) {
    try {
      setDetailLoading(true);
      setError("");

      const response = await axiosInstance.get(`/accounts/admin/users/${userId}/`);
      setSelectedUser(response.data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load user detail."
      );
    } finally {
      setDetailLoading(false);
    }
  }

  async function blockUser(userId) {
    try {
      setActionLoadingKey(`block-${userId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/accounts/admin/users/${userId}/block/`);

      setSuccess("User blocked successfully.");
      await fetchUsers();

      if (selectedUser?.id === userId) {
        setSelectedUser(null);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to block user."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function unblockUser(userId) {
    try {
      setActionLoadingKey(`unblock-${userId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/accounts/admin/users/${userId}/unblock/`);

      setSuccess("User unblocked successfully.");
      await fetchUsers();

      if (selectedUser?.id === userId) {
        setSelectedUser(null);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to unblock user."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  if (loading) {
    return <LoadingSpinner text="Loading user management..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            SuperAdmin
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            User Management
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Search, view, block, and unblock platform users from your custom
            dashboard.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchUsers}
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
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-bold text-blue-700">
          {success}
        </div>
      )}

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <SummaryCard
          title="Total Users"
          value={summary?.total_users ?? 0}
          icon={Users}
        />
        <SummaryCard
          title="Normal Users"
          value={summary?.normal_users ?? 0}
          icon={User}
        />
        <SummaryCard
          title="Charities"
          value={summary?.charity_users ?? 0}
          icon={Building2}
        />
        <SummaryCard
          title="Blocked"
          value={summary?.blocked_users ?? 0}
          icon={Ban}
        />
      </section>

      <section className="grid gap-5 md:grid-cols-3">
        <SummaryCard
          title="Active"
          value={summary?.active_users ?? 0}
          icon={CheckCircle2}
        />
        <SummaryCard
          title="Pending"
          value={summary?.pending_users ?? 0}
          icon={ShieldCheck}
        />
        <SummaryCard
          title="SuperAdmins"
          value={summary?.superadmins ?? 0}
          icon={BadgeCheck}
        />
        <SummaryCard
          title="Verification Officers"
          value={summary?.verification_officers ?? 0}
          icon={ShieldCheck}
        />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 xl:grid-cols-[1fr_auto_auto_auto]"
        >
          <div className="relative">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search username, email, phone, charity reg no..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <select
            value={roleFilter}
            onChange={(event) => setRoleFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Roles</option>
            <option value="NORMAL_USER">Normal User</option>
            <option value="CHARITY">Charity</option>
            <option value="VERIFICATION_OFFICER">Verification Officer</option>
            <option value="SUPERADMIN">SuperAdmin</option>
          </select>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Status</option>
            <option value="ACTIVE">Active</option>
            <option value="PENDING">Pending</option>
            <option value="BLOCKED">Blocked</option>
            <option value="INACTIVE">Inactive</option>
          </select>

          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
          >
            <Search size={17} />
            Search
          </button>
        </form>
      </section>

      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-200 bg-slate-50 px-6 py-4">
          <h2 className="text-lg font-bold text-slate-950">Platform Users</h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {users.length} record(s)
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-white">
              <tr>
                <TableHead>User</TableHead>
                <TableHead>Contact</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>Verified</TableHead>
                <TableHead>Joined</TableHead>
                <TableHead>Action</TableHead>
              </tr>
            </thead>

            <tbody className="divide-y divide-slate-200 bg-white">
              {users.length === 0 ? (
                <tr>
                  <td
                    colSpan="7"
                    className="px-6 py-12 text-center text-sm font-medium text-slate-500"
                  >
                    No users found. Either the filters are strict, or the
                    database is doing its mysterious little silence routine.
                  </td>
                </tr>
              ) : (
                userPage.paginatedItems.map((user) => (
                  <tr key={user.id} className="hover:bg-slate-50">
                    <TableCell>
                      <div className="flex min-w-[220px] items-center gap-3">
                        <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                          <User size={18} />
                        </div>

                        <div>
                          <p className="font-bold text-slate-950">
                            {user.username || "N/A"}
                          </p>
                          <p className="mt-1 text-xs text-slate-500">
                            ID #{user.id}
                          </p>
                        </div>
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[230px] space-y-1">
                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Mail size={14} className="text-slate-400" />
                          {user.email || "N/A"}
                        </p>

                        <p className="flex items-center gap-2 text-sm text-slate-600">
                          <Phone size={14} className="text-slate-400" />
                          {user.phone_number || "N/A"}
                        </p>
                      </div>
                    </TableCell>

                    <TableCell>
                      <RoleBadge role={user.role} />
                    </TableCell>

                    <TableCell>
                      <StatusBadge status={user.status_label} />
                    </TableCell>

                    <TableCell>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-bold ${
                          user.is_verified
                            ? "bg-blue-50 text-blue-700"
                            : "bg-amber-50 text-amber-700"
                        }`}
                      >
                        {user.is_verified ? "VERIFIED" : "NOT VERIFIED"}
                      </span>
                    </TableCell>

                    <TableCell>
                      <div className="min-w-[150px]">
                        {formatDateTime(user.created_at)}
                      </div>
                    </TableCell>

                    <TableCell>
                      <div className="flex min-w-[250px] gap-2">
                        <button
                          type="button"
                          onClick={() => openUserDetail(user.id)}
                          disabled={detailLoading}
                          className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
                        >
                          <Eye size={16} />
                          View
                        </button>

                        {user.is_blocked ? (
                          <button
                            type="button"
                            onClick={() => unblockUser(user.id)}
                            disabled={Boolean(actionLoadingKey)}
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                          >
                            {actionLoadingKey === `unblock-${user.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <UserCheck size={16} />
                            )}
                            Unblock
                          </button>
                        ) : (
                          <button
                            type="button"
                            onClick={() => blockUser(user.id)}
                            disabled={
                              Boolean(actionLoadingKey) ||
                              user.role === "SUPERADMIN"
                            }
                            className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-bold text-red-700 hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            {actionLoadingKey === `block-${user.id}` ? (
                              <Loader2 size={16} className="animate-spin" />
                            ) : (
                              <Ban size={16} />
                            )}
                            Block
                          </button>
                        )}
                      </div>
                    </TableCell>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="px-6 pb-5">
          <PaginationControls {...userPage} totalItems={users.length} onPageChange={userPage.setPage} />
        </div>
      </section>

      <UserDetailModal
        user={selectedUser}
        loading={detailLoading}
        onClose={() => setSelectedUser(null)}
        onBlock={(userId) => setBlockTarget(userId)}
        onUnblock={unblockUser}
        actionLoadingKey={actionLoadingKey}
      />

      <ConfirmModal
        open={Boolean(blockTarget)}
        title="Block this user?"
        description="This user will not be able to use the platform until a SuperAdmin unblocks the account."
        confirmLabel="Block User"
        onCancel={() => setBlockTarget(null)}
        onConfirm={() => {
          const userId = blockTarget;
          setBlockTarget(null);
          blockUser(userId);
        }}
      />
    </div>
  );
}

function UserDetailModal({
  user,
  loading,
  onClose,
  onBlock,
  onUnblock,
  actionLoadingKey,
}) {
  if (!user && !loading) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm">
      <div className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-[2rem] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              User Detail
            </p>
            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Platform user profile
            </h2>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={22} />
          </button>
        </div>

        {loading ? (
          <div className="mt-8 flex items-center justify-center gap-3 rounded-3xl bg-slate-50 p-10 text-sm font-bold text-slate-600">
            <Loader2 size={20} className="animate-spin" />
            Loading user detail...
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            <div className="grid gap-4 md:grid-cols-2">
              <DetailBox label="Username" value={user.username || "N/A"} />
              <DetailBox label="Email" value={user.email || "N/A"} />
              <DetailBox label="Phone" value={user.phone_number || "N/A"} />
              <DetailBox label="Role" value={formatRole(user.role)} />
              <DetailBox label="Status" value={user.status_label || "N/A"} />
              <DetailBox
                label="Verified"
                value={user.is_verified ? "Yes" : "No"}
              />
              <DetailBox
                label="Active"
                value={user.is_active ? "Yes" : "No"}
              />
              <DetailBox
                label="Blocked"
                value={user.is_blocked ? "Yes" : "No"}
              />
              <DetailBox
                label="Joined"
                value={formatDateTime(user.created_at || user.date_joined)}
              />
              <DetailBox
                label="Last Login"
                value={formatDateTime(user.last_login)}
              />
            </div>

            {user.charity_registration_number && (
              <DetailBox
                label="Platform Charity Registration Number"
                value={user.charity_registration_number}
                strong
              />
            )}

            {user.charity_profile && (
              <div className="rounded-3xl border border-blue-100 bg-blue-50 p-5">
                <h3 className="text-lg font-bold text-slate-950">
                  Charity Profile
                </h3>

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <DetailBox
                    label="Organization"
                    value={user.charity_profile.organization_name}
                  />
                  <DetailBox
                    label="Govt/NGO Registration"
                    value={user.charity_profile.registration_number}
                  />
                  <DetailBox
                    label="Profile Status"
                    value={user.charity_profile.verification_status}
                  />
                  <DetailBox
                    label="Location"
                    value={`${user.charity_profile.city || "N/A"}, ${
                      user.charity_profile.state || "N/A"
                    }`}
                  />
                </div>
              </div>
            )}

            {user.role !== "SUPERADMIN" && (
              <div className="flex flex-col gap-3 sm:flex-row">
                {user.is_blocked ? (
                  <button
                    type="button"
                    onClick={() => onUnblock(user.id)}
                    disabled={Boolean(actionLoadingKey)}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
                  >
                    {actionLoadingKey === `unblock-${user.id}` ? (
                      <Loader2 size={17} className="animate-spin" />
                    ) : (
                      <UserCheck size={17} />
                    )}
                    Unblock User
                  </button>
                ) : (
                  <button
                    type="button"
                    onClick={() => onBlock(user.id)}
                    disabled={Boolean(actionLoadingKey)}
                    className="inline-flex flex-1 items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-5 py-3 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
                  >
                    {actionLoadingKey === `block-${user.id}` ? (
                      <Loader2 size={17} className="animate-spin" />
                    ) : (
                      <Ban size={17} />
                    )}
                    Block User
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>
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

function DetailBox({ label, value, strong = false }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>
      <p
        className={`mt-1 break-words ${
          strong
            ? "text-lg font-bold text-blue-700"
            : "text-sm font-bold text-slate-950"
        }`}
      >
        {value || "N/A"}
      </p>
    </div>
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

function RoleBadge({ role }) {
  const styles = {
    NORMAL_USER: "bg-slate-100 text-slate-700",
    CHARITY: "bg-blue-50 text-blue-700",
    SUPERADMIN: "bg-purple-50 text-purple-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-bold ${
        styles[role] || "bg-slate-100 text-slate-700"
      }`}
    >
      {formatRole(role)}
    </span>
  );
}

function StatusBadge({ status }) {
  const styles = {
    ACTIVE: "bg-blue-50 text-blue-700",
    PENDING: "bg-amber-50 text-amber-700",
    BLOCKED: "bg-red-50 text-red-700",
    INACTIVE: "bg-slate-100 text-slate-700",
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

function formatRole(role) {
  if (!role) return "N/A";
  return role.replaceAll("_", " ");
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default UserManagementPage;
