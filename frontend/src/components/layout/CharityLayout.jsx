import { Menu } from "lucide-react";
import { Outlet } from "react-router-dom";
import CharitySidebar from "./CharitySidebar";

function CharityLayout() {
  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <CharitySidebar />

      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white px-4 py-4 lg:ml-72 lg:px-8">
        <div className="flex items-center justify-between">
          <button
            type="button"
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
          >
            <Menu size={22} />
          </button>

          <div>
            <h2 className="text-lg font-bold text-slate-950">
              Charity Dashboard
            </h2>
            <p className="text-xs text-slate-500">
              Manage registration, campaigns, and received donations.
            </p>
          </div>

          <div className="hidden rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700 sm:block">
            Charity Organization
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

export default CharityLayout;