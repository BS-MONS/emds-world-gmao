import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";

// Client-side cache of machine-translated free text (checklist items, work
// order/plan titles, etc.) keyed by "<lang>:<source text>", shared across
// every component using the hook so the same string is only requested once.
const cache = new Map<string, string>();
const pending = new Map<string, Promise<void>>();

/**
 * Translates a list of French source strings (data pulled from the backend,
 * not UI copy) into the app's active language via the DeepL-backed
 * /translate/batch endpoint. Returns a map from source text to its
 * translation; while a translation is in flight (or for French), the
 * original text is returned so nothing ever renders blank.
 */
export function useTranslatedTexts(texts: (string | undefined | null)[]): Record<string, string> {
  const { i18n } = useTranslation();
  const lang = (i18n.language || "fr").split("-")[0];
  const [, forceRender] = useState(0);

  const uniqueTexts = Array.from(new Set(texts.filter((t): t is string => !!t && t.trim().length > 0)));
  const depsKey = uniqueTexts.join("||");

  useEffect(() => {
    if (lang === "fr" || !uniqueTexts.length) return;
    const missing = uniqueTexts.filter((t) => !cache.has(`${lang}:${t}`));
    if (!missing.length) return;

    const batchKey = `${lang}::${missing.join("||")}`;
    if (pending.has(batchKey)) return;

    const promise = api.translateBatch(missing, lang).then((translations) => {
      Object.entries(translations).forEach(([source, translated]) => {
        cache.set(`${lang}:${source}`, translated);
      });
      forceRender((n) => n + 1);
    }).finally(() => {
      pending.delete(batchKey);
    });
    pending.set(batchKey, promise);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang, depsKey]);

  const result: Record<string, string> = {};
  uniqueTexts.forEach((t) => {
    result[t] = lang === "fr" ? t : (cache.get(`${lang}:${t}`) || t);
  });
  return result;
}

export function useTranslatedText(text: string | undefined | null): string {
  const map = useTranslatedTexts([text]);
  return text ? (map[text] || text) : "";
}
