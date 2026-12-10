import { Bot, Loader2, MessageCircle, Send, X } from "lucide-react";
import { useState } from "react";

import axiosInstance from "../../api/axiosInstance";

const initialMessages = [
  {
    id: "welcome",
    role: "bot",
    text: "Namaste! I can help with donations, receipts, privacy rights, FCRA questions, refunds, and support tickets.",
  },
];

function ChatbotWidget() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState(initialMessages);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("EN");

  async function sendMessage(value = input, createTicket = false) {
    const message = value.trim();
    if (!message || loading) return;

    setInput("");
    setError("");
    setMessages((current) => [
      ...current,
      { id: `user-${Date.now()}`, role: "user", text: message },
    ]);
    setLoading(true);

    try {
      const response = await axiosInstance.post("/chatbot/ask/", {
        message,
        create_ticket: createTicket,
        language,
      });
      const data = response.data;
      setMessages((current) => [
        ...current,
        {
          id: `bot-${Date.now()}`,
          role: "bot",
          text: data.reply,
          actions: data.suggested_actions || [],
          ticketId: data.ticket_id,
        },
      ]);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          err.response?.data?.message ||
          "The assistant is unavailable. Please use the Support center.",
      );
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    sendMessage();
  }

  function handleSuggestedAction(action) {
    const createTicket = /support|ticket|refund/i.test(action);
    sendMessage(action, createTicket);
  }

  return (
    <>
      {open && (
        <section
          aria-label="HopeLedger support assistant"
          className="fixed bottom-24 right-4 z-40 flex w-[min(92vw,380px)] flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-2xl sm:right-6"
        >
          <div className="flex items-center justify-between bg-slate-950 px-5 py-4 text-white">
            <div className="flex items-center gap-3">
              <div className="rounded-2xl bg-blue-600 p-2"><Bot size={19} /></div>
              <div>
                <p className="font-bold">HopeLedger Assistant</p>
                <p className="text-xs text-slate-300">Policy-aware support</p>
              </div>
            </div>
            <div className="flex items-center gap-2"><select aria-label="Assistant language" value={language} onChange={(event) => setLanguage(event.target.value)} className="rounded-full border border-white/20 bg-white/10 px-2 py-1 text-xs font-bold text-white"><option value="EN" className="text-slate-900">EN</option><option value="HI" className="text-slate-900">हिन्दी</option></select><button type="button" onClick={() => setOpen(false)} aria-label="Close assistant" className="rounded-full p-2 hover:bg-white/10"><X size={18} /></button></div>
          </div>

          <div className="max-h-[min(60vh,460px)] space-y-3 overflow-y-auto bg-slate-50 p-4">
            {messages.map((message) => (
              <div key={message.id} className={message.role === "user" ? "ml-8" : "mr-4"}>
                <div className={`rounded-2xl px-4 py-3 text-sm leading-6 ${message.role === "user" ? "bg-blue-700 text-white" : "border border-slate-200 bg-white text-slate-700"}`}>
                  {message.text}
                </div>
                {message.ticketId && <p className="mt-1 text-xs font-bold text-teal-700">Support ticket #{message.ticketId} created.</p>}
                {message.role === "bot" && message.actions?.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-2">
                    {message.actions.map((action) => (
                      <button key={action} type="button" onClick={() => handleSuggestedAction(action)} disabled={loading} className="rounded-full border border-blue-200 bg-white px-3 py-1.5 text-xs font-bold text-blue-700 hover:bg-blue-50 disabled:opacity-50">
                        {action}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {loading && <div className="flex items-center gap-2 text-xs font-semibold text-slate-500"><Loader2 size={15} className="animate-spin" /> Checking approved support guidance...</div>}
            {error && <p className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs font-semibold text-red-700">{error}</p>}
          </div>

          <form onSubmit={handleSubmit} className="flex gap-2 border-t border-slate-200 bg-white p-3">
            <label htmlFor="chatbot-message" className="sr-only">Ask the HopeLedger Assistant</label>
            <input id="chatbot-message" value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask about payments or receipts..." className="min-w-0 flex-1 rounded-full border border-slate-300 px-4 py-2.5 text-sm outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
            <button type="submit" disabled={loading || !input.trim()} aria-label="Send message" className="rounded-full bg-blue-700 p-3 text-white hover:bg-blue-800 disabled:bg-slate-300"><Send size={17} /></button>
          </form>
        </section>
      )}

      <button type="button" onClick={() => setOpen((current) => !current)} aria-label={open ? "Close support assistant" : "Open support assistant"} className="fixed bottom-6 right-4 z-40 inline-flex items-center gap-2 rounded-full bg-blue-700 px-5 py-3 text-sm font-bold text-white shadow-xl hover:bg-blue-800 sm:right-6">
        {open ? <X size={18} /> : <MessageCircle size={18} />}
        {open ? "Close" : "Ask HopeLedger"}
      </button>
    </>
  );
}

export default ChatbotWidget;
