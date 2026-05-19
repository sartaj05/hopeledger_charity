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
} from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { clearAuthData, getCurrentUser } from "../../utils/authStorage";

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
];

function SuperAdminSidebar() {
  const navigate = useNavigate();
  const user = getCurrentUser();

  function handleLogout() {
    clearAuthData();
    navigate("/login");
  }

  return (
    <aside className="fixed left-0 top-0 z-30 hidden h-screen w-72 border-r border-slate-200 bg-white lg:block">
      <div className="flex h-full flex-col">
        <div className="border-b border-slate-200 px-6 py-5">
          <h1 className="text-xl font-bold text-slate-900">SuperAdmin</h1>
          <p className="mt-1 text-xs text-slate-500">
            Charity Transparency Platform
          </p>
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
          {menuItems.map((item) => {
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
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium text-red-600 hover:bg-red-50"
          >
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </div>
    </aside>
  );
}

export default SuperAdminSidebar;