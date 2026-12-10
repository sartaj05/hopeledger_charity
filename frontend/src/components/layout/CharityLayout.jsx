import { Menu } from "lucide-react";
import { useState } from "react";
import { Outlet } from "react-router-dom";
import CharitySidebar from "./CharitySidebar";
import NotificationBell from "../common/NotificationBell";
import ChatbotWidget from "../../features/chatbot/ChatbotWidget";
import LanguageSwitcher from "../common/LanguageSwitcher";
import { useI18n } from "../../i18n/I18nProvider";
function CharityLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { t } = useI18n();
  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <CharitySidebar mobileOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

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
            <h2 className="text-lg font-bold text-slate-950">
              {t("organization_dashboard")}
            </h2>
            <p className="text-xs text-slate-500">
              {t("manage_registration")}
            </p>
          </div>
          <div className="flex items-center gap-2"><LanguageSwitcher /><NotificationBell /></div>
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

export default CharityLayout;
