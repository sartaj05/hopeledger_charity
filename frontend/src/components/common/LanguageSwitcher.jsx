import { Languages } from "lucide-react";

import { useI18n } from "../../i18n/I18nProvider";

function LanguageSwitcher() {
  const { language, setLanguage, t } = useI18n();

  return (
    <label className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-bold text-slate-700 shadow-sm">
      <Languages size={15} />
      <span className="sr-only">{t("language")}</span>
      <select aria-label={t("language")} value={language} onChange={(event) => setLanguage(event.target.value)} className="bg-transparent outline-none">
        <option value="en">{t("english")}</option>
        <option value="hi">{t("hindi")}</option>
      </select>
    </label>
  );
}

export default LanguageSwitcher;
