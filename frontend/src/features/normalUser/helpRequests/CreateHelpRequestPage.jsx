import { useState } from "react";
import { ArrowLeft, ClipboardList, Send } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import axiosInstance from "../../../api/axiosInstance";

const categories = [
  "FOOD",
  "MEDICAL",
  "EDUCATION",
  "EMERGENCY",
  "SHELTER",
  "BUSINESS",
  "LIVELIHOOD",
  "OTHER",
];

const categoryLabels = {
  FOOD: "Food",
  MEDICAL: "Medical",
  EDUCATION: "Education",
  EMERGENCY: "Emergency",
  SHELTER: "Shelter",
  BUSINESS: "Small Business",
  LIVELIHOOD: "Livelihood & Self-Reliance",
  OTHER: "Other",
};

function CreateHelpRequestPage() {
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    full_name: "",
    beneficiary_relationship: "",
    phone_number: "",
    city: "",
    state: "",
    pincode: "",
    category: "OTHER",
    title: "",
    reason: "",
    required_amount: "",
    is_urgent: false,
    business_type: "",
    business_plan: "",
    equipment_needed: "",
    expected_monthly_income: "",
    beneficiary_skills: "",
    beneficiary_consent: false,
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function handleChange(event) {
    const { name, value, type, checked } = event.target;

    setFormData((prev) => ({
      ...prev,
      [name]: type === "checkbox" ? checked : value,
    }));
  }

  function getApiError(err) {
    const data = err.response?.data;

    if (!data) return "Unable to create help request.";

    if (typeof data === "string") return data;
    if (data.detail) return data.detail;
    if (data.non_field_errors) return data.non_field_errors[0];

    const firstKey = Object.keys(data)[0];
    if (firstKey && Array.isArray(data[firstKey])) {
      return data[firstKey][0];
    }

    return "Unable to create help request.";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const payload = {
        ...formData,
        required_amount: Number(formData.required_amount).toFixed(2),
      };

      const response = await axiosInstance.post("/help-requests/my/", payload);

      navigate(`/user/help-requests/${response.data.id}/documents`);
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Link
        to="/user/help-requests"
        className="inline-flex items-center gap-2 rounded-full bg-white px-4 py-2 text-sm font-bold text-slate-600 ring-1 ring-slate-200 hover:text-blue-700"
      >
        <ArrowLeft size={16} />
        Back to requests
      </Link>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-8">
          <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
            <ClipboardList size={28} />
          </div>

          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">
            Help Request
          </p>

          <h1 className="mt-3 text-3xl font-bold text-slate-950">
            Create a help request
          </h1>

          <p className="mt-3 text-sm leading-7 text-slate-500">
            You can request support for yourself, a family member, or another
            person. Add accurate beneficiary details and supporting documents.
            SuperAdmin approval is required before the request becomes public.
          </p>
        </div>

        {error && (
          <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="grid gap-5 md:grid-cols-2">
            <Input
              label="Full Name"
              name="full_name"
              value={formData.full_name}
              onChange={handleChange}
              required
            />
            <Input
              label="Your Relationship to Beneficiary"
              name="beneficiary_relationship"
              value={formData.beneficiary_relationship}
              onChange={handleChange}
              placeholder="Self, mother, neighbour, community volunteer"
              required
            />
            <Input
              label="Phone Number"
              name="phone_number"
              value={formData.phone_number}
              onChange={handleChange}
              required
            />
          </div>

          <div className="grid gap-5 md:grid-cols-3">
            <Input
              label="City"
              name="city"
              value={formData.city}
              onChange={handleChange}
              required
            />
            <Input
              label="State"
              name="state"
              value={formData.state}
              onChange={handleChange}
              required
            />
            <Input
              label="Pincode"
              name="pincode"
              value={formData.pincode}
              onChange={handleChange}
              required
            />
          </div>

          <div className="grid gap-5 md:grid-cols-2">
            <div>
              <label className="mb-2 block text-sm font-bold text-slate-700">
                Category
              </label>
              <select
                name="category"
                value={formData.category}
                onChange={handleChange}
                className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
              >
                {categories.map((category) => (
                  <option key={category} value={category}>
                    {categoryLabels[category] || category}
                  </option>
                ))}
              </select>
            </div>

            <Input
              label="Required Amount"
              name="required_amount"
              type="number"
              min="1"
              value={formData.required_amount}
              onChange={handleChange}
              required
            />
          </div>

          <Input
            label="Request Title"
            name="title"
            value={formData.title}
            onChange={handleChange}
            required
          />

          {formData.category === "LIVELIHOOD" && (
            <div className="rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm leading-6 text-teal-800">
              Describe the income plan clearly: shop or platform type, tools or
              equipment needed, estimated costs, expected income, and how this
              support will help the person become self-reliant.
            </div>
          )}

          {(formData.category === "BUSINESS" || formData.category === "LIVELIHOOD") && (
            <div className="space-y-4 rounded-2xl border border-teal-200 bg-teal-50 p-5">
              <p className="text-sm font-bold text-teal-900">Business and self-reliance details</p>
              <div className="grid gap-4 md:grid-cols-2">
                <Input label="Business or livelihood type" name="business_type" value={formData.business_type} onChange={handleChange} required />
                <Input label="Expected monthly income" name="expected_monthly_income" type="number" min="0" value={formData.expected_monthly_income} onChange={handleChange} required />
                <Input label="Equipment or support needed" name="equipment_needed" value={formData.equipment_needed} onChange={handleChange} required />
                <Input label="Beneficiary skills" name="beneficiary_skills" value={formData.beneficiary_skills} onChange={handleChange} required />
              </div>
              <textarea name="business_plan" value={formData.business_plan} onChange={handleChange} required rows={4} placeholder="Explain the plan, beneficiaries, costs, and expected self-reliance outcome." className="w-full rounded-2xl border border-teal-200 bg-white p-4 text-sm outline-none focus:border-teal-600 focus:ring-4 focus:ring-teal-100" />
              <label className="flex items-start gap-3 text-sm text-teal-900"><input type="checkbox" name="beneficiary_consent" checked={formData.beneficiary_consent} onChange={handleChange} className="mt-1 accent-teal-700" required /><span>I confirm that the beneficiary has provided consent for this request and document verification.</span></label>
            </div>
          )}

          <div>
            <label className="mb-2 block text-sm font-bold text-slate-700">
              Reason for Help
            </label>
            <textarea
              name="reason"
              value={formData.reason}
              onChange={handleChange}
              required
              rows={6}
              placeholder="Explain why help is needed..."
              className="w-full rounded-2xl border border-slate-300 bg-white p-4 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
            />
          </div>

          <label className="flex cursor-pointer items-center gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <input
              type="checkbox"
              name="is_urgent"
              checked={formData.is_urgent}
              onChange={handleChange}
              className="h-4 w-4 accent-blue-700"
            />
            <span className="text-sm font-bold text-slate-700">
              Mark this request as urgent
            </span>
          </label>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-blue-700 px-6 py-4 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300"
          >
            {loading ? "Creating..." : "Create Request"}
            <Send size={17} />
          </button>
        </form>
      </div>
    </div>
  );
}

function Input({ label, name, value, onChange, type = "text", ...props }) {
  return (
    <div>
      <label className="mb-2 block text-sm font-bold text-slate-700">
        {label}
      </label>
      <input
        type={type}
        name={name}
        value={value}
        onChange={onChange}
        className="w-full rounded-2xl border border-slate-300 bg-white px-4 py-3.5 text-sm font-medium text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100"
        {...props}
      />
    </div>
  );
}

export default CreateHelpRequestPage;
