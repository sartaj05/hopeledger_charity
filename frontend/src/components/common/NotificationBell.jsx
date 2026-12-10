import { Bell, CheckCheck, Loader2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import axiosInstance from "../../api/axiosInstance";
import { getCurrentUser } from "../../utils/authStorage";
import { useI18n } from "../../i18n/I18nProvider";

function getNotificationPath() {
  const user = getCurrentUser();

  if (user?.role === "SUPERADMIN" || user?.role === "VERIFICATION_OFFICER") {
    return "/superadmin/notifications";
  }

  if (user?.role === "CHARITY") {
    return "/charity/notifications";
  }

  return "/user/notifications";
}

function NotificationBell() {
  const dropdownRef = useRef(null);
  const notificationPath = getNotificationPath();
  const { t } = useI18n();

  const [open, setOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  async function fetchNotifications() {
    try {
      setLoading(true);

      const response = await axiosInstance.get("/notifications/?limit=5");
      const data = response.data;

      let list = [];

      if (Array.isArray(data)) {
        list = data;
      } else if (Array.isArray(data.results)) {
        list = data.results;
      } else if (Array.isArray(data.notifications)) {
        list = data.notifications;
      }

      setNotifications(list);

      if (typeof data.unread_count === "number") {
        setUnreadCount(data.unread_count);
      } else {
        setUnreadCount(list.filter((item) => !item.is_read).length);
      }
    } catch {
      setNotifications([]);
      setUnreadCount(0);
    } finally {
      setLoading(false);
    }
  }

  async function markAllAsRead() {
    try {
      setActionLoading(true);
      await axiosInstance.post("/notifications/read-all/");
      await fetchNotifications();
    } catch {
      // Header should not explode because notifications had a bad morning.
    } finally {
      setActionLoading(false);
    }
  }

  useEffect(() => {
    fetchNotifications();

    const intervalId = window.setInterval(fetchNotifications, 30000);

    return () => window.clearInterval(intervalId);
  }, []);

  useEffect(() => {
    function handleClickOutside(event) {
      if (!dropdownRef.current) return;

      if (!dropdownRef.current.contains(event.target)) {
        setOpen(false);
      }
    }

    document.addEventListener("mousedown", handleClickOutside);

    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div ref={dropdownRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="relative inline-flex h-11 w-11 items-center justify-center rounded-2xl border border-slate-200 bg-white text-slate-700 shadow-sm hover:bg-slate-50"
      >
        <Bell size={20} />

        {unreadCount > 0 && (
          <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[11px] font-bold text-white">
            {unreadCount > 9 ? "9+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 top-14 z-[999] w-96 overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl">
          <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-5 py-4">
            <div>
              <h3 className="text-sm font-bold text-slate-950">
                {t("notifications")}
              </h3>
              <p className="mt-0.5 text-xs text-slate-500">
                {t("unread_notifications", { count: unreadCount })}
              </p>
            </div>

            <button
              type="button"
              onClick={markAllAsRead}
              disabled={actionLoading || unreadCount === 0}
              className="inline-flex items-center gap-1 rounded-full bg-blue-700 px-3 py-2 text-xs font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
            >
              {actionLoading ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <CheckCheck size={14} />
              )}
              {t("read_all")}
            </button>
          </div>

          <div className="max-h-96 overflow-y-auto">
            {loading ? (
              <div className="flex items-center justify-center gap-2 p-8 text-sm font-bold text-slate-500">
                <Loader2 size={18} className="animate-spin" />
                Loading...
              </div>
            ) : notifications.length === 0 ? (
              <div className="p-8 text-center">
                <Bell className="mx-auto text-slate-300" size={42} />
                <p className="mt-3 text-sm font-bold text-slate-700">
                  {t("no_notifications")}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Suspiciously peaceful.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {notifications.map((item) => (
                  <Link
                    key={item.id}
                    to={notificationPath}
                    onClick={() => setOpen(false)}
                    className={`block px-5 py-4 hover:bg-slate-50 ${
                      !item.is_read ? "bg-blue-50/60" : "bg-white"
                    }`}
                  >
                    <div className="flex gap-3">
                      <div
                        className={`mt-0.5 h-2.5 w-2.5 shrink-0 rounded-full ${
                          !item.is_read ? "bg-blue-700" : "bg-slate-300"
                        }`}
                      />

                      <div>
                        <p className="line-clamp-1 text-sm font-bold text-slate-950">
                          {item.title || "Notification"}
                        </p>

                        <p className="mt-1 line-clamp-2 text-xs leading-5 text-slate-500">
                          {item.message || item.description || "No message."}
                        </p>

                        <p className="mt-2 text-[11px] font-medium text-slate-400">
                          {formatDateTime(item.created_at)}
                        </p>
                      </div>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="border-t border-slate-200 bg-white p-3">
            <Link
              to={notificationPath}
              onClick={() => setOpen(false)}
              className="flex w-full items-center justify-center rounded-full bg-slate-950 px-4 py-2.5 text-sm font-bold text-white hover:bg-slate-800"
            >
              {t("view_all_notifications")}
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

function formatDateTime(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default NotificationBell;
