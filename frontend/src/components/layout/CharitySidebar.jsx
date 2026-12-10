import {
  BadgeCheck,
  Bell,
  Building2,
  ClipboardList,
  FileCheck,
  HandCoins,
  Home,
  LogOut,
  PlusCircle,
  UserCircle,
  X,
  WalletCards,
  RotateCcw,
  FileSpreadsheet,
  ShieldAlert,
  Globe2,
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
    path: "/charity/dashboard",
    icon: Home,
  },
  {
    label: "Notifications",
    key: "notifications",
    path: "/charity/notifications",
    icon: Bell,
  },
  {
    label: "Registration Status",
    key: "registration_status",
    path: "/charity/profile",
    icon: BadgeCheck,
  },
  {
    label: "KYC Documents",
    key: "kyc_documents",
    path: "/charity/documents",
    icon: FileCheck,
  },
  {
    label: "Create Campaign",
    key: "create_campaign",
    path: "/charity/campaigns/create",
    icon: PlusCircle,
  },
  {
    label: "My Campaigns",
    key: "my_campaigns",
    path: "/charity/campaigns",
    icon: ClipboardList,
  },
  {
    label: "Donation History",
    key: "donation_history",
    path: "/charity/donations",
    icon: HandCoins,
  },
  {
    label: "Payout Ledger",
    key: "payout_ledger",
    path: "/charity/payouts",
    icon: WalletCards,
  },
  {
    label: "Refund Requests",
    key: "refund_requests",
    path: "/charity/refunds",
    icon: RotateCcw,
  },
  {
    label: "Tax Compliance",
    key: "tax_compliance",
    path: "/charity/tax-compliance",
    icon: FileSpreadsheet,
  },
  {
    label: "KYC Alerts",
    key: "kyc_alerts",
    path: "/charity/kyc-alerts",
    icon: ShieldAlert,
  },
  {
    label: "FCRA Reviews",
    key: "fcra_reviews",
    path: "/charity/fcra-verifications",
    icon: Globe2,
  },
];

function CharitySidebar({ mobileOpen = false, onClose = () => {} }) {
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
              <Building2 size={23} />
            </div>

            <div>
              <h1 className="text-lg font-bold text-slate-950">
                {t("charity_panel")}
              </h1>
              <p className="text-xs text-slate-500">
                {t("organization_dashboard")}
              </p>
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" aria-label="Close navigation"><X size={20} /></button>
        </div>

        <div className="px-4 py-4">
          <div className="rounded-2xl bg-blue-50 px-4 py-3">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-white text-blue-700 ring-1 ring-blue-100">
                <UserCircle size={20} />
              </div>

              <div className="min-w-0">
                <p className="text-xs font-bold text-blue-700">{t("logged_in_as")}</p>
                <p className="mt-1 truncate text-sm font-bold text-slate-900">
                  {user?.email || "Charity User"}
                </p>
              </div>
            </div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-4 pb-4">
          {menuItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/charity/campaigns"}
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
      description={t("logout_charity")}
      confirmLabel={t("logout")}
      onCancel={() => setLogoutOpen(false)}
      onConfirm={handleLogout}
      tone="red"
    />
    </>
  );
}

export default CharitySidebar;
