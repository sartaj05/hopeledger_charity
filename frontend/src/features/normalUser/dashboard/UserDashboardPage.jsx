import { useEffect, useState } from "react";
import { Bell, ClipboardList, HandCoins, PlusCircle, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";

function UserDashboardPage() {
  const [helpRequests, setHelpRequests] = useState([]);
  const [donations, setDonations] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  async function fetchDashboardData() {
    try {
      setLoading(true);

      const [requestsResponse, donationsResponse, notificationsResponse] = await Promise.all([
        axiosInstance.get("/help-requests/my/"),
        axiosInstance.get("/donations/my/"),
        axiosInstance.get("/notifications/?limit=4"),
      ]);

      setHelpRequests(Array.isArray(requestsResponse.data) ? requestsResponse.data : []);
      setDonations(Array.isArray(donationsResponse.data) ? donationsResponse.data : []);
      const notificationData = notificationsResponse.data;
      setNotifications(Array.isArray(notificationData) ? notificationData : notificationData.results || []);
    } catch {
      setHelpRequests([]);
      setDonations([]);
      setNotifications([]);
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
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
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
                className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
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

          <div className="rounded-3xl bg-[#f8fbff] p-6">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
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

      <section className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <Bell size={20} className="text-blue-700" />
              <h2 className="text-xl font-bold text-slate-950">Recent notifications</h2>
            </div>
            <p className="mt-1 text-sm text-slate-500">Your latest approval, donation, and support updates.</p>
          </div>
          <Link to="/user/notifications" className="inline-flex items-center justify-center rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">View all</Link>
        </div>

        {notifications.length === 0 ? (
          <div className="mt-5 rounded-2xl bg-[#f8fbff] p-6 text-center text-sm font-medium text-slate-500">You are all caught up.</div>
        ) : (
          <div className="mt-5 divide-y divide-slate-100 rounded-2xl border border-slate-100">
            {notifications.map((notification) => (
              <Link
                key={notification.id}
                to={notification.target_url?.startsWith("/") ? notification.target_url : "/user/notifications"}
                className={`block p-4 transition hover:bg-blue-50 ${notification.is_read ? "bg-white" : "bg-blue-50/50"}`}
              >
                <div className="flex items-start justify-between gap-4">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-bold text-slate-900">{notification.title || "Notification"}</p>
                    <p className="mt-1 line-clamp-2 text-sm text-slate-600">{notification.message || "You have a new HopeLedger update."}</p>
                  </div>
                  {!notification.is_read && <span className="rounded-full bg-blue-700 px-2.5 py-1 text-[10px] font-bold text-white">NEW</span>}
                </div>
                <p className="mt-2 text-xs font-medium text-slate-400">{formatDate(notification.created_at)}</p>
              </Link>
            ))}
          </div>
        )}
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
      <p className="mt-2 text-3xl font-bold text-slate-950">{value}</p>
    </div>
  );
}

function formatDate(value) {
  if (!value) return "Recently";
  return new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
}

export default UserDashboardPage;
