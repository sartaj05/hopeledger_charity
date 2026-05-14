import {
  ArrowRight,
  BadgeCheck,
  Building2,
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
    label: "Verified Help Requests",
    value: "100%",
    description: "Only approved requests become public",
    icon: ClipboardCheck,
  },
  {
    label: "Donation Tracking",
    value: "Every ₹",
    description: "Each donation gets a traceable record",
    icon: IndianRupee,
  },
  {
    label: "Verified Charities",
    value: "Trusted",
    description: "Charities need SuperAdmin approval",
    icon: BadgeCheck,
  },
  {
    label: "Public Ledger",
    value: "Open",
    description: "Read-only donation transparency",
    icon: ShieldCheck,
  },
];

const howItWorks = [
  {
    title: "People request help",
    description:
      "Users can submit help requests for medical, education, food, emergency, shelter, or small business support.",
    icon: Users,
  },
  {
    title: "SuperAdmin verifies",
    description:
      "Requests and charities are reviewed before becoming public. Unverified data stays hidden.",
    icon: ClipboardCheck,
  },
  {
    title: "Donors donate safely",
    description:
      "Donors can support verified individuals or approved charity organizations.",
    icon: HeartHandshake,
  },
  {
    title: "Every donation is traceable",
    description:
      "Each donation creates a transaction record and public transparency ledger entry.",
    icon: Search,
  },
];

