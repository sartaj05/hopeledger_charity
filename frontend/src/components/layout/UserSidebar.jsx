import {
  Bell,
  Building2,
  ClipboardList,
  HandCoins,
  HeartHandshake,
  Home,
  LogOut,
  PlusCircle,
  LifeBuoy,
  Target,
  UserCircle,
  ShieldCheck,
  Globe2,
  X,
} from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { clearAuthData, getCurrentUser, getRefreshToken } from "../../utils/authStorage";
import axiosInstance from "../../api/axiosInstance";
import { ConfirmModal } from "../common/ActionModal";
import { useState } from "react";
import { useI18n } from "../../i18n/I18nProvider";

const menuItems = [
  {
    label: "Dashboard",
    key: "dashboard",
    path: "/user/dashboard",
    icon: Home,
    end: true,
  },
  {
    label: "My Profile",
    key: "profile",
    path: "/user/profile",
    icon: UserCircle,
    end: true,
  },
  {
    label: "Notifications",
    key: "notifications",
    path: "/user/notifications",
    icon: Bell,
    end: true,
  },
  {
    label: "Privacy & Data Rights",
    key: "privacy",
    path: "/user/privacy",
    icon: ShieldCheck,
    end: true,
  },
  {
    label: "Donate Campaigns",
    key: "donate_campaigns",
    path: "/user/campaigns",
    icon: Target,
    end: true,
  },
  {
    label: "Donate Charities",
    key: "donate_charities",
    path: "/user/charities/donate",
    icon: Building2,
    end: true,
  },
  {
    label: "Donate Help Requests",
    key: "donate_help_requests",
    path: "/user/help-requests/donate",
    icon: HeartHandshake,
    end: true,
  },
  {
    label: "Create Help Request",
    key: "create_help_request",
    path: "/user/help-requests/create",
    icon: PlusCircle,
    end: true,
  },
  {
    label: "My Help Requests",
    key: "my_help_requests",
    path: "/user/help-requests",
    icon: ClipboardList,
    end: true,
  },
  {
    label: "Donation History",
    key: "donation_history",
    path: "/user/donations",
    icon: HandCoins,
    end: true,
  },
  {
    label: "FCRA Status",
    key: "fcra_status",
    path: "/user/fcra-verifications",
    icon: Globe2,
    end: true,
  },
  {
    label: "Support",
    key: "support",
    path: "/user/support",
    icon: LifeBuoy,
    end: true,
  },
];

function UserSidebar({ mobileOpen = false, onClose = () => {} }) {
  const navigate = useNavigate();
  const user = getCurrentUser();
  const { t } = useI18n();
  const [logoutOpen, setLogoutOpen] = useState(false);

  async function handleLogout() {
    setLogoutOpen(false);
    try {
      await axiosInstance.post("/accounts/logout/", { refresh: getRefreshToken() });
    } finally {
      clearAuthData();
      navigate("/login");
    }
  }

  return (
    <>
      {mobileOpen && <button type="button" onClick={onClose} aria-label="Close navigation" className="fixed inset-0 z-20 bg-slate-950/40 lg:hidden" />}
    <aside className={`fixed left-0 top-0 z-30 h-screen w-72 border-r border-slate-200 bg-white transition-transform lg:block ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}>
      <div className="flex h-full flex-col">
        <div className="flex items-start justify-between border-b border-slate-200 px-6 py-5">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white">
              <HeartHandshake size={23} />
            </div>

            <div>
              <h1 className="text-lg font-bold text-slate-950">{t("user_panel")}</h1>
              <p className="text-xs text-slate-500">{t("help_donations")}</p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" aria-label="Close navigation"><X size={20} /></button>
        </div>

        <div className="px-4 py-4">
          <div className="rounded-2xl bg-blue-50 px-4 py-3">
            <p className="text-xs font-bold text-blue-700">{t("logged_in_as")}</p>
            <p className="mt-1 truncate text-sm font-bold text-slate-900">
              {user?.email || "Normal User"}
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-4 pb-4">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-bold transition ${
                    isActive
                      ? "bg-blue-700 text-white"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-950"
                  }`
                }
              >
                <Icon size={18} />
                {t(item.key)}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 p-4">
          <button
            type="button"
            onClick={() => setLogoutOpen(true)}
            className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-bold text-red-600 hover:bg-red-50"
          >
            <LogOut size={18} />
            {t("logout")}
          </button>
        </div>
      </div>
    </aside>
    <ConfirmModal
      open={logoutOpen}
      title={t("logout_title")}
      description={t("logout_user")}
      confirmLabel={t("logout")}
      onCancel={() => setLogoutOpen(false)}
      onConfirm={handleLogout}
      tone="red"
    />
    </>
  );
}

export default UserSidebar;
