import {
  ArrowLeft,
  Bell,
  CheckCheck,
  Clock,
  ExternalLink,
  Eye,
  Loader2,
  MailOpen,
  RefreshCw,
  Search,
  Trash2,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import axiosInstance from "../../api/axiosInstance";
import { ConfirmModal } from "../../components/common/ActionModal";
import LoadingSpinner from "../../components/common/LoadingSpinner";
import PaginationControls from "../../components/common/PaginationControls";
import { useClientPagination } from "../../components/common/usePagination";

function NotificationsPage() {
  const navigate = useNavigate();

  const [notifications, setNotifications] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [notificationTypes, setNotificationTypes] = useState([]);

  const [loading, setLoading] = useState(true);
  const [actionLoadingKey, setActionLoadingKey] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);

  async function fetchNotifications() {
    try {
      setLoading(true);
      setError("");

      const params = new URLSearchParams();

      if (statusFilter === "UNREAD") {
        params.append("is_read", "false");
      }

      if (statusFilter === "READ") {
        params.append("is_read", "true");
      }

      if (typeFilter !== "ALL") {
        params.append("notification_type", typeFilter);
      }

      if (searchTerm.trim()) {
        params.append("search", searchTerm.trim());
      }

      const url = params.toString()
        ? `/notifications/?${params.toString()}`
        : "/notifications/";

      const response = await axiosInstance.get(url);
      const data = response.data;

      if (Array.isArray(data)) {
        setNotifications(data);
      } else if (Array.isArray(data.results)) {
        setNotifications(data.results);
        setNotificationTypes(data.notification_types || []);
      } else if (Array.isArray(data.notifications)) {
        setNotifications(data.notifications);
      } else {
        setNotifications([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load notifications."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchNotifications();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, typeFilter]);

  async function handleSearch(event) {
    event.preventDefault();
    await fetchNotifications();
  }

  async function markAsRead(notificationId) {
    try {
      setActionLoadingKey(`read-${notificationId}`);
      setError("");
      setSuccess("");

      await axiosInstance.post(`/notifications/${notificationId}/read/`);

      setSuccess("Notification marked as read.");
      await fetchNotifications();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to mark notification as read."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function markAllAsRead() {
    try {
      setActionLoadingKey("read-all");
      setError("");
      setSuccess("");

      await axiosInstance.post("/notifications/read-all/");

      setSuccess("All notifications marked as read.");
      await fetchNotifications();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to mark all notifications as read."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function deleteNotification(notificationId) {
    try {
      setActionLoadingKey(`delete-${notificationId}`);
      setError("");
      setSuccess("");

      await axiosInstance.delete(`/notifications/${notificationId}/`);

      setSuccess("Notification deleted.");
      await fetchNotifications();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to delete notification."
      );
    } finally {
      setActionLoadingKey("");
    }
  }

  async function openNotification(notification) {
    const target = notification.target_url;
    if (!target || !target.startsWith("/")) return;

    if (!notification.is_read) {
      try {
        await axiosInstance.post(`/notifications/${notification.id}/read/`);
      } catch {
        // Navigation remains useful even if marking the item read fails.
      }
    }

    navigate(target);
  }

  const summary = useMemo(() => {
    const total = notifications.length;
    const unread = notifications.filter((item) => !item.is_read).length;
    const read = notifications.filter((item) => item.is_read).length;

    return { total, unread, read };
  }, [notifications]);
  const notificationPage = useClientPagination(notifications);

  if (loading) {
    return <LoadingSpinner text="Loading notifications..." />;
  }

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <button
            type="button"
            onClick={() => navigate(-1)}
            className="mb-4 inline-flex items-center gap-2 rounded-full border border-slate-300 bg-white px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft size={17} />
            Back
          </button>

          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Notifications
          </p>

          <h1 className="mt-1 text-3xl font-bold text-slate-950">
            Notification Center
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            View approval updates, donation alerts, campaign updates, and system
            messages in one place.
          </p>
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="button"
            onClick={fetchNotifications}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw size={17} />
            Refresh
          </button>

          <button
            type="button"
            onClick={markAllAsRead}
            disabled={actionLoadingKey === "read-all" || summary.unread === 0}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
          >
            {actionLoadingKey === "read-all" ? (
              <Loader2 size={17} className="animate-spin" />
            ) : (
              <CheckCheck size={17} />
            )}
            Mark All Read
          </button>
        </div>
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

      <section className="grid gap-4 md:grid-cols-3">
        <SummaryCard
          title="Total Notifications"
          value={summary.total}
          icon={Bell}
        />
        <SummaryCard title="Unread" value={summary.unread} icon={Clock} />
        <SummaryCard title="Read" value={summary.read} icon={MailOpen} />
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-4 shadow-sm">
        <form
          onSubmit={handleSearch}
          className="grid gap-4 lg:grid-cols-[1fr_200px_220px_140px]"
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
              placeholder="Search title, message, notification type..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(event) => setStatusFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Notifications</option>
            <option value="UNREAD">Unread Only</option>
            <option value="READ">Read Only</option>
          </select>

          <select
            value={typeFilter}
            onChange={(event) => setTypeFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            <option value="ALL">All Notification Types</option>
            {notificationTypes.map((type) => (
              <option key={type.value} value={type.value}>{type.label}</option>
            ))}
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
          <h2 className="text-lg font-bold text-slate-950">
            Notifications List
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Showing {notifications.length} record(s)
          </p>
        </div>

        {notifications.length === 0 ? (
          <div className="p-10 text-center">
            <Bell className="mx-auto text-slate-300" size={52} />

            <h3 className="mt-4 text-xl font-bold text-slate-950">
              No notifications found
            </h3>

            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
              When approvals, donations, or system events happen, notifications
              will appear here.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-200">
            {notificationPage.paginatedItems.map((notification) => (
              <NotificationItem
                key={notification.id}
                notification={notification}
                actionLoadingKey={actionLoadingKey}
                onMarkRead={markAsRead}
                onDelete={setDeleteTarget}
                onOpen={openNotification}
              />
            ))}
          </div>
        )}
        <div className="px-6 pb-5">
          <PaginationControls {...notificationPage} totalItems={notifications.length} onPageChange={notificationPage.setPage} />
        </div>
      </section>
      <ConfirmModal
        open={Boolean(deleteTarget)}
        title="Delete notification?"
        description="This notification will be permanently removed from your notification center."
        confirmLabel="Delete"
        onCancel={() => setDeleteTarget(null)}
        onConfirm={() => {
          const notificationId = deleteTarget;
          setDeleteTarget(null);
          deleteNotification(notificationId);
        }}
      />
    </div>
  );
}

function NotificationItem({
  notification,
  actionLoadingKey,
  onMarkRead,
  onDelete,
  onOpen,
}) {
  const isUnread = !notification.is_read;

  return (
    <div className={isUnread ? "bg-blue-50/50 p-5" : "bg-white p-5"}>
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="flex gap-4">
          <div
            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl ${
              isUnread ? "bg-blue-700 text-white" : "bg-slate-100 text-slate-500"
            }`}
          >
            <Bell size={21} />
          </div>

          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-bold text-slate-950">
                {notification.title || "Notification"}
              </h3>

              {isUnread ? (
                <span className="rounded-full bg-blue-700 px-3 py-1 text-xs font-bold text-white">
                  NEW
                </span>
              ) : (
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">
                  READ
                </span>
              )}

              {notification.notification_type && (
                <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                  {formatLabel(notification.notification_type)}
                </span>
              )}
            </div>

            <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
              {notification.message || notification.description || "No message."}
            </p>

            <div className="mt-3 flex flex-wrap gap-3 text-xs font-medium text-slate-500">
              <span>Created: {formatDateTime(notification.created_at)}</span>

              {notification.read_at && (
                <span>Read: {formatDateTime(notification.read_at)}</span>
              )}

              {notification.target_model && (
                <span>
                  Target: {notification.target_model} #
                  {notification.target_id || "N/A"}
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="flex shrink-0 flex-col gap-2 sm:flex-row">
          {notification.target_url?.startsWith("/") && (
            <button
              type="button"
              onClick={() => onOpen(notification)}
              disabled={Boolean(actionLoadingKey)}
              className="inline-flex items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm font-bold text-blue-700 hover:bg-blue-100 disabled:opacity-60"
            >
              <ExternalLink size={16} />
              Open
            </button>
          )}

          {isUnread && (
            <button
              type="button"
              onClick={() => onMarkRead(notification.id)}
              disabled={Boolean(actionLoadingKey)}
              className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-4 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
            >
              {actionLoadingKey === `read-${notification.id}` ? (
                <Loader2 size={16} className="animate-spin" />
              ) : (
                <Eye size={16} />
              )}
              Mark Read
            </button>
          )}

          <button
            type="button"
            onClick={() => onDelete(notification.id)}
            disabled={Boolean(actionLoadingKey)}
            className="inline-flex items-center justify-center gap-2 rounded-full border border-red-200 bg-red-50 px-4 py-2.5 text-sm font-bold text-red-700 hover:bg-red-100 disabled:opacity-60"
          >
            {actionLoadingKey === `delete-${notification.id}` ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Trash2 size={16} />
            )}
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}

function SummaryCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={22} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function formatLabel(value) {
  if (!value) return "N/A";
  return String(value).replaceAll("_", " ");
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default NotificationsPage;
