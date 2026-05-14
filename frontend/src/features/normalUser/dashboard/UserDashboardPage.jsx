import { useEffect, useState } from "react";
import { ClipboardList, HandCoins, PlusCircle, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function UserDashboardPage() {
  const [helpRequests, setHelpRequests] = useState([]);
  const [donations, setDonations] = useState([]);
  const [loading, setLoading] = useState(true);

  async function fetchDashboardData() {
    try {
      setLoading(true);

      const [requestsResponse, donationsResponse] = await Promise.all([
        axiosInstance.get("/help-requests/my/"),
        axiosInstance.get("/donations/my/"),
      ]);

      setHelpRequests(Array.isArray(requestsResponse.data) ? requestsResponse.data : []);
      setDonations(Array.isArray(donationsResponse.data) ? donationsResponse.data : []);
    } catch {
      setHelpRequests([]);
      setDonations([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading) {
    return <LoadingSpinner text="Loading user dashboard..." />;
  }

  const pendingRequests = helpRequests.filter(
    (item) => item.verification_status === "PENDING"
  ).length;

  const verifiedRequests = helpRequests.filter(
    (item) => item.verification_status === "VERIFIED"
  ).length;

  const totalDonated = donations.reduce(
    (sum, donation) => sum + Number(donation.amount || 0),
    0
  );

  return (
    <div className="space-y-8">
      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm lg:p-8">
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
              Welcome
            </p>
            <h1 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
              Manage your help requests and donations.
            </h1>
            <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-600">
              Create requests, upload documents, wait for verification, and
              track donation history from one place. Shocking, a dashboard that
              actually does dashboard things.
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link
                to="/user/help-requests/create"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-emerald-700 px-6 py-3 text-sm font-bold text-white hover:bg-emerald-800"
              >
                <PlusCircle size={18} />
                Create Help Request
              </Link>

              <Link
                to="/user/help-requests"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                <ClipboardList size={18} />
                View My Requests
              </Link>
            </div>
          </div>

          <div className="rounded-3xl bg-[#f8fbf7] p-6">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <ShieldCheck size={28} />
            </div>
            <h2 className="mt-5 text-xl font-bold text-slate-950">
              Verification first
            </h2>
            <p className="mt-2 text-sm leading-7 text-slate-600">
              Your help request becomes public only after SuperAdmin approval.
              Annoying? Maybe. Safer? Definitely.
            </p>
          </div>
        </div>
      </section>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        <StatCard
          title="Total Requests"
          value={helpRequests.length}
          icon={ClipboardList}
        />
        <StatCard title="Pending" value={pendingRequests} icon={ShieldCheck} />
        <StatCard title="Verified" value={verifiedRequests} icon={ShieldCheck} />
        <StatCard
          title="Total Donated"
          value={`₹${totalDonated.toFixed(2)}`}
          icon={HandCoins}
        />
      </section>
    </div>
  );
}

function StatCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
        <Icon size={24} />
      </div>
      <p className="text-sm font-bold text-slate-500">{title}</p>
      <p className="mt-2 text-3xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

export default UserDashboardPage;