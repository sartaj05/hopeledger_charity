import { HandCoins } from "lucide-react";

function CharityDonationHistoryPage() {
  return (
    <div className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm">
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
        <HandCoins size={28} />
      </div>

      <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
        Donations
      </p>

      <h1 className="mt-3 text-3xl font-bold text-slate-950">
        Charity donation history
      </h1>

      <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-500">
        This page will be built in Step 11.4. It will show received donation
        records for charity users.
      </p>
    </div>
  );
}

export default CharityDonationHistoryPage;