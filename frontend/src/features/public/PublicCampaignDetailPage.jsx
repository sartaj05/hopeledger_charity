import { ArrowLeft, Copy, ExternalLink, Target } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import axiosInstance from "../../api/axiosInstance";

function upsertMeta(attribute, name, content) {
  if (!content) return;
  let element = document.head.querySelector(`meta[${attribute}="${name}"]`);
  if (!element) {
    element = document.createElement("meta");
    element.setAttribute(attribute, name);
    document.head.appendChild(element);
  }
  element.setAttribute("content", content);
}

function PublicCampaignDetailPage() {
  const { campaignId } = useParams();
  const [campaign, setCampaign] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;

    async function loadCampaign() {
      try {
        setLoading(true);
        const response = await axiosInstance.get("/charities/campaigns/public/");
        const results = Array.isArray(response.data)
          ? response.data
          : response.data?.results || [];
        const match = results.find((item) => String(item.id) === String(campaignId));
        if (!match) throw new Error("This campaign is no longer publicly available.");
        if (active) setCampaign(match);
      } catch (requestError) {
        if (active) {
          setError(
            requestError.response?.data?.detail ||
              requestError.message ||
              "Unable to load this campaign."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadCampaign();
    return () => {
      active = false;
    };
  }, [campaignId]);

  useEffect(() => {
    if (!campaign) return undefined;
    const shareUrl = campaign.share_url || window.location.href;
    const title = `${campaign.title} · ${campaign.charity_name || "HopeLedger"}`;
    document.title = title;
    upsertMeta("property", "og:title", title);
    upsertMeta("property", "og:description", campaign.description);
    upsertMeta("property", "og:url", shareUrl);
    upsertMeta("property", "og:type", "website");
    upsertMeta("name", "description", campaign.description);
    upsertMeta("name", "twitter:card", "summary_large_image");
    if (campaign.share_image_url) {
      upsertMeta("property", "og:image", campaign.share_image_url);
    }
    return undefined;
  }, [campaign]);

  async function copyLink() {
    const shareUrl = campaign?.share_url || window.location.href;
    await navigator.clipboard?.writeText(shareUrl);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }

  async function shareCampaign() {
    const shareUrl = campaign?.share_url || window.location.href;
    if (navigator.share) {
      await navigator.share({
        title: campaign.title,
        text: campaign.description,
        url: shareUrl,
      });
      return;
    }
    await copyLink();
  }

  if (loading) {
    return <div className="mx-auto max-w-4xl px-6 py-20 text-center">Loading campaign…</div>;
  }

  if (error || !campaign) {
    return (
      <div className="mx-auto max-w-2xl px-6 py-20 text-center">
        <p className="text-sm font-semibold text-red-600">{error || "Campaign not found."}</p>
        <Link to="/" className="mt-6 inline-flex items-center gap-2 font-bold text-blue-700">
          <ArrowLeft size={16} /> Back to HopeLedger
        </Link>
      </div>
    );
  }

  const goal = Number(campaign.goal_amount || 0);
  const collected = Number(campaign.collected_amount || campaign.received_amount || 0);
  const progress = goal ? Math.min(Math.round((collected / goal) * 100), 100) : 0;

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-6 py-10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to="/" className="inline-flex items-center gap-2 text-sm font-bold text-slate-600 hover:text-blue-700">
          <ArrowLeft size={16} /> HopeLedger
        </Link>
        <div className="flex gap-2">
          <button type="button" onClick={copyLink} className="inline-flex items-center gap-2 rounded-full border border-slate-300 px-4 py-2 text-sm font-bold text-slate-700 hover:bg-slate-50">
            <Copy size={16} /> {copied ? "Copied" : "Copy link"}
          </button>
          <button type="button" onClick={shareCampaign} className="inline-flex items-center gap-2 rounded-full bg-blue-700 px-4 py-2 text-sm font-bold text-white hover:bg-blue-800">
            <ExternalLink size={16} /> Share campaign
          </button>
        </div>
      </div>

      <section className="rounded-3xl border border-slate-200 bg-white p-7 shadow-sm">
        <div className="flex items-start justify-between gap-5">
          <div>
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-700">
              <Target size={24} />
            </div>
            <p className="text-sm font-bold uppercase tracking-[0.18em] text-blue-700">{campaign.charity_name || "Approved charity"}</p>
            <h1 className="mt-2 text-3xl font-bold text-slate-950">{campaign.title}</h1>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">PUBLIC</span>
        </div>
        <p className="mt-6 whitespace-pre-line text-base leading-8 text-slate-600">{campaign.description}</p>
        <div className="mt-7 rounded-2xl bg-slate-50 p-5">
          <div className="flex items-center justify-between text-sm font-bold text-slate-600">
            <span>Funding progress</span>
            <span className="text-blue-700">{progress}%</span>
          </div>
          <div className="mt-3 h-2.5 overflow-hidden rounded-full bg-slate-200">
            <div className="h-full rounded-full bg-blue-700" style={{ width: `${progress}%` }} />
          </div>
          <div className="mt-4 flex justify-between text-sm text-slate-600">
            <span>Collected ₹{collected.toLocaleString("en-IN")}</span>
            <span>Goal ₹{goal.toLocaleString("en-IN")}</span>
          </div>
        </div>
        <Link to="/login" className="mt-6 inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white hover:bg-blue-800">
          Sign in to donate <ExternalLink size={16} />
        </Link>
      </section>

      {campaign.impact_updates?.length > 0 && (
        <section className="rounded-3xl border border-slate-200 bg-white p-7 shadow-sm">
          <h2 className="text-xl font-bold text-slate-950">Impact updates</h2>
          <div className="mt-5 space-y-5">
            {campaign.impact_updates.map((update) => (
              <article key={update.id} className="border-b border-slate-100 pb-5 last:border-0 last:pb-0">
                <h3 className="font-bold text-slate-950">{update.title}</h3>
                <p className="mt-2 whitespace-pre-line text-sm leading-7 text-slate-600">{update.description}</p>
                {update.milestone_label && <p className="mt-2 text-sm font-bold text-blue-700">{update.milestone_label} · {update.milestone_percent}%</p>}
                {update.amount_spent && <p className="mt-1 text-sm text-slate-500">Reported spent ₹{Number(update.amount_spent).toLocaleString("en-IN")}</p>}
              </article>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}

export default PublicCampaignDetailPage;
