import {
  BarChart3,
  Bell,
  Building2,
  ClipboardCheck,
  ClipboardList,
  FileClock,
  HandCoins,
  Home,
  LogOut,
  ShieldAlert,
  Users,
  X,
  LifeBuoy,
  Rocket,
  ArrowLeftRight,
  RotateCcw,
  Webhook,
  MailCheck,
  CalendarClock,
  Globe2,
  DatabaseZap,
  FileText,
  Bot,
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
    path: "/superadmin/dashboard",
    icon: Home,
  },
  {
    label: "Notifications",
    key: "notifications",
    path: "/superadmin/notifications",
    icon: Bell,
  },
  {
    label: "Launch Readiness",
    key: "launch_readiness",
    path: "/superadmin/launch-readiness",
    icon: Rocket,
  },
  {
    label: "Users",
    key: "users",
    path: "/superadmin/users",
    icon: Users,
  },
  {
    label: "Charities",
    key: "charities",
    path: "/superadmin/charities",
    icon: Building2,
  },
  {
    label: "Campaigns",
    key: "campaigns",
    path: "/superadmin/campaigns",
    icon: ClipboardCheck,
  },
  {
    label: "Help Requests",
    key: "help_requests",
    path: "/superadmin/help-requests",
    icon: ClipboardList,
  },
  {
    label: "Donations",
    key: "donations",
    path: "/superadmin/donations",
    icon: HandCoins,
  },
  {
    label: "Settlement Reconciliation",
    key: "settlement_reconciliation",
    path: "/superadmin/settlements",
    icon: ArrowLeftRight,
  },
  {
    label: "Refund Approvals",
    key: "refund_approvals",
    path: "/superadmin/refunds",
    icon: RotateCcw,
  },
  {
    label: "Webhook Replays",
    key: "webhook_replays",
    path: "/superadmin/webhooks",
    icon: Webhook,
  },
  {
    label: "Receipt Delivery",
    key: "receipt_delivery",
    path: "/superadmin/receipts",
    icon: MailCheck,
  },
  {
    label: "KYC Alerts",
    key: "kyc_alerts",
    path: "/superadmin/kyc-alerts",
    icon: CalendarClock,
  },
  {
    label: "FCRA Reviews",
    key: "fcra_reviews",
    path: "/superadmin/fcra-verifications",
    icon: Globe2,
  },
  {
    label: "DPDP Retention",
    key: "dpdp_retention",
    path: "/superadmin/dpdp-retention",
    icon: DatabaseZap,
  },
  {
    label: "Legal Documents",
    key: "legal_documents",
    path: "/superadmin/legal-documents",
    icon: FileText,
  },
  {
    label: "Chatbot Knowledge",
    key: "chatbot_knowledge",
    path: "/superadmin/chatbot-knowledge",
    icon: Bot,
  },
  {
    label: "Fraud Alerts",
    key: "fraud_alerts",
    path: "/superadmin/fraud",
    icon: ShieldAlert,
  },
  {
    label: "Analytics",
    key: "analytics",
    path: "/superadmin/analytics",
    icon: BarChart3,
  },
  {
    label: "Advanced Reports",
    key: "advanced_reports",
    path: "/superadmin/reports",
    icon: FileText,
  },
  {
    label: "Audit Logs",
    key: "audit_logs",
    path: "/superadmin/audit-logs",
    icon: FileClock,
  },
  {
    label: "Support",
    key: "support",
    path: "/superadmin/support",
    icon: LifeBuoy,
  },
];

function SuperAdminSidebar({ mobileOpen = false, onClose = () => {} }) {
  const navigate = useNavigate();
  const user = getCurrentUser();
  const isVerificationOfficer = user?.role === "VERIFICATION_OFFICER";
  const { t } = useI18n();
  const [logoutOpen, setLogoutOpen] = useState(false);

  const visibleMenuItems = isVerificationOfficer
    ? menuItems.filter((item) =>
        ["/superadmin/dashboard", "/superadmin/notifications", "/superadmin/charities", "/superadmin/campaigns", "/superadmin/help-requests"].includes(item.path)
      )
    : menuItems;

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
      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation"
          onClick={onClose}
          className="fixed inset-0 z-20 bg-slate-950/40 lg:hidden"
        />
      )}
    <aside className={`fixed left-0 top-0 z-30 h-screen w-72 border-r border-slate-200 bg-white transition-transform lg:block ${mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"}`}>
      <div className="flex h-full flex-col">
        <div className="flex items-start justify-between border-b border-slate-200 px-6 py-5">
          <div>
          <h1 className="text-xl font-bold text-slate-900">
            {isVerificationOfficer ? "Verification Officer" : "SuperAdmin"}
          </h1>
          <p className="mt-1 text-xs text-slate-500">
            Charity Transparency Platform
          </p>
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" aria-label="Close navigation"><X size={20} /></button>
        </div>

        <div className="px-4 py-4">
          <div className="rounded-2xl bg-blue-50 px-4 py-3">
            <p className="text-xs font-medium text-blue-700">{t("logged_in_as")}</p>
            <p className="mt-1 truncate text-sm font-semibold text-slate-900">
              {user?.email || "SuperAdmin"}
            </p>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-4 pb-4">
          {visibleMenuItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/superadmin/dashboard"}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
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
            className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium text-red-600 hover:bg-red-50"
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
      description={t("logout_admin")}
      confirmLabel={t("logout")}
      onCancel={() => setLogoutOpen(false)}
      onConfirm={handleLogout}
      tone="red"
    />
    </>
  );
}

export default SuperAdminSidebar;
