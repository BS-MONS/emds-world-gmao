// Converts a French status label (e.g. "En attente de pieces") into the
// matching CSS class suffix (e.g. "en_attente_de_pieces") used by the
// .status-badge-* rules in styles/index.css. Accent-insensitive so any
// status string (equipment, work order, purchase order) maps consistently.
export function statusToClass(status?: string | null): string {
  const decomposed = (status || "").toLowerCase().normalize("NFD");
  let stripped = "";
  for (const ch of decomposed) {
    const code = ch.codePointAt(0) || 0;
    const isCombiningMark = code >= 0x300 && code <= 0x36f;
    if (!isCombiningMark) stripped += ch;
  }
  return stripped.trim().replace(/\s+/g, "_");
}

// Maps a French priority label to the CSS modifier used by the
// .priority-* / .work-order-card rules in styles/index.css.
export function priorityToClass(priority?: string | null): string {
  if (priority === "Critique") return "critical";
  if (priority === "Haute") return "high";
  if (priority === "Basse") return "low";
  return "medium";
}

const VALUE_KEYS: Record<string, string> = {
  "En marche": "running", "En maintenance": "underMaintenance", "En panne": "brokenDown",
  "Hors service": "outOfService", "Non renseigne": "notSpecified", "Non renseigné": "notSpecified",
  "Planifiée": "planned", "En cours": "inProgress", "En attente de pièces": "waitingParts",
  "Terminée": "completed", "Annulée": "cancelled", "Ouvert": "open", "Fermé": "closed",
  "Besoin": "needed", "Approbation": "approval", "Commandé": "ordered", "Livré": "delivered",
  "Installé": "installed", "Basse": "low", "Moyenne": "medium", "Haute": "high",
  "Critique": "critical", "Préventive": "preventive", "Preventif": "preventive",
  "Corrective": "corrective", "Prédictive": "predictive", "Predictif": "predictive",
  "Urgente": "urgent", "checkbox": "checkbox", "number": "number", "signature": "signature",
  "Faible": "low", "Modérée": "medium", "Élevée": "high"
};

export function localizedValue(t: (key: string, options?: any) => string, value?: string | null): string {
  if (!value) return "";
  const key = VALUE_KEYS[value];
  return key ? t(`values.${key}`, { defaultValue: value }) : value;
}

export function localeFor(_language?: string): string {
  return "en-US";
}
