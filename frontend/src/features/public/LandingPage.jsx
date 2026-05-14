import {
  ArrowRight,
  BadgeCheck,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  HandCoins,
  HeartHandshake,
  IndianRupee,
  LockKeyhole,
  Menu,
  Search,
  ShieldCheck,
  Users,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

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
    label: "Public Ledger",
    value: "Open",
    description: "Donation history is visible through a read-only ledger.",
    icon: ShieldCheck,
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
      "SuperAdmin reviews charities and help requests before making them public.",
    icon: ClipboardCheck,
  },
  {
    title: "Receive Donations",
    description:
      "Donors can support verified individuals or approved charity organizations.",
    icon: HeartHandshake,
  },
  {
    title: "Track Everything",
    description:
      "Successful donations create a transaction record and public ledger entry.",
    icon: Search,
  },
];

const featuredRequests = [
  {
    title: "Emergency medical treatment support",
    location: "Noida, Uttar Pradesh",
    amount: "₹50,000",
    category: "Medical",
    progress: 38,
  },
  {
    title: "School fee support for student",
    location: "Delhi, India",
    amount: "₹18,000",
    category: "Education",
    progress: 62,
  },
  {
    title: "Food support for low-income family",
    location: "Lucknow, Uttar Pradesh",
    amount: "₹10,000",
    category: "Food",
    progress: 44,
  },
];

const featuredCharities = [
  {
    name: "Helping Hands Foundation",
    location: "Noida, Uttar Pradesh",
    mission: "Food, education, and emergency support for poor families.",
  },
  {
    name: "Care For All Trust",
    location: "Delhi, India",
    mission: "Medical assistance and relief work for low-income families.",
  },
  {
    name: "Hope Education Society",
    location: "Jaipur, Rajasthan",
    mission: "Education support for children and youth development.",
  },
];

function Header() {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinks = [
    { label: "Home", href: "#home" },
    { label: "How It Works", href: "#how-it-works" },
    { label: "Requests", href: "#requests" },
    { label: "Charities", href: "#charities" },
    { label: "Transparency", href: "#transparency" },
  ];

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <a href="#home" className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-sm">
            <HeartHandshake size={23} />
          </div>

          <div>
            <h1 className="text-base font-black text-slate-950 sm:text-lg">
              Charity Trust
            </h1>
            <p className="text-xs font-semibold text-slate-500">
              Donation Transparency
            </p>
          </div>
        </a>

        <nav className="hidden items-center gap-8 lg:flex">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-bold text-slate-600 transition hover:text-blue-600"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link
            to="/login"
            className="rounded-xl px-5 py-2.5 text-sm font-bold text-slate-700 transition hover:bg-slate-100"
          >
            Login
          </Link>

          <Link
            to="/register"
            className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-black text-white shadow-sm transition hover:bg-blue-700"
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
                onClick={() => setMobileOpen(false)}
                className="block rounded-xl px-4 py-3 text-sm font-bold text-slate-700 hover:bg-slate-100"
              >
                {link.label}
              </a>
            ))}
          </nav>

          <div className="mt-4 grid grid-cols-2 gap-3">
            <Link
              to="/login"
              className="rounded-xl border border-slate-300 px-4 py-3 text-center text-sm font-bold text-slate-700"
            >
              Login
            </Link>

            <Link
              to="/register"
              className="rounded-xl bg-blue-600 px-4 py-3 text-center text-sm font-black text-white"
            >
              Register
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}

