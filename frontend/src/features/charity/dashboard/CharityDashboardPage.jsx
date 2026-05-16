import {
  BadgeCheck,
  Building2,
  ClipboardList,
  HandCoins,
  PlusCircle,
} from "lucide-react";
import { Link } from "react-router-dom";

function CharityDashboardPage() {
  return (
    <div className="space-y-8">
      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Charity Panel
            </p>

            <h1 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
              Manage your charity organization.
            </h1>

            <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
              Register your charity, wait for SuperAdmin approval, create
              donation campaigns, and track received donations from one place.
              Astonishingly, a dashboard that may eventually reduce chaos.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link
                to="/charity/profile"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
              >
                <BadgeCheck size={18} />
                Check Registration Status
              </Link>

              <Link
                to="/charity/campaigns/create"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <PlusCircle size={18} />
                Create Campaign
              </Link>
            </div>
          </div>

          <div className="rounded-3xl bg-[#f8fbff] p-6">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
              <Building2 size={28} />
            </div>

            <h2 className="mt-5 text-xl font-bold text-slate-950">
              Approval required
            </h2>

            <p className="mt-2 text-sm leading-7 text-slate-600">
              Your charity must be approved by SuperAdmin before it appears
              publicly or receives donations. Annoying bureaucracy, but the
              useful kind.
            </p>
          </div>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <StatCard title="Approval Status" value="Pending" icon={BadgeCheck} />
        <StatCard title="Campaigns" value="0" icon={ClipboardList} />
        <StatCard title="Received" value="₹0.00" icon={HandCoins} />
        <StatCard title="Profile" value="Setup" icon={Building2} />
      </section>

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-xl font-bold text-slate-950">
          Next actions
        </h2>

        <div className="mt-5 grid gap-4 md:grid-cols-3">
          <ActionCard
            title="Register charity"
            text="Submit organization details for SuperAdmin verification."
            to="/charity/profile"
          />

          <ActionCard
            title="Create campaigns"
            text="After approval, create donation campaigns for public support."
            to="/charity/campaigns"
          />

          <ActionCard
            title="Track donations"
            text="View donation records received by your charity."
            to="/charity/donations"
          />
        </div>
      </section>
    </div>
  );
}

function StatCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Icon size={24} />
      </div>

      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-2xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function ActionCard({ title, text, to }) {
  return (
    <Link
      to={to}
      className="rounded-3xl border border-slate-200 bg-[#f8fbff] p-5 transition hover:border-blue-200 hover:bg-blue-50"
    >
      <h3 className="text-base font-bold text-slate-950">{title}</h3>
      <p className="mt-2 text-sm leading-6 text-slate-500">{text}</p>
    </Link>
  );
}

export default CharityDashboardPage;