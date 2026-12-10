import { Menu } from "lucide-react";
import { useState } from "react";
import { Outlet } from "react-router-dom";
import SuperAdminSidebar from "./SuperAdminSidebar";
import NotificationBell from "../common/NotificationBell";
import { getCurrentUser } from "../../utils/authStorage";
import ChatbotWidget from "../../features/chatbot/ChatbotWidget";
function SuperAdminLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const isVerificationOfficer = getCurrentUser()?.role === "VERIFICATION_OFFICER";

  return (
    <div className="min-h-screen bg-slate-100">
      <SuperAdminSidebar
        mobileOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white px-4 py-4 lg:ml-72 lg:px-8">
        <div className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            aria-label="Open navigation"
          >
            <Menu size={22} />
          </button>

          <div>
            <h2 className="text-lg font-bold text-slate-900">
              {isVerificationOfficer ? "Verification Review Dashboard" : "SuperAdmin Dashboard"}
            </h2>
            <p className="text-xs text-slate-500">
              {isVerificationOfficer
                ? "Review charities, campaigns, and help requests."
                : "Manage approvals, donations, users, and transparency."}
            </p>
          </div>
          <NotificationBell />

        </div>
      </header>

      <main className="lg:ml-72">
        <div className="p-4 lg:p-8">
          <Outlet />
        </div>
      </main>
      <ChatbotWidget />
    </div>
  );
}

export default SuperAdminLayout;