function HeroSection() {
  return (
    <section id="home" className="relative overflow-hidden bg-white">
      <div className="absolute inset-x-0 top-0 h-[520px] bg-gradient-to-b from-blue-50 via-emerald-50/60 to-white" />
      <div className="absolute left-0 top-32 h-72 w-72 rounded-full bg-blue-100 blur-3xl" />
      <div className="absolute right-0 top-48 h-72 w-72 rounded-full bg-emerald-100 blur-3xl" />

      <div className="relative mx-auto grid min-h-[760px] max-w-7xl items-center gap-14 px-4 py-20 sm:px-6 lg:grid-cols-[1.08fr_0.92fr] lg:px-8">
        <div>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-100 bg-white px-4 py-2 text-sm font-black text-blue-700 shadow-sm">
            <ShieldCheck size={17} />
            Verified donations. Public transparency. Real impact.
          </div>

          <h1 className="max-w-4xl text-4xl font-black tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">
            A trusted donation platform where every rupee is traceable.
          </h1>

          <p className="mt-6 max-w-2xl text-base leading-8 text-slate-600 sm:text-lg">
            Help verified people, support approved charities, and track donation
            records through a transparent public ledger. Suspiciously sensible
            for the internet, but here we are.
          </p>

          <div className="mt-8 flex flex-col gap-4 sm:flex-row">
            <Link
              to="/register"
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-blue-600 px-7 py-4 text-sm font-black text-white shadow-lg shadow-blue-100 transition hover:bg-blue-700"
            >
              Start Helping
              <ArrowRight size={18} />
            </Link>

            <a
              href="#transparency"
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white px-7 py-4 text-sm font-black text-slate-800 shadow-sm transition hover:bg-slate-50"
            >
              View Transparency
              <Search size={18} />
            </a>
          </div>

          <div className="mt-10 grid max-w-2xl gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-2xl font-black text-slate-950">Verified</p>
              <p className="mt-1 text-xs font-semibold text-slate-500">
                Requests only
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-2xl font-black text-slate-950">Secure</p>
              <p className="mt-1 text-xs font-semibold text-slate-500">
                JWT protected
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
              <p className="text-2xl font-black text-slate-950">Traceable</p>
              <p className="mt-1 text-xs font-semibold text-slate-500">
                Public ledger
              </p>
            </div>
          </div>
        </div>

        <div className="relative">
          <div className="absolute -left-8 -top-8 hidden rounded-3xl bg-white p-5 shadow-xl ring-1 ring-slate-200 lg:block">
            <div className="flex items-center gap-3">
              <div className="rounded-2xl bg-emerald-50 p-3 text-emerald-700">
                <CheckCircle2 size={22} />
              </div>

              <div>
                <p className="text-sm font-black text-slate-950">
                  Request Verified
                </p>
                <p className="text-xs font-semibold text-slate-500">
                  Ready for public donations
                </p>
              </div>
            </div>
          </div>

          <div className="rounded-[2rem] border border-slate-200 bg-white p-5 shadow-2xl shadow-slate-200/70">
            <div className="rounded-[1.5rem] border border-slate-100 bg-slate-50 p-5">
              <div className="rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-sm font-black text-blue-600">
                      Donation Preview
                    </p>
                    <h3 className="mt-2 text-2xl font-black text-slate-950">
                      Emergency medical support
                    </h3>
                    <p className="mt-2 text-sm font-semibold text-slate-500">
                      Noida, Uttar Pradesh
                    </p>
                  </div>

                  <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-black text-emerald-700">
                    Verified
                  </span>
                </div>

                <div className="mt-6 rounded-2xl bg-slate-50 p-5">
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-bold text-slate-500">
                      Required Amount
                    </p>
                    <p className="text-xl font-black text-slate-950">₹50,000</p>
                  </div>

                  <div className="mt-4 h-3 overflow-hidden rounded-full bg-slate-200">
                    <div className="h-full w-[56%] rounded-full bg-blue-600" />
                  </div>

                  <div className="mt-3 flex items-center justify-between text-xs font-bold text-slate-500">
                    <span>₹28,000 raised</span>
                    <span>56%</span>
                  </div>
                </div>

                <button className="mt-6 flex w-full items-center justify-center gap-2 rounded-2xl bg-blue-600 px-5 py-4 text-sm font-black text-white transition hover:bg-blue-700">
                  Donate Now
                  <HandCoins size={18} />
                </button>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2">
                {stats.slice(0, 2).map((item) => {
                  const Icon = item.icon;

                  return (
                    <div
                      key={item.label}
                      className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-slate-200"
                    >
                      <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                        <Icon size={20} />
                      </div>

                      <p className="text-2xl font-black text-slate-950">
                        {item.value}
                      </p>

                      <p className="mt-1 text-sm font-black text-slate-700">
                        {item.label}
                      </p>
                    </div>
                  );
                })}
              </div>

              <div className="mt-5 rounded-3xl bg-slate-950 p-5 text-white">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-black">Public Ledger Entry</p>
                  <LockKeyhole size={18} className="text-blue-300" />
                </div>

                <div className="mt-4 space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Transaction ID</span>
                    <span className="font-black">DON-8F42A91B20</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-slate-400">Amount</span>
                    <span className="font-black">₹1,000.00</span>
                  </div>

                  <div className="flex justify-between">
                    <span className="text-slate-400">Status</span>
                    <span className="font-black text-emerald-300">Success</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="absolute -bottom-8 -right-6 hidden rounded-3xl bg-white p-5 shadow-xl ring-1 ring-slate-200 lg:block">
            <div className="flex items-center gap-3">
              <div className="rounded-2xl bg-blue-50 p-3 text-blue-700">
                <IndianRupee size={22} />
              </div>

              <div>
                <p className="text-sm font-black text-slate-950">
                  Every ₹ tracked
                </p>
                <p className="text-xs font-semibold text-slate-500">
                  Transaction + ledger
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

function StatsSection() {
  return (
    <section className="border-y border-slate-200 bg-white py-12">
      <div className="mx-auto grid max-w-7xl gap-5 px-4 sm:px-6 md:grid-cols-2 lg:grid-cols-4 lg:px-8">
        {stats.map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.label}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
            >
              <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
                <Icon size={24} />
              </div>

              <p className="text-3xl font-black text-slate-950">{item.value}</p>

              <h3 className="mt-2 text-base font-black text-slate-800">
                {item.label}
              </h3>

              <p className="mt-2 text-sm leading-6 text-slate-500">
                {item.description}
              </p>
            </div>
          );
        })}
      </div>
    </section>
  );
}

