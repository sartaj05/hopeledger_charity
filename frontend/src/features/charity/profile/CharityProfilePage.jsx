import { Building2 } from "lucide-react";

function CharityProfilePage() {
  return (
    <div className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <Building2 size={28} />
      </div>

      <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
        Charity Profile
      </p>

      <h1 className="mt-3 text-3xl font-bold text-slate-950">
        Charity registration and approval status
      </h1>

      <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
        This page will be built in Step 11.2. It will allow charity users to
        register organization details and view approval status.
      </p>
    </div>
  );
}

export default CharityProfilePage;