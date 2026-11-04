import {
  ArrowRight,
  BadgeCheck,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  HandCoins,
  HeartHandshake,
  IndianRupee,
  Loader2,
  Menu,
  Search,
  ShieldCheck,
  Target,
  Users,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import { getCurrentUser } from "../../utils/authStorage";
import { startRazorpayDonation } from "../payments/startRazorpayDonation";
import {
  getPublicCharities,
  getPublicHelpRequests,
  getPublicLedger,
} from "../../api/publicApi";

const stats = [
  {
    label: "Verified Requests",
    value: "100%",
    description: "Only approved help requests are shown publicly.",
    icon: ClipboardCheck,
  },
  {
    label: "Traceable Donations",
    value: "Every ₹",
    description: "Every donation receives a public transaction record.",
    icon: IndianRupee,
  },
  {
    label: "Approved Charities",
    value: "Trusted",
    description: "Charities need SuperAdmin verification first.",
    icon: BadgeCheck,
  },
  {
    label: "Public Campaigns",
    value: "Verified",
    description: "Campaigns become public only after admin approval.",
    icon: Target,
  },
];

const howItWorks = [
  {
    title: "Submit Request",
    description:
      "People in need can submit help requests with details, amount, and supporting documents.",
    icon: Users,
  },
  {
    title: "Get Verified",
    description:
      "SuperAdmin reviews charities, help requests, and campaigns before making them public.",
    icon: ClipboardCheck,
  },
  {
    title: "Receive Donations",
    description:
      "Donors can support verified individuals, approved charities, or public campaigns.",
    icon: HeartHandshake,
  },
  {
    title: "Track Everything",
    description:
      "Successful donations create a transaction record and public ledger entry.",
    icon: Search,
  },
];

function normalizeListResponse(data, keyName) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data?.results)) return data.results;
  if (Array.isArray(data?.[keyName])) return data[keyName];
  return [];
}

async function getPublicCampaigns() {
  const response = await axiosInstance.get("/charities/campaigns/public/");
  return normalizeListResponse(response.data, "campaigns");
}

function formatMoney(value) {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatDate(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function getFundingPercentage(item) {
  if (item.funding_percentage !== undefined) {
    return Math.round(Number(item.funding_percentage || 0));
  }

  if (item.progress_percentage !== undefined) {
    return Math.round(Number(item.progress_percentage || 0));
  }

  const required = Number(item.required_amount || item.goal_amount || 0);
  const received = Number(
    item.received_amount ||
      item.collected_amount ||
      item.total_received_amount ||
      0
  );

  if (!required) return 0;

  return Math.min(Math.round((received / required) * 100), 100);
}

function Header() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const [activeSection, setActiveSection] = useState(
    () => window.location.hash.slice(1) || "home"
  );

  const navLinks = [
    { label: "Home", href: "#home" },
    { label: "How It Works", href: "#how-it-works" },
    { label: "Requests", href: "#requests" },
    { label: "Charities", href: "#charities" },
    { label: "Campaigns", href: "#campaigns" },
    { label: "Ledger", href: "#ledger" },
  ];

  useEffect(() => {
    function handleHashChange() {
      setActiveSection(window.location.hash.slice(1) || "home");
    }

    window.addEventListener("hashchange", handleHashChange);

    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  function getSectionClass(section) {
    const isActive = activeSection === section;

    return isActive
      ? "rounded-full bg-blue-50 px-3 py-2 text-sm font-bold text-blue-700 shadow-sm ring-1 ring-blue-100 transition"
      : "rounded-full px-3 py-2 text-sm font-bold text-slate-600 transition hover:bg-slate-50 hover:text-blue-700";
  }

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur-xl">
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <a href="#home" className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white shadow-sm">
            <HeartHandshake size={23} />
          </div>

          <div>
            <h1 className="text-base font-bold text-slate-950 sm:text-lg">
              Charity Trust
            </h1>
            <p className="text-xs font-medium text-slate-500">
              Donation Transparency
            </p>
          </div>
        </a>

        <nav className="hidden items-center gap-8 lg:flex">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              onClick={() => setActiveSection(link.href.slice(1))}
              className={getSectionClass(link.href.slice(1))}
            >
              {link.label}
            </a>
          ))}

          <Link
            to="/ledger"
            className={
              location.pathname === "/ledger"
                ? "rounded-full bg-blue-50 px-3 py-2 text-sm font-bold text-blue-700 shadow-sm ring-1 ring-blue-100 transition"
                : "rounded-full px-3 py-2 text-sm font-bold text-slate-600 transition hover:bg-slate-50 hover:text-blue-700"
            }
          >
            Full Ledger
          </Link>
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link
            to="/login"
            className="rounded-full px-5 py-2.5 text-sm font-bold text-slate-700 transition hover:bg-slate-100"
          >
            Login
          </Link>

          <Link
            to="/register"
            className="rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800"
          >
            Get Started
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          className="rounded-xl p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
        >
          {mobileOpen ? <X size={24} /> : <Menu size={24} />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 lg:hidden">
          <nav className="space-y-2">
            {navLinks.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => {
                  setActiveSection(link.href.slice(1));
                  setMobileOpen(false);
                }}
                className={`${getSectionClass(link.href.slice(1))} block`}
              >
                {link.label}
              </a>
            ))}

            <Link
              to="/ledger"
              onClick={() => setMobileOpen(false)}
              className={`${
                location.pathname === "/ledger"
                  ? "bg-blue-50 text-blue-700 ring-1 ring-blue-100"
                  : "text-slate-700 hover:bg-slate-100"
              } block rounded-xl px-4 py-3 text-sm font-bold`}
            >
              Full Ledger
            </Link>
          </nav>

          <div className="mt-4 grid grid-cols-2 gap-3">
            <Link
              to="/login"
              className="rounded-full border border-slate-300 px-4 py-3 text-center text-sm font-bold text-slate-700"
            >
              Login
            </Link>

            <Link
              to="/register"
              className="rounded-full bg-blue-700 px-4 py-3 text-center text-sm font-bold text-white"
            >
              Register
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}

