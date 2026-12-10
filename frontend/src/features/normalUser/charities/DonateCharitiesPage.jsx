import {
  ArrowRight,
  BadgeCheck,
  Building2,
  HandCoins,
  IndianRupee,
  Loader2,
  MapPin,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";

import axiosInstance from "../../../api/axiosInstance";
import LoadingSpinner from "../../../components/common/LoadingSpinner";
import { getCurrentUser } from "../../../utils/authStorage";
import { startRazorpayDonation } from "../../payments/startRazorpayDonation";
import { usePaymentCapabilities } from "../../payments/usePaymentCapabilities";

function DonateCharitiesPage() {
  const {
    capabilities,
    canUseMockPayments,
    loading: paymentCapabilitiesLoading,
    supports,
  } = usePaymentCapabilities();
  const [charities, setCharities] = useState([]);
  const [selectedCharity, setSelectedCharity] = useState(null);

  const [searchTerm, setSearchTerm] = useState("");
  const [stateFilter, setStateFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  async function fetchCharities() {
    try {
      setLoading(true);
      setError("");

      const response = await axiosInstance.get("/charities/");
      const data = response.data;

      if (Array.isArray(data)) {
        setCharities(data);
      } else if (Array.isArray(data.results)) {
        setCharities(data.results);
      } else if (Array.isArray(data.charities)) {
        setCharities(data.charities);
      } else {
        setCharities([]);
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "Unable to load approved charities."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchCharities();
  }, []);

  function handleDonationSuccess(donation) {
    const transactionId = donation?.transaction_id || "created";

    setSelectedCharity(null);
    setSuccess(`Donation successful. Transaction: ${transactionId}`);

    fetchCharities();
  }

  const states = [
    "ALL",
    ...new Set(charities.map((item) => item.state).filter(Boolean)),
  ];

  const filteredCharities = charities.filter((charity) => {
    const matchesState = stateFilter === "ALL" || charity.state === stateFilter;

    if (!matchesState) return false;

    if (!searchTerm.trim()) return true;

    const value = searchTerm.toLowerCase();

    return (
      charity.organization_name?.toLowerCase().includes(value) ||
      charity.registration_number?.toLowerCase().includes(value) ||
      charity.contact_person_name?.toLowerCase().includes(value) ||
      charity.city?.toLowerCase().includes(value) ||
      charity.state?.toLowerCase().includes(value) ||
      charity.mission?.toLowerCase().includes(value)
    );
  });

  if (loading) {
    return <LoadingSpinner text="Loading approved charities..." />;
  }

  const canDonate = supports("CHARITY");

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Donate
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-950">
            Approved Charities
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            Donate directly to SuperAdmin-approved charity organizations using{" "}
            {canUseMockPayments ? "mock payment." : "Razorpay."}
          </p>
          {!paymentCapabilitiesLoading && !canDonate && (
            <p className="mt-2 text-sm font-semibold text-amber-700">
              {capabilities.message}
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={fetchCharities}
          className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm font-bold text-blue-700">
          {success}
        </div>
      )}

      <section className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-4 lg:grid-cols-[1fr_auto]">
          <div className="relative">
            <Search
              size={18}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
            />

            <input
              type="text"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              placeholder="Search charity name, city, state, mission..."
              className="w-full rounded-full border border-slate-300 bg-white py-3 pl-11 pr-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <select
            value={stateFilter}
            onChange={(event) => setStateFilter(event.target.value)}
            className="rounded-full border border-slate-300 bg-white px-5 py-3 text-sm font-bold text-slate-700 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
          >
            {states.map((state) => (
              <option key={state} value={state}>
                {state === "ALL" ? "All States" : state}
              </option>
            ))}
          </select>
        </div>
      </section>

      {filteredCharities.length === 0 ? (
        <section className="rounded-3xl border border-slate-200 bg-white p-10 text-center shadow-sm">
          <Building2 className="mx-auto text-slate-300" size={52} />

          <h2 className="mt-4 text-xl font-bold text-slate-950">
            No approved charities found
          </h2>

          <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
            Charities appear here only after SuperAdmin approves them.
          </p>
        </section>
      ) : (
        <section className="grid gap-5 xl:grid-cols-2">
          {filteredCharities.map((charity) => (
            <CharityCard
              key={charity.id}
              charity={charity}
              canDonate={canDonate}
              onDonateClick={setSelectedCharity}
            />
          ))}
        </section>
      )}

      <DonateCharityModal
        charity={selectedCharity}
        canDonate={canDonate}
        canUseMockPayments={canUseMockPayments}
        onClose={() => setSelectedCharity(null)}
        onSuccess={handleDonationSuccess}
      />
    </div>
  );
}

function CharityCard({ charity, canDonate, onDonateClick }) {
  const canReceiveDonations =
    charity.can_receive_donations === undefined
      ? true
      : Boolean(charity.can_receive_donations);

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <Building2 size={24} />
          </div>

          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-950">
              {charity.organization_name || "Charity Organization"}
            </h2>

            <BadgeCheck size={18} className="text-blue-700" />
          </div>

          <p className="mt-2 text-sm font-bold text-slate-500">
            Reg No: {charity.registration_number || "N/A"}
          </p>
        </div>

        <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-3 py-1 text-xs font-bold text-blue-700">
          <ShieldCheck size={13} />
          Approved
        </span>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {(charity.city || charity.state) && (
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-700">
            <MapPin size={13} />
            {charity.city || "N/A"}, {charity.state || "N/A"}
          </span>
        )}

        {charity.contact_person_name && (
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-700">
            Contact: {charity.contact_person_name}
          </span>
        )}
      </div>

      <p className="mt-4 line-clamp-3 text-sm leading-7 text-slate-600">
        {charity.mission ||
          charity.description ||
          "Approved charity organization ready to receive donations."}
      </p>

      <div className="mt-6 grid gap-3 sm:grid-cols-2">
        <AmountBox
          label="Total Received"
          value={charity.total_received_amount || 0}
        />

        <div className="rounded-2xl bg-[#f8fbff] p-4">
          <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
            Status
          </p>
          <p className="mt-1 text-sm font-bold text-blue-700">
            Verified Charity
          </p>
        </div>
      </div>

      <button
        type="button"
        onClick={() => onDonateClick(charity)}
        disabled={!canReceiveDonations || !canDonate}
        className="mt-6 flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-300"
      >
        {!canDonate
          ? "Payments Unavailable"
          : canReceiveDonations
          ? "Donate to Charity"
          : "Donation Closed"}
        <ArrowRight size={16} />
      </button>
    </div>
  );
}

function DonateCharityModal({
  charity,
  canDonate,
  canUseMockPayments,
  onClose,
  onSuccess,
}) {
  const [formData, setFormData] = useState({
    amount: "",
    message: "",
    is_anonymous: false,
    is_public: false,
    donor_country_code: "IN",
    fcra_declaration: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  if (!charity) return null;

  function handleChange(event) {
    const { name, value, type, checked } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  function getCurrentUserInfo() {
    const user = getCurrentUser();

    return {
      donorName: user?.username || user?.email || "",
      donorEmail: user?.email || "",
      donorPhone: user?.phone_number || "",
    };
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

  async function handleMockDonation(event) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      const response = await axiosInstance.post("/donations/create/", {
        donation_type: "CHARITY",
        charity_id: charity.id,
        amount: formData.amount,
        message: formData.message,
        is_anonymous: formData.is_anonymous,
        is_public: formData.is_public,
        donor_country_code: formData.donor_country_code,
        fcra_declaration: formData.fcra_declaration,
      });

      onSuccess(response.data?.donation);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  async function handleRazorpayDonation() {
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
          donation_type: "CHARITY",
          charity_id: charity.id,
          amount: formData.amount,
          message: formData.message,
          is_anonymous: formData.is_anonymous,
          is_public: formData.is_public,
          donor_country_code: formData.donor_country_code,
          fcra_declaration: formData.fcra_declaration,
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
              Donation Payment
            </p>

            <h2 className="mt-2 text-2xl font-bold text-slate-950">
              Donate to charity
            </h2>

            <p className="mt-2 text-sm text-slate-500">
              {charity.organization_name}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-500 hover:bg-slate-100"
          >
            <X size={22} />
          </button>
        </div>

        <form
          onSubmit={(event) => {
            event.preventDefault();
            if (!canDonate) {
              return;
            }
            if (canUseMockPayments) {
              handleMockDonation(event);
            } else {
              handleRazorpayDonation();
            }
          }}
          className="mt-6 space-y-5"
        >
          {error && (
            <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
              {error}
            </div>
          )}

          {!canDonate && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm font-medium text-amber-800">
              Payments are unavailable for this deployment.
            </div>
          )}

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Donor source country
            </label>
            <select
              name="donor_country_code"
              value={formData.donor_country_code}
              onChange={handleChange}
              disabled={loading}
              className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            >
              <option value="IN">India (domestic source)</option>
              <option value="US">United States</option>
              <option value="GB">United Kingdom</option>
              <option value="AE">United Arab Emirates</option>
              <option value="SG">Singapore</option>
              <option value="AU">Australia</option>
              <option value="ZZ">Other foreign source</option>
            </select>
          </div>

          {formData.donor_country_code !== "IN" && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <p className="text-sm font-bold text-amber-950">
                FCRA donor declaration required
              </p>
              <p className="mt-1 text-xs leading-5 text-amber-800">
                Foreign-source donations are held for charity FCRA review before a payment order is created.
              </p>
              <textarea
                name="fcra_declaration"
                value={formData.fcra_declaration}
                onChange={handleChange}
                required
                rows={3}
                maxLength={2000}
                placeholder="Confirm the foreign source and accuracy of your donor information."
                className="mt-3 w-full rounded-2xl border border-amber-300 bg-white p-3 text-sm text-slate-800 outline-none focus:border-amber-600 focus:ring-4 focus:ring-amber-100"
              />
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

          <div className={`grid gap-3 ${canUseMockPayments ? "sm:grid-cols-2" : ""}`}>
            {canUseMockPayments && (
              <button
                type="submit"
                disabled={loading || !canDonate}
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
            )}

            <button
              type="button"
              disabled={loading || !formData.amount || !canDonate}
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

          <div className="rounded-2xl border border-blue-100 bg-blue-50 p-4 text-sm leading-6 text-blue-800">
            {canUseMockPayments
              ? "Use Mock Donation for development testing, or Razorpay for test gateway payment."
              : "Use Razorpay to complete this donation securely."}
          </div>
        </form>
      </div>
    </div>
  );
}

function AmountBox({ label, value }) {
  return (
    <div className="rounded-2xl bg-[#f8fbff] p-4">
      <p className="text-xs font-bold uppercase tracking-wide text-slate-500">
        {label}
      </p>

      <p className="mt-1 text-sm font-bold text-slate-950">
        {formatMoney(value)}
      </p>
    </div>
  );
}

function formatMoney(value) {
  const amount = Number(value || 0);

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(amount);
}

export default DonateCharitiesPage;
