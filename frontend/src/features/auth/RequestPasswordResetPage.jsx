import { useState } from "react";
import { Link } from "react-router-dom";
import axiosInstance from "../../api/axiosInstance";
import PublicFooter from "../../components/layout/PublicFooter";

export default function RequestPasswordResetPage() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setMessage("");
    try {
      const response = await axiosInstance.post("/accounts/password-reset/", { email });
      setMessage(response.data.message);
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to request a password reset.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#f8fbff]">
      <header className="border-b border-slate-200 bg-white px-4 py-4 text-center">
        <Link to="/" className="text-lg font-bold text-slate-950">Charity Trust</Link>
      </header>
      <main className="mx-auto flex max-w-md justify-center px-4 py-16">
        <section className="w-full rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">Account recovery</p>
          <h1 className="mt-3 text-3xl font-bold text-slate-950">Reset your password</h1>
          <p className="mt-3 text-sm leading-6 text-slate-500">Enter your account email and we will send a secure reset link.</p>
          {message && <div className="mt-5 rounded-2xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-800">{message}</div>}
          {error && <div className="mt-5 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
          <form onSubmit={submit} className="mt-6 space-y-4">
            <label className="block text-sm font-bold text-slate-700">Email address
              <input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} className="mt-2 w-full rounded-2xl border border-slate-300 px-4 py-3 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
            </label>
            <button disabled={loading} className="w-full rounded-full bg-blue-700 px-5 py-3.5 text-sm font-bold text-white hover:bg-blue-800 disabled:bg-blue-300">{loading ? "Sending..." : "Send reset link"}</button>
          </form>
          <Link to="/login" className="mt-6 block text-center text-sm font-bold text-blue-700">Back to login</Link>
        </section>
      </main>
      <PublicFooter />
    </div>
  );
}
