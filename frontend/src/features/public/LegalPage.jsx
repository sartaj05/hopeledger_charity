import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import axiosInstance from "../../api/axiosInstance";

const PRIVACY_CONTACT_EMAIL =
  import.meta.env.VITE_PRIVACY_CONTACT_EMAIL || "privacy@hopeledger.local";
const GRIEVANCE_CONTACT_EMAIL =
  import.meta.env.VITE_GRIEVANCE_CONTACT_EMAIL || "grievance@hopeledger.local";
const LEGAL_LAST_UPDATED =
  import.meta.env.VITE_LEGAL_LAST_UPDATED || "10 December 2026";

const DOCUMENTS = {
  privacy: {
    title: "Privacy notice",
    intro:
      "HopeLedger uses personal data to provide verified charity and donation services, protect users, maintain transaction records, and respond to support or rights requests.",
    sections: [
      ["Data we use", "Account, contact, identity, donation, payment, support, device, and audit information that you provide or that is generated when you use the service."],
      ["Why we use it", "Account security, charity verification, payment processing, receipts, fraud prevention, public-ledger publication only where you explicitly opt in, and legal recordkeeping."],
      ["Your choices", "You can change privacy preferences, withdraw marketing consent, request access, export, correction, deletion, or raise a privacy complaint from your account data-rights page."],
      ["Retention", "Transaction, fraud, audit, and compliance records may be retained for the configured legal and operational retention period. Account deletion requests are reviewed so required records are not destroyed unlawfully."],
      ["Contact", `Privacy questions: ${PRIVACY_CONTACT_EMAIL}. Grievance contact: ${GRIEVANCE_CONTACT_EMAIL}.`],
    ],
  },
  terms: {
    title: "Terms of use",
    intro:
      "HopeLedger is a technology platform for verified charity information, donation workflows, and transparency records. Use of the platform does not make HopeLedger the receiving charity unless the published settlement model expressly says so.",
    sections: [
      ["Eligibility", "Use accurate information, keep your credentials secure, and do not use the service for unlawful, fraudulent, or misleading activity."],
      ["Charity responsibility", "Each receiving charity is responsible for its registration, bank or payment-provider relationship, use of funds, donor communications, and applicable tax obligations."],
      ["Platform records", "Payment status is final only after gateway verification. Public-ledger publication is optional and requires donor consent."],
      ["Changes", "We may update these terms for operational, legal, or security reasons and will publish the current version."],
    ],
  },
  refunds: {
    title: "Refund policy",
    intro:
      "Refunds are handled case-by-case through the payment provider and the receiving charity’s approved process. A refund is not complete until the gateway confirms it.",
    sections: [
      ["Request a refund", "Sign in, open the donation record, and contact support with the transaction ID and reason. Never send full card or UPI credentials."],
      ["Processing", "HopeLedger may request information from the receiving charity or payment provider before authorizing an operational refund."],
      ["Status", "The donation record will show pending, successful, failed, or refunded status. Payment-provider timelines may apply."],
      ["Contact", `Refund and grievance support: ${GRIEVANCE_CONTACT_EMAIL}.`],
    ],
  },
  grievance: {
    title: "Grievance redressal",
    intro:
      "Report payment, charity, privacy, safety, accessibility, or beneficiary-consent concerns through the support center or the published grievance contact.",
    sections: [
      ["What to include", "Transaction or campaign reference, a clear description, relevant dates, and the outcome you are requesting. Do not include passwords or payment secrets."],
      ["Review", "The support team may request additional information, route the matter to the receiving charity or payment provider, and record the resolution for audit purposes."],
      ["Contact", `Grievance officer: ${GRIEVANCE_CONTACT_EMAIL}. Privacy complaints: ${PRIVACY_CONTACT_EMAIL}.`],
    ],
  },
};

function LegalPage() {
  const { slug = "privacy" } = useParams();
  const [publishedDocument, setPublishedDocument] = useState(null);

  useEffect(() => {
    let active = true;
    axiosInstance
      .get(`/accounts/legal/${slug}/`)
      .then((response) => {
        if (active) setPublishedDocument(response.data);
      })
      .catch(() => {
        if (active) setPublishedDocument(null);
      });
    return () => {
      active = false;
    };
  }, [slug]);

  const document = publishedDocument || DOCUMENTS[slug] || DOCUMENTS.privacy;
  const sections = (document.sections || []).map((section) =>
    Array.isArray(section) ? section : [section.heading, section.body],
  );

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-10">
        <Link to="/" className="text-sm font-bold text-blue-700 hover:text-blue-900">
          ← Back to HopeLedger
        </Link>
        <p className="mt-8 text-xs font-bold uppercase tracking-[0.18em] text-blue-700">
          HopeLedger · India
        </p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">{document.title}</h1>
        <p className="mt-4 text-sm text-slate-500">Last updated: {document.version || LEGAL_LAST_UPDATED}</p>
        <p className="mt-8 text-base leading-8 text-slate-700">{document.intro || document.summary}</p>
        <div className="mt-8 space-y-6">
          {sections.map(([heading, body]) => (
            <section key={heading}>
              <h2 className="text-lg font-bold text-slate-950">{heading}</h2>
              <p className="mt-2 text-sm leading-7 text-slate-600">{body}</p>
            </section>
          ))}
        </div>
        <p className="mt-10 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-6 text-amber-900">
          This page is an operational product notice and must be reviewed and finalized by HopeLedger’s Indian legal, tax, and compliance advisers before live launch.
        </p>
      </div>
    </main>
  );
}

export default LegalPage;
