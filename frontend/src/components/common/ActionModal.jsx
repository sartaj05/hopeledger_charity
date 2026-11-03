import { AlertTriangle, CheckCircle2, X } from "lucide-react";
import { useEffect, useState } from "react";

function ActionModal({ open, title, description, onClose, children, actions, tone = "blue" }) {
  useEffect(() => {
    if (!open) return undefined;
    function handleKeyDown(event) {
      if (event.key === "Escape") onClose();
    }
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const toneClasses = {
    blue: "bg-blue-50 text-blue-700",
    red: "bg-red-50 text-red-700",
    amber: "bg-amber-50 text-amber-700",
  };

  return (
    <div
      className="fixed inset-0 z-[200] flex items-center justify-center bg-slate-950/60 px-4 py-6 backdrop-blur-sm"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-md rounded-[2rem] border border-slate-200 bg-white p-6 shadow-2xl" role="dialog" aria-modal="true" aria-labelledby="action-modal-title">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-3">
            <div className={`rounded-2xl p-3 ${toneClasses[tone]}`}>
              {tone === "red" ? <AlertTriangle size={22} /> : <CheckCircle2 size={22} />}
            </div>
            <div>
              <h2 id="action-modal-title" className="text-xl font-bold text-slate-950">{title}</h2>
              {description && <p className="mt-2 text-sm leading-6 text-slate-600">{description}</p>}
            </div>
          </div>
          <button type="button" onClick={onClose} className="rounded-xl p-2 text-slate-500 hover:bg-slate-100" aria-label="Close dialog">
            <X size={20} />
          </button>
        </div>
        {children}
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">{actions}</div>
      </div>
    </div>
  );
}

export function ConfirmModal({ open, title, description, onCancel, onConfirm, confirmLabel = "Confirm", tone = "red" }) {
  return (
    <ActionModal
      open={open}
      title={title}
      description={description}
      onClose={onCancel}
      tone={tone}
      actions={
        <>
          <button type="button" onClick={onCancel} className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">Cancel</button>
          <button type="button" onClick={onConfirm} className={`rounded-full px-5 py-2.5 text-sm font-bold text-white ${tone === "red" ? "bg-red-700 hover:bg-red-800" : "bg-blue-700 hover:bg-blue-800"}`}>{confirmLabel}</button>
        </>
      }
    />
  );
}

export function PromptModal({ open, title, description, placeholder, onCancel, onSubmit, submitLabel = "Submit", required = true }) {
  const [value, setValue] = useState("");

  useEffect(() => {
    if (open) setValue("");
  }, [open]);

  return (
    <ActionModal
      open={open}
      title={title}
      description={description}
      onClose={onCancel}
      tone="amber"
      actions={
        <>
          <button type="button" onClick={onCancel} className="rounded-full border border-slate-300 bg-white px-5 py-2.5 text-sm font-bold text-slate-700 hover:bg-slate-50">Cancel</button>
          <button type="button" disabled={required && !value.trim()} onClick={() => onSubmit(value.trim())} className="rounded-full bg-blue-700 px-5 py-2.5 text-sm font-bold text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-blue-300">{submitLabel}</button>
        </>
      }
    >
      <textarea autoFocus value={value} onChange={(event) => setValue(event.target.value)} placeholder={placeholder} rows={4} className="mt-5 w-full rounded-2xl border border-slate-300 p-4 text-sm text-slate-800 outline-none focus:border-blue-600 focus:ring-4 focus:ring-blue-100" />
    </ActionModal>
  );
}

export default ActionModal;
