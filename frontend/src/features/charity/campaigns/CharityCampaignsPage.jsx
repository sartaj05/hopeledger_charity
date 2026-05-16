import { ClipboardList } from "lucide-react";

function CharityCampaignsPage() {
  return (
    <div className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <ClipboardList size={28} />
      </div>

      <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
        Campaigns
      </p>

      <h1 className="mt-3 text-3xl font-bold text-slate-950">
        Charity campaigns
      </h1>

      <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
        This page will be built in Step 11.3. It will show campaign list and
        campaign creation form.
      </p>
    </div>
  );
}

export default CharityCampaignsPage;