const featuredRequests = [
  {
    title: "Emergency medical support",
    location: "Noida, Uttar Pradesh",
    amount: "₹50,000",
    category: "Medical",
  },
  {
    title: "Education help for school fees",
    location: "Delhi, India",
    amount: "₹18,000",
    category: "Education",
  },
  {
    title: "Food support for family",
    location: "Lucknow, Uttar Pradesh",
    amount: "₹10,000",
    category: "Food",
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
    <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <a href="#home" className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-sm">
            <HeartHandshake size={24} />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-950 sm:text-lg">
              Charity Trust
            </h1>
            <p className="text-xs text-slate-500">Donation Transparency</p>
          </div>
        </a>

        <nav className="hidden items-center gap-7 lg:flex">
          {navLinks.map((link) => (
            <a
              key={link.href}
              href={link.href}
              className="text-sm font-medium text-slate-600 hover:text-blue-600"
            >
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <Link
            to="/login"
            className="rounded-xl px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100"
          >
            Login
          </Link>
          <Link
            to="/register"
            className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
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
                className="block rounded-xl px-4 py-3 text-sm font-medium text-slate-700 hover:bg-slate-100"
              >
                {link.label}
              </a>
            ))}
          </nav>

          <div className="mt-4 grid grid-cols-2 gap-3">
            <Link
              to="/login"
              className="rounded-xl border border-slate-300 px-4 py-3 text-center text-sm font-semibold text-slate-700"
            >
              Login
            </Link>
            <Link
              to="/register"
              className="rounded-xl bg-blue-600 px-4 py-3 text-center text-sm font-semibold text-white"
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
    <section id="home" className="relative overflow-hidden bg-slate-950">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,#2563eb55,transparent_35%),radial-gradient(circle_at_bottom_right,#22c55e33,transparent_35%)]" />

      <div className="relative mx-auto grid min-h-[720px] max-w-7xl items-center gap-12 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:px-8">
        <div>
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-400/40 bg-blue-500/10 px-4 py-2 text-sm font-medium text-blue-100">
            <ShieldCheck size={17} />
            Transparent donation platform for India
          </div>

          <h1 className="max-w-4xl text-4xl font-black tracking-tight text-white sm:text-5xl lg:text-6xl">
            Donate with trust. Track every rupee. Help real people.
          </h1>

          <p className="mt-6 max-w-2xl text-base leading-8 text-slate-300 sm:text-lg">
            A secure charity and donation transparency platform where verified
            people can request help, approved charities can collect funds, and
            donors can see where their money goes.
          </p>

          <div className="mt-8 flex flex-col gap-4 sm:flex-row">
            <Link
              to="/register"
              className="inline-flex items-center justify-center gap-2 rounded-2xl bg-blue-600 px-7 py-4 text-sm font-bold text-white shadow-lg shadow-blue-900/30 hover:bg-blue-700"
            >
              Start Helping
              <ArrowRight size={18} />
            </Link>

            <a
              href="#transparency"
              className="inline-flex items-center justify-center gap-2 rounded-2xl border border-white/20 bg-white/10 px-7 py-4 text-sm font-bold text-white hover:bg-white/15"
            >
              View Transparency
              <Search size={18} />
            </a>
          </div>

          <div className="mt-10 grid max-w-xl grid-cols-3 gap-4">
            <div>
              <p className="text-2xl font-black text-white">Verified</p>
              <p className="mt-1 text-xs text-slate-400">Requests only</p>
            </div>
            <div>
              <p className="text-2xl font-black text-white">Secure</p>
              <p className="mt-1 text-xs text-slate-400">JWT protected</p>
            </div>
            <div>
              <p className="text-2xl font-black text-white">Traceable</p>
              <p className="mt-1 text-xs text-slate-400">Donation ledger</p>
            </div>
          </div>
        </div>

        <div className="rounded-[2rem] border border-white/10 bg-white/10 p-5 shadow-2xl backdrop-blur">
          <div className="rounded-[1.5rem] bg-white p-6">
            <div className="flex items-center justify-between border-b border-slate-200 pb-5">
              <div>
                <p className="text-sm font-semibold text-blue-600">
                  Live Platform Preview
                </p>
                <h3 className="mt-1 text-xl font-bold text-slate-950">
                  Trust Dashboard
                </h3>
              </div>
              <div className="rounded-full bg-green-100 px-3 py-1 text-xs font-bold text-green-700">
                Online
              </div>
            </div>

            <div className="mt-6 grid gap-4 sm:grid-cols-2">
              {stats.map((item) => {
                const Icon = item.icon;

                return (
                  <div
                    key={item.label}
                    className="rounded-2xl border border-slate-200 bg-slate-50 p-5"
                  >
                    <Icon className="text-blue-600" size={24} />
                    <p className="mt-4 text-2xl font-black text-slate-950">
                      {item.value}
                    </p>
                    <p className="mt-1 text-sm font-semibold text-slate-700">
                      {item.label}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {item.description}
                    </p>
                  </div>
                );
              })}
            </div>

            <div className="mt-6 rounded-2xl bg-slate-950 p-5 text-white">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold">Public Ledger Entry</p>
                <LockKeyhole size={18} className="text-blue-300" />
              </div>
              <div className="mt-4 space-y-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-400">Transaction ID</span>
                  <span className="font-semibold">DON-8F42A91B20</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Amount</span>
                  <span className="font-semibold">₹1,000.00</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Receiver</span>
                  <span className="font-semibold">Verified Charity</span>
                </div>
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
    <section className="bg-white py-12">
      <div className="mx-auto grid max-w-7xl gap-5 px-4 sm:px-6 md:grid-cols-2 lg:grid-cols-4 lg:px-8">
        {stats.map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.label}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
                <Icon size={24} />
              </div>
              <p className="text-3xl font-black text-slate-950">{item.value}</p>
              <h3 className="mt-2 text-base font-bold text-slate-800">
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
          <p className="text-sm font-bold uppercase tracking-wider text-blue-600">
            How it works
          </p>
          <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
            A simple flow built around trust
          </h2>
          <p className="mt-4 text-base leading-7 text-slate-500">
            Every major action goes through verification, because the internet
            cannot be trusted with nice things unless we add permissions.
          </p>
        </div>

        <div className="mt-14 grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {howItWorks.map((item, index) => {
            const Icon = item.icon;

            return (
              <div
                key={item.title}
                className="relative rounded-3xl bg-white p-7 shadow-sm ring-1 ring-slate-200"
              >
                <div className="absolute right-6 top-6 text-5xl font-black text-slate-100">
                  {index + 1}
                </div>

                <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-white">
                  <Icon size={26} />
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

function RequestsSection() {
  return (
    <section id="requests" className="bg-white py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <p className="text-sm font-bold uppercase tracking-wider text-blue-600">
              Verified requests
            </p>
            <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
              Public help requests
            </h2>
            <p className="mt-4 max-w-2xl text-base leading-7 text-slate-500">
              These cards are currently frontend preview data. In upcoming
              steps, we will connect them with verified help request APIs.
            </p>
          </div>

          <Link
            to="/register"
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-slate-950 px-6 py-3 text-sm font-bold text-white hover:bg-slate-800"
          >
            Request Help
            <ArrowRight size={18} />
          </Link>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {featuredRequests.map((request) => (
            <div
              key={request.title}
              className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm"
            >
              <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
                {request.category}
              </span>

              <h3 className="mt-5 text-xl font-bold text-slate-950">
                {request.title}
              </h3>

              <p className="mt-3 text-sm text-slate-500">{request.location}</p>

              <div className="mt-6 rounded-2xl bg-slate-50 p-4">
                <p className="text-xs font-medium text-slate-500">
                  Required Amount
                </p>
                <p className="mt-1 text-2xl font-black text-slate-950">
                  {request.amount}
                </p>
              </div>

              <button className="mt-6 w-full rounded-2xl bg-blue-600 px-5 py-3 text-sm font-bold text-white hover:bg-blue-700">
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
            <p className="text-sm font-bold uppercase tracking-wider text-blue-600">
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
            className="inline-flex items-center justify-center gap-2 rounded-2xl bg-blue-600 px-6 py-3 text-sm font-bold text-white hover:bg-blue-700"
          >
            Register Charity
            <Building2 size={18} />
          </Link>
        </div>

        <div className="mt-10 grid gap-6 md:grid-cols-3">
          {featuredCharities.map((charity) => (
            <div
              key={charity.name}
              className="rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200"
            >
              <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-green-50 text-green-700">
                <Building2 size={26} />
              </div>

              <div className="flex items-center gap-2">
                <h3 className="text-xl font-bold text-slate-950">
                  {charity.name}
                </h3>
                <BadgeCheck size={18} className="text-blue-600" />
              </div>

              <p className="mt-2 text-sm font-medium text-slate-500">
                {charity.location}
              </p>

              <p className="mt-4 text-sm leading-7 text-slate-600">
                {charity.mission}
              </p>

              <button className="mt-6 w-full rounded-2xl border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50">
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
          <p className="text-sm font-bold uppercase tracking-wider text-blue-600">
            Trust & transparency
          </p>

          <h2 className="mt-3 text-3xl font-black text-slate-950 sm:text-4xl">
            Every successful donation creates a public ledger record
          </h2>

          <p className="mt-5 text-base leading-8 text-slate-500">
            The platform is designed so that donations are not invisible. Each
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
                <div className="mt-0.5 rounded-full bg-green-100 p-1 text-green-700">
                  <ShieldCheck size={16} />
                </div>
                <p className="text-sm font-medium text-slate-700">{item}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-[2rem] bg-slate-950 p-6 text-white shadow-xl">
          <div className="flex items-center justify-between border-b border-white/10 pb-5">
            <div>
              <p className="text-sm font-semibold text-blue-300">
                Example Ledger
              </p>
              <h3 className="mt-1 text-2xl font-black">Donation Trail</h3>
            </div>
            <HandCoins size={28} className="text-blue-300" />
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
                className="flex items-center justify-between rounded-2xl bg-white/5 px-4 py-4"
              >
                <span className="text-sm text-slate-400">{label}</span>
                <span className="text-sm font-bold text-white">{value}</span>
              </div>
            ))}
          </div>

          <p className="mt-6 rounded-2xl bg-blue-500/10 p-4 text-sm leading-6 text-blue-100">
            Public ledger API is already planned in the backend. Next frontend
            steps will connect this section to live donation data.
          </p>
        </div>
      </div>
    </section>
  );
}

function CtaSection() {
  return (
    <section className="bg-blue-600 py-20">
      <div className="mx-auto max-w-4xl px-4 text-center sm:px-6 lg:px-8">
        <h2 className="text-3xl font-black text-white sm:text-4xl">
          Build trust before collecting donations
        </h2>

        <p className="mt-5 text-base leading-8 text-blue-100">
          Join as a donor, requester, or charity organization. Verified data,
          protected APIs, and traceable donations make the platform stronger.
        </p>

        <div className="mt-8 flex flex-col justify-center gap-4 sm:flex-row">
          <Link
            to="/register"
            className="rounded-2xl bg-white px-7 py-4 text-sm font-black text-blue-700 hover:bg-blue-50"
          >
            Create Account
          </Link>

          <Link
            to="/login"
            className="rounded-2xl border border-white/30 px-7 py-4 text-sm font-black text-white hover:bg-white/10"
          >
            Login
          </Link>
        </div>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="bg-slate-950 py-12 text-white">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 sm:px-6 md:grid-cols-4 lg:px-8">
        <div className="md:col-span-2">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-blue-600 text-white">
              <HeartHandshake size={24} />
            </div>
            <div>
              <h3 className="text-lg font-black">
                Charity & Donation Transparency Platform
              </h3>
              <p className="text-xs text-slate-400">Every rupee traceable</p>
            </div>
          </div>

          <p className="mt-5 max-w-xl text-sm leading-7 text-slate-400">
            A public trust-based donation platform for verified help requests,
            approved charities, donation tracking, and transparent public ledger
            records.
          </p>
        </div>

        <div>
          <h4 className="text-sm font-bold">Platform</h4>
          <div className="mt-4 space-y-3 text-sm text-slate-400">
            <a href="#how-it-works" className="block hover:text-white">
              How it works
            </a>
            <a href="#requests" className="block hover:text-white">
              Help requests
            </a>
            <a href="#charities" className="block hover:text-white">
              Charities
            </a>
            <a href="#transparency" className="block hover:text-white">
              Transparency
            </a>
          </div>
        </div>

        <div>
          <h4 className="text-sm font-bold">Account</h4>
          <div className="mt-4 space-y-3 text-sm text-slate-400">
            <Link to="/login" className="block hover:text-white">
              Login
            </Link>
            <Link to="/register" className="block hover:text-white">
              Register
            </Link>
            <Link to="/superadmin/dashboard" className="block hover:text-white">
              SuperAdmin
            </Link>
          </div>
        </div>
      </div>

      <div className="mx-auto mt-10 max-w-7xl border-t border-white/10 px-4 pt-6 text-sm text-slate-500 sm:px-6 lg:px-8">
        © 2026 Charity & Donation Transparency Platform. Built for transparency
        and social impact.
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