function HeroSection({
  totalRequests,
  totalCharities,
  totalCampaigns,
  totalLedger,
  totalLedgerAmount,
}) {
  const liveStats = stats.map((item, index) => ({
    ...item,
    value: [
      totalRequests,
      formatMoney(totalLedgerAmount),
      totalCharities,
      totalCampaigns,
    ][index],
  }));

  return (
    <section id="home" className="relative overflow-hidden bg-white">
      <div className="absolute inset-x-0 top-0 h-[540px] bg-gradient-to-b from-blue-50 via-[#f8fbff] to-white" />

      <div className="relative mx-auto grid min-h-[720px] max-w-[1440px] items-center gap-14 px-4 py-20 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:px-8">
        <div>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-100 bg-white px-4 py-2 text-sm font-bold text-blue-700 shadow-sm">
            <ShieldCheck size={17} />
            Verified donations. Public campaigns. Real transparency.
          </div>

          <h1 className="max-w-4xl text-4xl font-bold tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">
            A calm, trusted platform where every rupee is traceable.
          </h1>

          <p className="mt-6 max-w-2xl text-base leading-8 text-slate-600 sm:text-lg">
            Help verified people, support approved charities, donate to public
            campaigns, and track donation records through a transparent public
            ledger.
          </p>

          <div className="mt-8 flex flex-col gap-4 sm:flex-row">
            <Link
              to="/register"
              className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-7 py-4 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800"
            >
              Start Helping
              <ArrowRight size={18} />
            </Link>

            <a
              href="#campaigns"
              className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-7 py-4 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
            >
              View Campaigns
              <Target size={18} />
            </a>

            <Link
              to="/ledger"
              className="inline-flex items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-7 py-4 text-sm font-bold text-blue-700 transition hover:bg-blue-100"
            >
              Search Ledger
              <Search size={18} />
            </Link>
          </div>

          <div className="mt-10 grid max-w-3xl gap-4 sm:grid-cols-4">
            <HeroMiniCard label="Verified Requests" value={totalRequests} />
            <HeroMiniCard label="Approved Charities" value={totalCharities} />
            <HeroMiniCard label="Public Campaigns" value={totalCampaigns} />
            <HeroMiniCard label="Ledger Entries" value={totalLedger} />
          </div>
        </div>

        <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-xl shadow-slate-100">
          <div className="rounded-[1.5rem] bg-[#f8fbff] p-5">
            <div className="rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-sm font-bold text-blue-700">
                    Platform Preview
                  </p>
                  <h3 className="mt-2 text-2xl font-bold text-slate-950">
                    Public trust dashboard
                  </h3>
                </div>

                <span className="brand-teal-surface rounded-full px-3 py-1 text-xs font-bold">
                  Verified
                </span>
              </div>

              <div className="mt-6 grid gap-4 sm:grid-cols-2">
                {liveStats.map((item) => {
                  const Icon = item.icon;

                  return (
                    <div
                      key={item.label}
                      className="rounded-2xl border border-slate-200 bg-white p-5"
                    >
                      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-700">
                        <Icon size={20} />
                      </div>

                      <p
                        className={`text-2xl font-bold ${
                          item.label === "Traceable Donations"
                            ? "brand-gold"
                            : "text-slate-950"
                        }`}
                      >
                        {item.value}
                      </p>

                      <p className="mt-1 text-sm font-bold text-slate-700">
                        {item.label}
                      </p>

                      <p className="mt-1 text-xs leading-5 text-slate-500">
                        {item.description}
                      </p>
                    </div>
                  );
                })}
              </div>

              <div className="mt-5 rounded-3xl bg-slate-950 p-5 text-white">
                <p className="text-sm font-bold">Donation Trail</p>

                <div className="mt-4 space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Campaign</span>
                    <span className="font-bold">Approved</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-slate-400">Donation</span>
                    <span className="font-bold">Recorded</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-slate-400">Ledger</span>
                    <span className="font-bold text-blue-300">Public</span>
                  </div>
                </div>

                <Link
                  to="/ledger"
                  className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-full bg-white px-5 py-3 text-sm font-bold text-slate-950 hover:bg-blue-50"
                >
                  Open Ledger Search
                  <ArrowRight size={16} />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function HeroMiniCard({ label, value }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <p className="text-3xl font-bold text-slate-950">{value}</p>
      <p className="mt-1 text-xs font-semibold text-slate-500">{label}</p>
    </div>
  );
}

function HowItWorksSection() {
  return (
    <section id="how-it-works" className="bg-slate-50 py-20">
      <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            How it works
          </p>

          <h2 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
            Built around verification and transparency
          </h2>

          <p className="mt-4 text-base leading-7 text-slate-500">
            The platform keeps requests, charities, campaigns, donations, and
            ledger records connected in one clean flow.
          </p>
        </div>

        <div className="mt-14 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {howItWorks.map((item, index) => {
            const Icon = item.icon;

            return (
              <div
                key={item.title}
                className="rounded-3xl bg-white p-7 shadow-sm ring-1 ring-slate-200"
              >
                <div className="mb-6 flex items-center justify-between">
                  <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-700 text-white">
                    <Icon size={26} />
                  </div>

                  <span className="text-4xl font-bold text-slate-100">
                    {index + 1}
                  </span>
                </div>

                <h3 className="text-lg font-bold text-slate-950">
                  {item.title}
                </h3>

                <p className="mt-3 text-sm leading-7 text-slate-500">
                  {item.description}
                </p>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

function RequestsSection({ requests, loading }) {
  return (
    <section id="requests" className="bg-white py-20">
      <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
        <SectionHeading
          eyebrow="Verified requests"
          title="Public help requests"
          description="These help requests are verified by SuperAdmin before appearing publicly."
          actionText="Request Help"
          actionTo="/register"
        />

        {loading ? (
          <LoadingGrid />
        ) : requests.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title="No verified help requests yet"
            text="Create and verify help requests from the backend to show them here."
          />
        ) : (
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {requests.slice(0, 6).map((request) => {
              const progress = getFundingPercentage(request);

              return (
                <div
                  key={request.id}
                  className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                      {request.category}
                    </span>

                    <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                      Verified
                    </span>
                  </div>

                  <h3 className="mt-5 line-clamp-2 text-xl font-bold text-slate-950">
                    {request.title}
                  </h3>

                  <p className="mt-3 text-sm font-medium text-slate-500">
                    {request.city}, {request.state}
                  </p>

                  <div className="mt-6 rounded-2xl bg-slate-50 p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-xs font-bold text-slate-500">
                        Required
                      </p>

                      <p className="text-lg font-bold text-slate-950">
                        {formatMoney(request.required_amount)}
                      </p>
                    </div>

                    <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="h-full rounded-full bg-blue-700"
                        style={{ width: `${progress}%` }}
                      />
                    </div>

                    <p className="mt-2 text-xs font-bold text-slate-500">
                      {progress}% funded
                    </p>
                  </div>

                  <Link
                    to="/register"
                    className="mt-6 flex w-full items-center justify-center rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white hover:bg-slate-800"
                  >
                    Donate Now
                  </Link>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}

function CharitiesSection({ charities, loading }) {
  return (
    <section id="charities" className="bg-slate-50 py-20">
      <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
        <SectionHeading
          eyebrow="Approved charities"
          title="Verified charity organizations"
          description="Only approved charity organizations are shown publicly."
          actionText="Register Charity"
          actionTo="/register"
        />

        {loading ? (
          <LoadingGrid />
        ) : charities.length === 0 ? (
          <EmptyState
            icon={Building2}
            title="No approved charities yet"
            text="Approve charity organizations from SuperAdmin dashboard to show them here."
          />
        ) : (
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {charities.slice(0, 6).map((charity) => (
              <div
                key={charity.id}
                className="rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200"
              >
                <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                  <Building2 size={26} />
                </div>

                <div className="flex items-center gap-2">
                  <h3 className="line-clamp-1 text-xl font-bold text-slate-950">
                    {charity.organization_name}
                  </h3>

                  <BadgeCheck size={18} className="text-blue-700" />
                </div>

                <p className="mt-2 text-sm font-bold text-slate-500">
                  {charity.city}, {charity.state}
                </p>

                <p className="mt-4 line-clamp-3 text-sm leading-7 text-slate-600">
                  {charity.mission || "Approved charity organization."}
                </p>

                <div className="mt-6 rounded-2xl bg-slate-50 p-4">
                  <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                    Total Received
                  </p>
                  <p className="mt-1 text-lg font-bold text-slate-950">
                    {formatMoney(charity.total_received_amount)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

function CampaignsSection({ campaigns, loading, onDonateClick }) {
  return (
    <section id="campaigns" className="bg-white py-20">
      <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
        <SectionHeading
          eyebrow="Public campaigns"
          title="Approved charity campaigns"
          description="Only campaigns approved by SuperAdmin are visible here for public donation."
          actionText="Start Donating"
          actionTo="/register"
        />

        {loading ? (
          <LoadingGrid />
        ) : campaigns.length === 0 ? (
          <EmptyState
            icon={Target}
            title="No approved public campaigns yet"
            text="Create a campaign from charity dashboard and approve it from SuperAdmin campaign approvals."
          />
        ) : (
          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {campaigns.slice(0, 6).map((campaign) => {
              const progress = getFundingPercentage(campaign);
              const goalAmount = Number(campaign.goal_amount || 0);
              const receivedAmount = Number(
                campaign.received_amount || campaign.collected_amount || 0
              );

              return (
                <div
                  key={campaign.id}
                  className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
                      <Target size={24} />
                    </div>

                    <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                      Public
                    </span>
                  </div>

                  <h3 className="mt-5 line-clamp-2 text-xl font-bold text-slate-950">
                    {campaign.title}
                  </h3>

                  <p className="mt-2 flex items-center gap-2 text-sm font-bold text-slate-500">
                    <Building2 size={15} />
                    {campaign.charity_name || "Approved Charity"}
                  </p>

                  <p className="mt-4 line-clamp-3 text-sm leading-7 text-slate-600">
                    {campaign.description}
                  </p>

                  <div className="mt-6 rounded-2xl bg-slate-50 p-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                          Collected
                        </p>
                        <p className="mt-1 text-base font-bold text-slate-950">
                          {formatMoney(receivedAmount)}
                        </p>
                      </div>

                      <div className="text-right">
                        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
                          Goal
                        </p>
                        <p className="mt-1 text-base font-bold text-slate-950">
                          {formatMoney(goalAmount)}
                        </p>
                      </div>
                    </div>

                    <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="h-full rounded-full bg-blue-700"
                        style={{ width: `${progress}%` }}
                      />
                    </div>

                    <p className="mt-2 text-xs font-bold text-slate-500">
                      {progress}% funded
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => onDonateClick(campaign)}
                    className="mt-6 flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800"
                  >
                    Donate to Campaign
                    <ArrowRight size={16} />
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}

function DonateCampaignModal({ campaign, onClose, onSuccess }) {
  const currentUser = getCurrentUser();

  const [formData, setFormData] = useState({
    amount: "",
    message: "",
    is_anonymous: false,
    is_public: true,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  if (!campaign) return null;

  const isNormalUser = currentUser?.role === "NORMAL_USER";

  function handleChange(event) {
    const { name, value, type, checked } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  function getApiError(err) {
    const data = err.response?.data;

    if (!data) return "Unable to complete donation.";
    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.message) return data.message;

    const firstKey = Object.keys(data)[0];

    if (firstKey && Array.isArray(data[firstKey])) {
      return data[firstKey][0];
    }

    if (firstKey && typeof data[firstKey] === "string") {
      return data[firstKey];
    }

    return "Unable to complete donation. Please check details.";
  }

  function getCurrentUserInfo() {
    return {
      donorName: currentUser?.username || currentUser?.email || "",
      donorEmail: currentUser?.email || "",
      donorPhone: currentUser?.phone_number || "",
    };
  }

  async function handleMockDonation(event) {
    event.preventDefault();

    if (!currentUser) {
      setError("Please login as normal user before donating.");
      return;
    }

    if (!isNormalUser) {
      setError("Only normal users can donate from public campaign flow.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await axiosInstance.post("/donations/create/", {
        donation_type: "CAMPAIGN",
        campaign_id: campaign.id,
        amount: formData.amount,
        message: formData.message,
        is_anonymous: formData.is_anonymous,
        is_public: formData.is_public,
      });

      onSuccess(response.data?.donation);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  async function handleRazorpayDonation() {
    if (!currentUser) {
      setError("Please login as normal user before donating.");
      return;
    }

    if (!isNormalUser) {
      setError("Only normal users can donate from public campaign flow.");
      return;
    }

    if (!formData.amount) {
      setError("Please enter donation amount.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const userInfo = getCurrentUserInfo();

      await startRazorpayDonation({
        payload: {
          donation_type: "CAMPAIGN",
          campaign_id: campaign.id,
          amount: formData.amount,
          message: formData.message,
          is_anonymous: formData.is_anonymous,
          is_public: formData.is_public,
        },
        donorName: userInfo.donorName,
        donorEmail: userInfo.donorEmail,
        donorPhone: userInfo.donorPhone,
        onSuccess: (data) => {
          onSuccess(data?.donation);
        },
        onError: (message) => {
          setError(message);
        },
      });
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-[2rem] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Campaign Donation
            </p>

            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Donate to campaign
            </h2>

            <p className="mt-2 text-sm text-slate-500">{campaign.title}</p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={22} />
          </button>
        </div>

        {!currentUser ? (
          <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-5">
            <p className="text-sm font-bold text-amber-800">
              Login required before donation.
            </p>

            <p className="mt-2 text-sm leading-6 text-amber-700">
              Create or login as a normal user to donate. Charity and
              SuperAdmin accounts cannot donate from this public flow.
            </p>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <Link
                to="/login"
                className="rounded-full bg-blue-700 px-5 py-3 text-center text-sm font-bold text-white hover:bg-blue-800"
              >
                Login
              </Link>

              <Link
                to="/register"
                className="rounded-full border border-slate-300 bg-white px-5 py-3 text-center text-sm font-bold text-slate-700 hover:bg-slate-50"
              >
                Register
              </Link>
            </div>
          </div>
        ) : !isNormalUser ? (
          <div className="mt-6 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm font-medium text-red-700">
            Only normal users can donate from this page. Current role:{" "}
            {currentUser.role}
          </div>
        ) : (
          <form onSubmit={handleMockDonation} className="mt-6 space-y-5">
            {error && (
              <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
                {error}
              </div>
            )}

            <div>
              <label className="mb-2 block text-sm font-bold text-slate-700">
                Donation Amount
              </label>

              <div className="relative">
                <IndianRupee
                  size={18}
                  className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  type="number"
                  name="amount"
                  min="1"
                  value={formData.amount}
                  onChange={handleChange}
                  required
                  placeholder="500"
                  className="w-full rounded-2xl border border-slate-300 bg-white py-3.5 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-bold text-slate-700">
                Message optional
              </label>

              <textarea
                name="message"
                value={formData.message}
                onChange={handleChange}
                rows={4}
                placeholder="Write a short message..."
                className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <label className="flex cursor-pointer items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <input
                  type="checkbox"
                  name="is_anonymous"
                  checked={formData.is_anonymous}
                  onChange={handleChange}
                  className="h-4 w-4 accent-blue-700"
                />
                <span className="text-sm font-bold text-slate-700">
                  Donate anonymously
                </span>
              </label>

              <label className="flex cursor-pointer items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <input
                  type="checkbox"
                  name="is_public"
                  checked={formData.is_public}
                  onChange={handleChange}
                  className="h-4 w-4 accent-blue-700"
                />
                <span className="text-sm font-bold text-slate-700">
                  Show in public ledger
                </span>
              </label>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-slate-950 px-5 py-4 text-sm font-bold text-white hover:bg-slate-800 disabled:bg-slate-400"
              >
                {loading ? (
                  <>
                    <Loader2 size={17} className="animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    Mock Donation
                    <HandCoins size={17} />
                  </>
                )}
              </button>

              <button
                type="button"
                disabled={loading || !formData.amount}
                onClick={handleRazorpayDonation}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-4 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
              >
                {loading ? (
                  <>
                    <Loader2 size={17} className="animate-spin" />
                    Starting...
                  </>
                ) : (
                  <>
                    Pay with Razorpay
                    <IndianRupee size={17} />
                  </>
                )}
              </button>
            </div>

            <p className="rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm leading-6 text-blue-800">
              Use Mock Donation for development testing, or Razorpay for test
              gateway payment.
            </p>
          </form>
        )}
      </div>
    </div>
  );
}

function LedgerSection({ ledger, loading }) {
  return (
    <section id="ledger" className="bg-slate-50 py-20">
      <div className="mx-auto grid max-w-[1440px] gap-12 px-4 sm:px-6 lg:grid-cols-[0.9fr_1.1fr] lg:px-8">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Public ledger
          </p>

          <h2 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
            Every successful donation creates a traceable record
          </h2>

          <p className="mt-5 text-base leading-8 text-slate-500">
            Public ledger records show donation transaction ID, donor display
            name, receiver name, donation type, amount, and date.
          </p>

          <div className="mt-8 space-y-4">
            {[
              "Read-only public ledger",
              "Unique transaction IDs",
              "Anonymous donor support",
              "Donation amount and receiver tracking",
            ].map((item) => (
              <div key={item} className="flex items-start gap-3">
                <div className="mt-0.5 rounded-full bg-blue-50 p-1 text-blue-700">
                  <CheckCircle2 size={16} />
                </div>

                <p className="text-sm font-bold text-slate-700">{item}</p>
              </div>
            ))}
          </div>

          <Link
            to="/ledger"
            className="mt-8 inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white hover:bg-blue-800"
          >
            Open Full Ledger Search
            <Search size={17} />
          </Link>
        </div>

        <div className="rounded-[2rem] border border-slate-200 bg-white p-5">
          <div className="rounded-[1.5rem] bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-center justify-between border-b border-slate-200 pb-5">
              <div>
                <p className="text-sm font-bold text-blue-700">
                  Recent Ledger Entries
                </p>

                <h3 className="mt-1 text-2xl font-bold text-slate-950">
                  Donation Trail
                </h3>
              </div>

              <HandCoins size={28} className="text-blue-700" />
            </div>

            {loading ? (
              <div className="mt-6 space-y-4">
                {[1, 2, 3].map((item) => (
                  <div
                    key={item}
                    className="h-20 animate-pulse rounded-2xl bg-slate-100"
                  />
                ))}
              </div>
            ) : ledger.length === 0 ? (
              <div className="mt-6 rounded-2xl bg-slate-50 p-6 text-center">
                <p className="text-sm font-bold text-slate-700">
                  No public ledger entries yet
                </p>
                <p className="mt-2 text-sm text-slate-500">
                  Complete mock donations to show entries here.
                </p>
              </div>
            ) : (
              <div className="mt-6 space-y-4">
                {ledger.slice(0, 5).map((entry) => (
                  <div
                    key={entry.id}
                    className="rounded-2xl bg-slate-50 p-4 ring-1 ring-slate-100"
                  >
                    <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                      <div>
                        <p className="text-sm font-bold text-slate-950">
                          {entry.transaction_id}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {formatDate(entry.donated_at)}
                        </p>
                      </div>

                      <p className="text-lg font-bold text-blue-700">
                        {formatMoney(entry.amount)}
                      </p>
                    </div>

                    <div className="mt-3 grid gap-2 text-xs text-slate-500 sm:grid-cols-2">
                      <p>
                        Donor:{" "}
                        <span className="font-bold text-slate-700">
                          {entry.donor_display_name}
                        </span>
                      </p>
                      <p>
                        Receiver:{" "}
                        <span className="font-bold text-slate-700">
                          {entry.receiver_display_name}
                        </span>
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {ledger.length > 0 && (
              <Link
                to="/ledger"
                className="mt-6 flex w-full items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-5 py-3 text-sm font-bold text-blue-700 hover:bg-blue-100"
              >
                View All Ledger Records
                <ArrowRight size={16} />
              </Link>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}

function SectionHeading({ eyebrow, title, description, actionText, actionTo }) {
  return (
    <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
      <div>
        <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
          {eyebrow}
        </p>

        <h2 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
          {title}
        </h2>

        <p className="mt-4 max-w-2xl text-base leading-7 text-slate-500">
          {description}
        </p>
      </div>

      <Link
        to={actionTo}
        className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-3 text-sm font-bold text-white shadow-sm hover:bg-blue-800"
      >
        {actionText}
        <ArrowRight size={18} />
      </Link>
    </div>
  );
}

function LoadingGrid() {
  return (
    <div className="mt-10 grid gap-6 md:grid-cols-3">
      {[1, 2, 3].map((item) => (
        <div
          key={item}
          className="h-72 animate-pulse rounded-3xl bg-slate-100"
        />
      ))}
    </div>
  );
}

function EmptyState({ icon: Icon, title, text }) {
  return (
    <div className="mt-10 rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
      <Icon className="mx-auto text-slate-300" size={48} />
      <h3 className="mt-4 text-xl font-bold text-slate-950">{title}</h3>
      <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
        {text}
      </p>
    </div>
  );
}

function CtaSection() {
  return (
    <section className="bg-white py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <div className="rounded-[2rem] border border-slate-200 bg-[#f8fbff] px-6 py-14 shadow-sm sm:px-10 lg:px-14">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mx-auto mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
              <HeartHandshake size={28} />
            </div>

            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
              Trusted Giving
            </p>

            <h2 className="mt-4 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              Help people with confidence and transparency.
            </h2>

            <p className="mx-auto mt-5 max-w-2xl text-base leading-8 text-slate-600">
              Join a platform where help requests are verified, charities are
              approved, campaigns are reviewed, and every successful donation
              creates a traceable public record.
            </p>

            <div className="mt-8 flex flex-col justify-center gap-4 sm:flex-row">
              <Link
                to="/register"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-blue-700 px-7 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800"
              >
                Create Account
                <ArrowRight size={17} />
              </Link>

              <Link
                to="/ledger"
                className="inline-flex items-center justify-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-7 py-3.5 text-sm font-bold text-blue-700 transition hover:bg-blue-100"
              >
                Search Public Ledger
                <Search size={17} />
              </Link>

              <Link
                to="/login"
                className="inline-flex items-center justify-center rounded-full border border-slate-300 bg-white px-7 py-3.5 text-sm font-bold text-slate-700 transition hover:bg-slate-50"
              >
                Login
              </Link>
            </div>
          </div>

          <div className="mt-12 grid gap-4 md:grid-cols-3">
            {[
              {
                title: "Verified Requests",
                text: "Only approved help requests are shown publicly.",
              },
              {
                title: "Approved Charities",
                text: "Charities are reviewed before receiving donations.",
              },
              {
                title: "Approved Campaigns",
                text: "Campaigns appear publicly only after SuperAdmin approval.",
              },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded-2xl border border-slate-200 bg-white p-5"
              >
                <div className="mb-4 flex h-9 w-9 items-center justify-center rounded-full bg-blue-50 text-blue-700">
                  <CheckCircle2 size={18} />
                </div>

                <h3 className="text-base font-bold text-slate-950">
                  {item.title}
                </h3>

                <p className="mt-2 text-sm leading-6 text-slate-500">
                  {item.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white">
      <div className="mx-auto grid max-w-[1440px] gap-10 px-4 py-14 sm:px-6 md:grid-cols-5 lg:px-8">
        <div className="md:col-span-2">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-700 text-white">
              <HeartHandshake size={23} />
            </div>

            <div>
              <h3 className="text-lg font-bold text-slate-950">
                Charity & Donation Transparency Platform
              </h3>
              <p className="text-xs font-medium text-slate-500">
                Every rupee traceable
              </p>
            </div>
          </div>

          <p className="mt-5 max-w-xl text-sm leading-7 text-slate-500">
            A public trust-based donation platform for verified help requests,
            approved charities, public campaigns, donation tracking, and
            transparent public ledger records.
          </p>

          <Link
            to="/ledger"
            className="mt-6 inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-blue-800"
          >
            Explore the public ledger <ArrowRight size={16} />
          </Link>
        </div>

        <div>
          <h4 className="text-sm font-bold text-slate-950">Platform</h4>

          <div className="mt-4 space-y-3 text-sm text-slate-500">
            <a href="#how-it-works" className="block hover:text-blue-700">
              How it works
            </a>
            <a href="#requests" className="block hover:text-blue-700">
              Help requests
            </a>
            <a href="#charities" className="block hover:text-blue-700">
              Charities
            </a>
            <a href="#campaigns" className="block hover:text-blue-700">
              Campaigns
            </a>
            <Link to="/ledger" className="block hover:text-blue-700">
              Full public ledger
            </Link>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-bold text-slate-950">Trust & safety</h4>

          <div className="mt-4 space-y-3 text-sm text-slate-500">
            <p className="flex items-start gap-2">
              <ShieldCheck className="mt-0.5 shrink-0 text-teal-600" size={16} />
              Verified requests and charities
            </p>
            <p className="flex items-start gap-2">
              <BadgeCheck className="mt-0.5 shrink-0 text-teal-600" size={16} />
              Audited donation records
            </p>
            <p className="flex items-start gap-2">
              <HeartHandshake className="mt-0.5 shrink-0 text-teal-600" size={16} />
              Support when something goes wrong
            </p>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-bold text-slate-950">Account</h4>

          <div className="mt-4 space-y-3 text-sm text-slate-500">
            <Link to="/login" className="block hover:text-blue-700">
              Login
            </Link>
            <Link to="/register" className="block hover:text-blue-700">
              Register
            </Link>
            <Link
              to="/superadmin/dashboard"
              className="block hover:text-blue-700"
            >
              SuperAdmin
            </Link>
          </div>
        </div>
      </div>

      <div className="border-t border-slate-200 bg-slate-50">
      <div className="mx-auto flex max-w-[1440px] flex-col gap-2 px-4 py-5 text-sm text-slate-500 sm:px-6 md:flex-row md:items-center md:justify-between lg:px-8">
          <p>
            © 2026 Charity & Donation Transparency Platform. Built for
            transparency and social impact.
          </p>

        </div>
      </div>
    </footer>
  );
}

function LandingPage() {
  const [helpRequests, setHelpRequests] = useState([]);
  const [charities, setCharities] = useState([]);
  const [campaigns, setCampaigns] = useState([]);
  const [ledger, setLedger] = useState([]);

  const [selectedCampaign, setSelectedCampaign] = useState(null);
  const [donationSuccess, setDonationSuccess] = useState("");

  const [loadingRequests, setLoadingRequests] = useState(true);
  const [loadingCharities, setLoadingCharities] = useState(true);
  const [loadingCampaigns, setLoadingCampaigns] = useState(true);
  const [loadingLedger, setLoadingLedger] = useState(true);

  const [error, setError] = useState("");

  async function loadPublicData() {
    try {
      setError("");

      const [requestsData, charitiesData, campaignsData, ledgerData] =
        await Promise.all([
          getPublicHelpRequests(),
          getPublicCharities(),
          getPublicCampaigns(),
          getPublicLedger(),
        ]);

      setHelpRequests(Array.isArray(requestsData) ? requestsData : []);
      setCharities(Array.isArray(charitiesData) ? charitiesData : []);
      setCampaigns(Array.isArray(campaignsData) ? campaignsData : []);
      setLedger(Array.isArray(ledgerData) ? ledgerData : []);
    } catch {
      setError(
        "Public data could not be loaded. Check backend server and public APIs."
      );
    } finally {
      setLoadingRequests(false);
      setLoadingCharities(false);
      setLoadingCampaigns(false);
      setLoadingLedger(false);
    }
  }

  useEffect(() => {
    loadPublicData();
  }, []);

  function handleDonationSuccess(donation) {
    const transactionId = donation?.transaction_id || "created";
    setSelectedCampaign(null);
    setDonationSuccess(`Donation successful. Transaction: ${transactionId}`);
    loadPublicData();
  }

  return (
    <div className="min-h-screen bg-white">
      <Header />

      {error && (
        <div className="border-b border-amber-200 bg-amber-50 px-4 py-3 text-center text-sm font-medium text-amber-800">
          {error}
        </div>
      )}

      {donationSuccess && (
        <div className="border-b border-blue-200 bg-blue-50 px-4 py-3 text-center text-sm font-bold text-blue-700">
          {donationSuccess}
        </div>
      )}

      <HeroSection
        totalRequests={helpRequests.length}
        totalCharities={charities.length}
        totalCampaigns={campaigns.length}
        totalLedger={ledger.length}
        totalLedgerAmount={ledger.reduce(
          (total, item) =>
            total + Number(item.amount || item.donation_amount || 0),
          0
        )}
      />

      <HowItWorksSection />

      <RequestsSection requests={helpRequests} loading={loadingRequests} />

      <CharitiesSection charities={charities} loading={loadingCharities} />

      <CampaignsSection
        campaigns={campaigns}
        loading={loadingCampaigns}
        onDonateClick={setSelectedCampaign}
      />

      <LedgerSection ledger={ledger} loading={loadingLedger} />

      <CtaSection />

      <Footer />

      <DonateCampaignModal
        campaign={selectedCampaign}
        onClose={() => setSelectedCampaign(null)}
        onSuccess={handleDonationSuccess}
      />
    </div>
  );
}

export default LandingPage;
