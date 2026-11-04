import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import PublicFooter from "../../components/layout/PublicFooter";

export default function ResetPasswordPage() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const [form, setForm] = useState({ new_password: "", confirm_password: "" });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  function update(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      const response = await axiosInstance.post("/accounts/password-reset/confirm/", {
        uid: params.get("uid"), token: params.get("token"), ...form,
      });
      setMessage(response.data.message);
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      const data = err.response?.data;
      setError(data?.token?.[0] || data?.new_password?.[0] || data?.detail || "Unable to reset password.");
    }
  }

  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <header className="border-b border-slate-200 bg-white px-4 py-4 text-center"><Link to="/" className="text-lg font-bold text-slate-950">Charity Trust</Link></header>
      <main className="mx-auto flex max-w-md justify-center px-4 py-16">
        <section className="w-full rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Secure account</p>
          <h1 className="mt-3 text-3xl font-bold text-slate-950">Choose a new password</h1>
          {message && <div className="mt-5 rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-800">{message}</div>}
          {error && <div className="mt-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
          <form onSubmit={submit} className="mt-6 space-y-4">
            <input required minLength={8} name="new_password" type="password" placeholder="New password" value={form.new_password} onChange={update} className="w-full rounded-2xl border border-slate-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
            <input required minLength={8} name="confirm_password" type="password" placeholder="Repeat password" value={form.confirm_password} onChange={update} className="w-full rounded-2xl border border-slate-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
            <button className="w-full rounded-full bg-blue-700 px-5 py-3.5 text-sm font-bold text-white hover:bg-blue-800">Update password</button>
          </form>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}
