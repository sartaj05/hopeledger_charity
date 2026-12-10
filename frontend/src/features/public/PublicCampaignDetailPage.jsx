import { ArrowLeft, CalendarDays, CheckCircle2, Copy, ExternalLink, FileCheck2, Image, Target, WalletCards } from "lucide-react";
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
          <div className="flex items-start justify-between gap-4"><div><h2 className="text-xl font-bold text-slate-950">Campaign impact timeline</h2><p className="mt-1 text-sm text-slate-500">Verified milestones, evidence, and reported spending shared by the receiving charity.</p></div><CheckCircle2 className="shrink-0 text-emerald-600" size={24} /></div>
          <div className="mt-7 space-y-6">{campaign.impact_updates.map((update, index) => <ImpactTimelineEntry key={update.id} update={update} isLast={index === campaign.impact_updates.length - 1} />)}</div>
        </section>
      )}
    </main>
  );
}

function ImpactTimelineEntry({ update, isLast }) {
  const dateValue = update.published_at || update.created_at;
  return (
    <article className="relative flex gap-4">
      <div className="flex w-8 shrink-0 flex-col items-center"><div className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-700 text-white"><CheckCircle2 size={16} /></div>{!isLast && <div className="mt-2 w-0.5 flex-1 bg-blue-100" />}</div>
      <div className="min-w-0 flex-1 rounded-2xl border border-slate-200 bg-slate-50 p-5"><div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-start"><div><h3 className="font-bold text-slate-950">{update.title}</h3>{dateValue && <p className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-slate-500"><CalendarDays size={13} /> {new Date(dateValue).toLocaleDateString("en-IN", { dateStyle: "medium" })}</p>}</div>{update.milestone_label && <span className="rounded-full bg-blue-100 px-3 py-1 text-xs font-bold text-blue-800">{update.milestone_label} · {update.milestone_percent}%</span>}</div><p className="mt-3 whitespace-pre-line text-sm leading-7 text-slate-600">{update.description}</p>{update.milestone_label && <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-200"><div className="h-full rounded-full bg-blue-700" style={{ width: `${Math.min(Number(update.milestone_percent || 0), 100)}%` }} /></div>}{update.amount_spent && <p className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-slate-600"><WalletCards size={15} /> Reported spent ₹{Number(update.amount_spent).toLocaleString("en-IN")}</p>}{update.attachments?.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{update.attachments.map((attachment) => <a key={attachment.id} href={attachment.download_url || undefined} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white px-3 py-2 text-xs font-bold text-blue-700 hover:bg-blue-50">{attachment.attachment_type === "PHOTO" ? <Image size={14} /> : <FileCheck2 size={14} />}{attachment.caption || formatAttachmentType(attachment.attachment_type)}</a>)}</div>}</div>
    </article>
  );
}

function formatAttachmentType(value) {
  return String(value || "Evidence").replaceAll("_", " ");
}

export default PublicCampaignDetailPage;