function HowItWorksSection() {
  return (
    <section id="how-it-works" className="bg-slate-50 py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-3xl text-center">
          <p className="text-sm font-black uppercase tracking-wider text-blue-600">
            How it works
          </p>

          <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
            Built around verification and transparency
          </h2>

          <p className="mt-4 text-base leading-7 text-slate-500">
            The platform keeps requests, charities, donations, and ledger
            records connected in one clean flow.
          </p>
        </div>

        <div className="mt-14 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {howItWorks.map((item, index) => {
            const Icon = item.icon;

            return (
              <div
                key={item.title}
                className="rounded-3xl bg-white p-7 shadow-sm ring-1 ring-slate-200 transition hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="mb-6 flex items-center justify-between">
                  <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-white">
                    <Icon size={26} />
                  </div>

                  <span className="text-4xl font-black text-slate-100">
                    {index + 1}
                  </span>
                </div>

                <h3 className="text-lg font-black text-slate-950">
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

function RequestsSection() {
  return (
    <section id="requests" className="bg-white py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <p className="text-sm font-black uppercase tracking-wider text-blue-600">
              Verified requests
            </p>

            <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
              Public help requests
            </h2>

            <p className="mt-4 max-w-2xl text-base leading-7 text-slate-500">
              These cards are preview data for now. Next we connect them with
              your verified help request API.
            </p>
          </div>

          <Link
            to="/register"
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-blue-600 px-6 py-3 text-sm font-black text-white shadow-sm hover:bg-blue-700"
          >
            Request Help
            <ArrowRight size={18} />
          </Link>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {featuredRequests.map((request) => (
            <div
              key={request.title}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
            >
              <div className="flex items-center justify-between">
                <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-black text-blue-700">
                  {request.category}
                </span>

                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-black text-emerald-700">
                  Verified
                </span>
              </div>

              <h3 className="mt-5 text-xl font-black text-slate-950">
                {request.title}
              </h3>

              <p className="mt-3 text-sm font-semibold text-slate-500">
                {request.location}
              </p>

              <div className="mt-6 rounded-2xl bg-slate-50 p-4">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-bold text-slate-500">
                    Required Amount
                  </p>

                  <p className="text-lg font-black text-slate-950">
                    {request.amount}
                  </p>
                </div>

                <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-200">
                  <div
                    className="h-full rounded-full bg-blue-600"
                    style={{ width: `${request.progress}%` }}
                  />
                </div>

                <p className="mt-2 text-xs font-bold text-slate-500">
                  {request.progress}% funded
                </p>
              </div>

              <button className="mt-6 w-full rounded-2xl bg-slate-950 px-5 py-3 text-sm font-black text-white hover:bg-slate-800">
                Donate Now
              </button>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function CharitiesSection() {
  return (
    <section id="charities" className="bg-slate-50 py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <p className="text-sm font-black uppercase tracking-wider text-blue-600">
              Verified charities
            </p>

            <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
              Approved charity organizations
            </h2>

            <p className="mt-4 max-w-2xl text-base leading-7 text-slate-500">
              Charity organizations need approval before they can collect
              donations on the platform.
            </p>
          </div>

          <Link
            to="/register"
            className="inline-flex items-center justify-center gap-2 rounded-2xl border border-slate-200 bg-white px-6 py-3 text-sm font-black text-slate-800 shadow-sm hover:bg-slate-50"
          >
            Register Charity
            <Building2 size={18} />
          </Link>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {featuredCharities.map((charity) => (
            <div
              key={charity.name}
              className="rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition hover:-translate-y-1 hover:shadow-lg"
            >
              <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-700">
                <Building2 size={26} />
              </div>

              <div className="flex items-center gap-2">
                <h3 className="text-xl font-black text-slate-950">
                  {charity.name}
                </h3>

                <BadgeCheck size={18} className="text-blue-600" />
              </div>

              <p className="mt-2 text-sm font-bold text-slate-500">
                {charity.location}
              </p>

              <p className="mt-4 text-sm leading-7 text-slate-600">
                {charity.mission}
              </p>

              <button className="mt-6 w-full rounded-2xl border border-slate-300 px-5 py-3 text-sm font-black text-slate-700 hover:bg-slate-50">
                View Charity
              </button>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function TransparencySection() {
  return (
    <section id="transparency" className="bg-white py-20">
      <div className="mx-auto grid max-w-7xl gap-12 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
        <div>
          <p className="text-sm font-black uppercase tracking-wider text-blue-600">
            Trust & transparency
          </p>

          <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
            Every successful donation creates a public ledger record
          </h2>

          <p className="mt-5 text-base leading-8 text-slate-500">
            The platform is designed so donations are not invisible. Each
            successful donation creates a transaction ID, timestamp, receiver
            details, amount, and public ledger entry.
          </p>

          <div className="mt-8 space-y-4">
            {[
              "Verified charities and help requests only",
              "SuperAdmin approval before public display",
              "Unique transaction ID for every donation",
              "Public read-only transparency ledger",
              "Fraud monitoring and audit logs planned",
            ].map((item) => (
              <div key={item} className="flex items-start gap-3">
                <div className="mt-0.5 rounded-full bg-emerald-50 p-1 text-emerald-700">
                  <ShieldCheck size={16} />
                </div>

                <p className="text-sm font-bold text-slate-700">{item}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-[2rem] border border-slate-200 bg-slate-50 p-5">
          <div className="rounded-[1.5rem] bg-white p-6 shadow-sm ring-1 ring-slate-200">
            <div className="flex items-center justify-between border-b border-slate-200 pb-5">
              <div>
                <p className="text-sm font-black text-blue-600">
                  Example Ledger
                </p>

                <h3 className="mt-1 text-2xl font-black text-slate-950">
                  Donation Trail
                </h3>
              </div>

              <HandCoins size={28} className="text-blue-600" />
            </div>

            <div className="mt-6 space-y-4">
              {[
                ["Transaction ID", "DON-8F42A91B20"],
                ["Donor", "Anonymous Donor"],
                ["Receiver", "Helping Hands Foundation"],
                ["Donation Type", "Charity"],
                ["Amount", "₹1,000.00"],
                ["Status", "Success"],
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="flex items-center justify-between rounded-2xl bg-slate-50 px-4 py-4"
                >
                  <span className="text-sm font-bold text-slate-500">
                    {label}
                  </span>

                  <span className="text-sm font-black text-slate-950">
                    {value}
                  </span>
                </div>
              ))}
            </div>

            <p className="mt-6 rounded-2xl bg-blue-50 p-4 text-sm font-medium leading-6 text-slate-600">
              Public ledger API is already planned in the backend. Next
              frontend steps will connect this section to live donation data.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}

function CtaSection() {
  return (
    <section className="bg-white py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
        <div className="rounded-[2rem] border border-slate-200 bg-[#f8fbf7] px-6 py-14 shadow-sm sm:px-10 lg:px-14">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mx-auto mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
              <HeartHandshake size={28} />
            </div>

            <p className="text-sm font-bold uppercase tracking-[0.18em] text-emerald-700">
              Trusted Giving
            </p>

            <h2 className="mt-4 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              Help people with confidence and transparency.
            </h2>

            <p className="mx-auto mt-5 max-w-2xl text-base leading-8 text-slate-600">
              Join a platform where help requests are verified, charities are
              approved, and every successful donation creates a traceable public
              record.
            </p>

            <div className="mt-8 flex flex-col justify-center gap-4 sm:flex-row">
              <Link
                to="/register"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-emerald-700 px-7 py-3.5 text-sm font-bold text-white shadow-sm transition hover:bg-emerald-800"
              >
                Create Account
                <ArrowRight size={17} />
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
                title: "Traceable Donations",
                text: "Each donation gets a public ledger record.",
              },
            ].map((item) => (
              <div
                key={item.title}
                className="rounded-2xl border border-slate-200 bg-white p-5"
              >
                <div className="mb-4 flex h-9 w-9 items-center justify-center rounded-full bg-emerald-50 text-emerald-700">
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
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-4 lg:px-8">
        <div className="md:col-span-2">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-emerald-700 text-white">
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
            approved charities, donation tracking, and transparent public ledger
            records.
          </p>
        </div>

        <div>
          <h4 className="text-sm font-bold text-slate-950">Platform</h4>

          <div className="mt-4 space-y-3 text-sm text-slate-500">
            <a href="#how-it-works" className="block hover:text-emerald-700">
              How it works
            </a>
            <a href="#requests" className="block hover:text-emerald-700">
              Help requests
            </a>
            <a href="#charities" className="block hover:text-emerald-700">
              Charities
            </a>
            <a href="#transparency" className="block hover:text-emerald-700">
              Transparency
            </a>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-bold text-slate-950">Account</h4>

          <div className="mt-4 space-y-3 text-sm text-slate-500">
            <Link to="/login" className="block hover:text-emerald-700">
              Login
            </Link>
            <Link to="/register" className="block hover:text-emerald-700">
              Register
            </Link>
            <Link to="/superadmin/dashboard" className="block hover:text-emerald-700">
              SuperAdmin
            </Link>
          </div>
        </div>
      </div>

      <div className="border-t border-slate-200 bg-slate-50">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 py-5 text-sm text-slate-500 sm:px-6 md:flex-row md:items-center md:justify-between lg:px-8">
          <p>
            © 2026 Charity & Donation Transparency Platform. Built for
            transparency and social impact.
          </p>

          <p className="text-slate-400">
            Django + DRF + React + PostgreSQL
          </p>
        </div>
      </div>
    </footer>
  );
}

function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      <Header />
      <HeroSection />
      <StatsSection />
      <HowItWorksSection />
      <RequestsSection />
      <CharitiesSection />
      <TransparencySection />
      <CtaSection />
      <Footer />
    </div>
  );
}

export default LandingPage;