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

const menuItems = [
  {
    label: "Dashboard",
    path: "/superadmin/dashboard",
    icon: Home,
  },
  {
    label: "Notifications",
    path: "/superadmin/notifications",
    icon: Bell,
  },
  {
    label: "Launch Readiness",
    path: "/superadmin/launch-readiness",
    icon: Rocket,
  },
  {
    label: "Users",
    path: "/superadmin/users",
    icon: Users,
  },
  {
    label: "Charities",
    path: "/superadmin/charities",
    icon: Building2,
  },
  {
    label: "Campaigns",
    path: "/superadmin/campaigns",
    icon: ClipboardCheck,
  },
  {
    label: "Help Requests",
    path: "/superadmin/help-requests",
    icon: ClipboardList,
  },
  {
    label: "Donations",
    path: "/superadmin/donations",
    icon: HandCoins,
  },
  {
    label: "Settlement Reconciliation",
    path: "/superadmin/settlements",
    icon: ArrowLeftRight,
  },
  {
    label: "Refund Approvals",
    path: "/superadmin/refunds",
    icon: RotateCcw,
  },
  {
    label: "Webhook Replays",
    path: "/superadmin/webhooks",
    icon: Webhook,
  },
  {
    label: "Receipt Delivery",
    path: "/superadmin/receipts",
    icon: MailCheck,
  },
  {
    label: "KYC Alerts",
    path: "/superadmin/kyc-alerts",
    icon: CalendarClock,
  },
  {
    label: "FCRA Reviews",
    path: "/superadmin/fcra-verifications",
    icon: Globe2,
  },
  {
    label: "DPDP Retention",
    path: "/superadmin/dpdp-retention",
    icon: DatabaseZap,
  },
  {
    label: "Legal Documents",
    path: "/superadmin/legal-documents",
    icon: FileText,
  },
  {
    label: "Chatbot Knowledge",
    path: "/superadmin/chatbot-knowledge",
    icon: Bot,
  },
  {
    label: "Fraud Alerts",
    path: "/superadmin/fraud",
    icon: ShieldAlert,
  },
  {
    label: "Analytics",
    path: "/superadmin/analytics",
    icon: BarChart3,
  },
  {
    label: "Audit Logs",
    path: "/superadmin/audit-logs",
    icon: FileClock,
  },
  {
    label: "Support",
    path: "/superadmin/support",
    icon: LifeBuoy,
  },
];

function SuperAdminSidebar({ mobileOpen = false, onClose = () => {} }) {
  const navigate = useNavigate();
  const user = getCurrentUser();
  const isVerificationOfficer = user?.role === "VERIFICATION_OFFICER";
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
            <p className="text-xs font-medium text-blue-700">Logged in as</p>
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
                {item.label}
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
            Logout
          </button>
        </div>
      </div>
    </aside>
    <ConfirmModal
      open={logoutOpen}
      title="Log out of Charity Trust?"
      description={`Are you sure you want to log out of your ${isVerificationOfficer ? "Verification Officer" : "SuperAdmin"} account?`}
      confirmLabel="Log out"
      onCancel={() => setLogoutOpen(false)}
      onConfirm={handleLogout}
      tone="red"
    />
    </>
  );
}

export default SuperAdminSidebar;
