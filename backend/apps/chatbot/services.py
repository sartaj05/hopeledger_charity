from apps.donations.payment_modes import payment_capabilities
from .models import ChatbotKnowledgeEntry


def _reply(intent, reply, suggested_actions=None, escalation_category=None):
    result = {
        "intent": intent,
        "reply": reply,
        "suggested_actions": suggested_actions or [],
        "escalation_available": True,
    }
    if escalation_category:
        result["escalation_category"] = escalation_category
    return result


def _knowledge_base_reply(text, language):
    entries = ChatbotKnowledgeEntry.objects.filter(
        status=ChatbotKnowledgeEntry.Status.PUBLISHED,
    ).order_by("-priority", "intent")
    for entry in entries:
        keywords = [str(keyword).strip().lower() for keyword in entry.trigger_keywords]
        if not any(keyword and keyword in text for keyword in keywords):
            continue
        reply = entry.response_hindi if language == "HI" and entry.response_hindi else entry.response_english
        return _reply(
            entry.intent.upper(),
            reply,
            entry.suggested_actions,
            entry.ticket_category if entry.requires_escalation else None,
        )
    return None


def answer_message(message, *, language="EN"):
    """Return a conservative, server-owned answer without storing chat history."""
    text = " ".join(message.lower().strip().split())
    configured_reply = _knowledge_base_reply(text, language)
    if configured_reply:
        return configured_reply
    capabilities = payment_capabilities()

    if text in {"hello", "hi", "namaste", "hey"} or text.startswith(
        ("hello ", "hi ", "namaste ", "hey ")
    ):
        return _reply(
            "GREETING",
            "Namaste! I can help with donations, payment status, receipts, privacy rights, FCRA/80G questions, and support tickets.",
            ["How can I donate?", "Where is my receipt?", "Contact support"],
        )

    if any(word in text for word in ("recurring", "monthly", "subscription")):
        return _reply(
            "RECURRING_PAYMENTS",
            "Recurring payment authorization is disabled until a compliant charity settlement route is implemented and tested. You can use an eligible one-time charity or campaign donation when the configured payment mode allows it.",
            ["Ask about one-time donations", "Open a payment support ticket"],
        )

    if any(word in text for word in ("donate", "donation", "payment", "pay")):
        if capabilities["mode"] == "DEMO_ONLY":
            payment_message = (
                "This environment is in demo-only mode, so real donations are disabled. "
                "Use the demo flow for internal testing only."
            )
        elif capabilities["mode"] == "CHARITY_MERCHANT":
            payment_message = (
                "One-time donations are available for approved charities and campaigns "
                "whose receiving merchant onboarding is active."
            )
        else:
            payment_message = capabilities["message"]
        return _reply(
            "PAYMENTS",
            f"{payment_message} Recurring and individual help-request payment paths are currently unavailable.",
            ["Why are recurring payments unavailable?", "Open a payment support ticket"],
        )

    if any(word in text for word in ("receipt", "80g", "10be", "10bd", "tax")):
        return _reply(
            "TAX_RECEIPTS",
            "An internal receipt is not the same as Form 10BE. Eligible donees must prepare Form 10BD and issue the official Form 10BE after filing. If your Form 10BE is missing, contact the receiving charity or open a support ticket with your donation ID.",
            ["Open a tax receipt support ticket", "What is Form 10BE?"],
        )

    if any(word in text for word in ("privacy", "delete", "deletion", "data", "consent")):
        return _reply(
            "PRIVACY_RIGHTS",
            "Open Privacy & Data Rights to export your account data, request correction or deletion, withdraw marketing consent, or submit a privacy complaint. Required payment, tax, fraud, and audit records may need to be retained.",
            ["Open Privacy & Data Rights", "Open a privacy support ticket"],
        )

    if any(word in text for word in ("foreign", "international", "fcra")):
        return _reply(
            "FCRA",
            "Foreign-source donations are accepted only for an approved charity that is explicitly FCRA-enabled with registration or documented prior permission. They cannot be routed to individual help requests. The receiving charity remains responsible for its FCRA compliance.",
            ["Open an FCRA support ticket", "Why was my foreign donation blocked?"],
        )

    if any(word in text for word in ("refund", "refunded", "return money")):
        return _reply(
            "REFUNDS",
            "Refunds are processed through the payment provider and the receiving charity’s approved process. Include your donation transaction ID in a support request, and never share card, UPI, password, or OTP details.",
            ["Open a refund support ticket"],
        )

    if any(word in text for word in ("support", "complaint", "grievance", "help", "agent")):
        return _reply(
            "SUPPORT_ESCALATION",
            "I can create a support ticket for a human review. Include only the transaction or request reference and a short description; do not include passwords, OTPs, or full payment credentials.",
            ["Create support ticket"],
        )

    return _reply(
        "GENERAL",
        "I can help with donations and payment modes, receipts and Form 10BE, privacy rights, refunds, FCRA controls, or support tickets. I do not provide legal or tax advice.",
        ["How can I donate?", "Where is my receipt?", "Create support ticket"],
    )
