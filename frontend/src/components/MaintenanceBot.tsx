import React, { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { localizedValue } from "../utils/status";

interface MaintenanceBotProps {
  onOpenEquipment: (code: string) => void;
}

type ChatMessage = {
  role: "bot" | "user";
  text: string;
  choices?: { label: string; equipmentId: number; equipmentCode: string }[];
  viewAction?: { label: string; equipmentCode: string };
  topRiskAction?: boolean;
};

// The AI assistant's replies come back as plain-ish Markdown (bold, bullet
// lists, the occasional table); the panel has no Markdown renderer, so
// without this a reply shows up as a wall of literal "**"/"|" characters.
// Dependency-free, and deliberately doesn't touch `dangerouslySetInnerHTML`.
function renderInline(text: string, keyPrefix: string): React.ReactNode[] {
  return text
    .split(/(\*\*[^*]+\*\*)/g)
    .filter((part) => part.length > 0)
    .map((part, i) =>
      part.startsWith("**") && part.endsWith("**") && part.length > 4 ? (
        <strong key={`${keyPrefix}-${i}`}>{part.slice(2, -2)}</strong>
      ) : (
        <React.Fragment key={`${keyPrefix}-${i}`}>{part}</React.Fragment>
      )
    );
}

function splitTableRow(row: string): string[] {
  const trimmed = row.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((cell) => cell.trim());
}

function renderRichText(text: string): React.ReactNode {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let key = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Markdown table: a "| ... |" header row followed by a "|---|---|" rule.
    if (trimmed.startsWith("|") && lines[i + 1] && /^\|?[\s:|-]+\|?$/.test(lines[i + 1].trim())) {
      const header = splitTableRow(trimmed);
      const rows: string[][] = [];
      let j = i + 2;
      while (j < lines.length && lines[j].trim().startsWith("|")) {
        rows.push(splitTableRow(lines[j]));
        j++;
      }
      blocks.push(
        <div className="maintenance-bot-table-wrap" key={`tblwrap-${key++}`}>
          <table className="maintenance-bot-table">
            <thead>
              <tr>{header.map((cell, ci) => <th key={ci}>{renderInline(cell, `th${key}-${ci}`)}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((row, ri) => (
                <tr key={ri}>{row.map((cell, ci) => <td key={ci}>{renderInline(cell, `td${key}-${ri}-${ci}`)}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      i = j;
      continue;
    }

    // Bullet list ("- " or "* " lines).
    if (/^[-*]\s+/.test(trimmed)) {
      const items: string[] = [];
      let j = i;
      while (j < lines.length && /^[-*]\s+/.test(lines[j].trim())) {
        items.push(lines[j].trim().replace(/^[-*]\s+/, ""));
        j++;
      }
      blocks.push(
        <ul key={`ul-${key++}`}>{items.map((item, ii) => <li key={ii}>{renderInline(item, `li${key}-${ii}`)}</li>)}</ul>
      );
      i = j;
      continue;
    }

    // "# Heading" lines -> bold paragraph (no separate heading styling needed here).
    const heading = trimmed.match(/^#{1,6}\s+(.*)$/);
    if (heading) {
      blocks.push(<p key={`h-${key++}`}><strong>{renderInline(heading[1], `hb${key}`)}</strong></p>);
      i++;
      continue;
    }

    blocks.push(<p key={`p-${key++}`}>{renderInline(trimmed, `pi${key}`)}</p>);
    i++;
  }

  return <>{blocks}</>;
}

export default function MaintenanceBot({ onOpenEquipment }: MaintenanceBotProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const [equipments, setEquipments] = useState<any[]>([]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open && messages.length === 0) {
      setMessages([{ role: "bot", text: t("maintenanceBot.greeting"), topRiskAction: true }]);
    }
    if (open && equipments.length === 0) {
      api.getEquipmentOverview().then(setEquipments).catch(() => setEquipments([]));
    }
  }, [open]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, open]);

  async function answerForEquipment(eq: any) {
    setBusy(true);
    try {
      const risk = await api.getEquipmentRisk(eq.id);
      const lines = [t("maintenanceBot.answerIntro", { name: eq.name, code: eq.equipment_id })];

      if (eq.status === "En panne") {
        lines.push(t("maintenanceBot.alreadyDown"));
      } else if (risk.risk_score >= 70) {
        lines.push(t("maintenanceBot.emergencyLikely", { score: risk.risk_score }));
      } else if (risk.risk_score >= 40) {
        lines.push(t("maintenanceBot.watchClosely", { score: risk.risk_score }));
      } else {
        lines.push(t("maintenanceBot.lowRisk", { score: risk.risk_score }));
      }

      lines.push(t("maintenanceBot.windowLabel", { days: risk.prediction_window_days }));

      if (risk.top_factors?.length) {
        const factorText = risk.top_factors
          .map((factor: any) => t(`equipment.predictive.factors.${factor.key}`, { defaultValue: factor.key }))
          .join(", ");
        lines.push(t("maintenanceBot.factorsLine", { factors: factorText }));
      }

      lines.push(risk.basis === "ml_model"
        ? t("equipment.predictive.basisMl", { count: risk.trained_on_samples })
        : t("equipment.predictive.basisHeuristic"));

      setMessages((prev) => [
        ...prev,
        { role: "bot", text: lines.join(" "), viewAction: { label: t("maintenanceBot.viewMachine"), equipmentCode: eq.equipment_id } },
      ]);
    } catch {
      setMessages((prev) => [...prev, { role: "bot", text: t("maintenanceBot.error") }]);
    } finally {
      setBusy(false);
    }
  }

  function historyForApi(): { role: "user" | "assistant"; content: string }[] {
    // Plain back-and-forth turns only; action-only bubbles (choice lists,
    // view-machine buttons) don't read as conversation on their own.
    return messages
      .filter((m) => !m.choices && !m.viewAction && !m.topRiskAction)
      .map((m) => ({ role: m.role === "bot" ? "assistant" : "user", content: m.text }));
  }

  async function handleSend(e: React.FormEvent) {
    e.preventDefault();
    const query = input.trim();
    if (!query || busy) return;
    const history = historyForApi();
    setMessages((prev) => [...prev, { role: "user", text: query }]);
    setInput("");
    setBusy(true);
    try {
      const reply = await api.sendAssistantMessage(query, history);
      setMessages((prev) => [...prev, { role: "bot", text: reply }]);
    } catch (err: any) {
      setMessages((prev) => [...prev, { role: "bot", text: err?.message || t("maintenanceBot.error") }]);
    } finally {
      setBusy(false);
    }
  }

  async function handleChoice(equipmentId: number) {
    const eq = equipments.find((item) => item.id === equipmentId);
    if (eq) await answerForEquipment(eq);
  }

  async function showTopRisk() {
    setBusy(true);
    try {
      const ranked = await api.getAtRiskEquipment(5);
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: t("maintenanceBot.topRiskIntro"),
          choices: ranked.map((item: any) => ({
            label: `${item.equipment_name} (${item.equipment_code}) — ${item.risk_score}% ${localizedValue(t, item.risk_level)}`,
            equipmentId: item.equipment_id,
            equipmentCode: item.equipment_code,
          })),
        },
      ]);
    } catch {
      setMessages((prev) => [...prev, { role: "bot", text: t("maintenanceBot.error") }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="maintenance-bot">
      {open && (
        <div className="maintenance-bot-panel" role="dialog" aria-label={t("maintenanceBot.title")}>
          <div className="maintenance-bot-header">
            <span>{t("maintenanceBot.title")}</span>
            <button type="button" onClick={() => setOpen(false)} aria-label={t("common.close")}>×</button>
          </div>
          <div className="maintenance-bot-messages" ref={scrollRef}>
            {messages.map((message, index) => (
              <div key={index} className={`maintenance-bot-bubble ${message.role}`}>
                <div className="maintenance-bot-text">{renderRichText(message.text)}</div>
                {message.choices && (
                  <div className="maintenance-bot-choices">
                    {message.choices.map((choice) => (
                      <button key={choice.equipmentId} type="button" onClick={() => handleChoice(choice.equipmentId)}>{choice.label}</button>
                    ))}
                  </div>
                )}
                {message.viewAction && (
                  <button type="button" className="maintenance-bot-view-btn" onClick={() => onOpenEquipment(message.viewAction!.equipmentCode)}>
                    {message.viewAction.label}
                  </button>
                )}
                {message.topRiskAction && (
                  <button type="button" className="maintenance-bot-view-btn" onClick={showTopRisk} disabled={busy}>
                    {t("maintenanceBot.topRiskButton")}
                  </button>
                )}
              </div>
            ))}
            {busy && <div className="maintenance-bot-bubble bot"><p>{t("maintenanceBot.thinking")}</p></div>}
          </div>
          <form className="maintenance-bot-input-row" onSubmit={handleSend}>
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={t("maintenanceBot.inputPlaceholder")}
              disabled={busy}
              autoFocus
            />
            <button type="submit" disabled={busy || !input.trim()}>{t("maintenanceBot.send")}</button>
          </form>
        </div>
      )}
      <button type="button" className="maintenance-bot-toggle" onClick={() => setOpen((prev) => !prev)} aria-label={t("maintenanceBot.title")}>
        {open ? "×" : (
          <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />
          </svg>
        )}
      </button>
    </div>
  );
}
