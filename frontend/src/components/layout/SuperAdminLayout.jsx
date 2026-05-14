import { Menu } from "lucide-react";
import { Outlet } from "react-router-dom";
import SuperAdminSidebar from "./SuperAdminSidebar";

function SuperAdminLayout() {
  return (
    <div className="min-h-screen bg-slate-100">
      <SuperAdminSidebar />

      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white px-4 py-4 lg:ml-72 lg:px-8">
        <div className="flex items-center justify-between">
          <button className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden">
            <Menu size={22} />
          </button>

          <div>
            <h2 className="text-lg font-bold text-slate-900">
              SuperAdmin Dashboard
            </h2>
            <p className="text-xs text-slate-500">
              Manage approvals, donations, users, and transparency.
            </p>
          </div>

          <div className="hidden rounded-full bg-green-50 px-3 py-1 text-xs font-semibold text-green-700 sm:block">
            System Online
          </div>
        </div>
      </header>

      <main className="lg:ml-72">
        <div className="p-4 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

export default SuperAdminLayout;