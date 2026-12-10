import { BadgeCheck, HeartHandshake, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";

export default function PublicFooter() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col gap-7 px-4 py-8 sm:px-6 md:flex-row md:items-center md:justify-between lg:px-8">
        <div className="md:max-w-sm">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-700 text-white">
              <HeartHandshake size={20} />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-950">
                Charity Trust
              </h2>
              <p className="text-xs font-medium text-slate-500">
                Donation Transparency
              </p>
            </div>
          </div>
          <p className="mt-3 text-sm leading-6 text-slate-500">
            Verified help, approved charities, and traceable public donation records.
          </p>
        </div>

        <nav aria-label="Footer navigation">
          <h3 className="text-sm font-bold text-slate-950">Explore</h3>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-500">
            <Link className="hover:text-blue-700" to="/">
              How it works
            </Link>
            <Link className="hover:text-blue-700" to="/ledger">
              Public ledger
            </Link>
            <Link className="hover:text-blue-700" to="/register">
              Create account
            </Link>
            <Link className="hover:text-blue-700" to="/legal/privacy">
              Privacy
            </Link>
            <Link className="hover:text-blue-700" to="/legal/terms">
              Terms
            </Link>
            <Link className="hover:text-blue-700" to="/legal/refunds">
              Refunds
            </Link>
            <Link className="hover:text-blue-700" to="/legal/grievance">
              Grievance
            </Link>
          </div>
        </nav>

        <div>
          <h3 className="text-sm font-bold text-slate-950">Built for trust</h3>
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 text-sm text-slate-500">
            <p className="flex items-center gap-2">
              <ShieldCheck className="text-teal-600" size={16} /> Verified workflows
            </p>
            <p className="flex items-center gap-2">
              <BadgeCheck className="text-teal-600" size={16} /> Audited records
            </p>
          </div>
        </div>
      </div>

      <div className="border-t border-slate-200 bg-slate-50 px-4 py-4 text-center text-xs text-slate-500">
        © {new Date().getFullYear()} Charity & Donation Transparency Platform.
        Built for transparency and social impact.
      </div>
    </footer>
  );
}
