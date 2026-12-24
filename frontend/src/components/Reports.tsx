import { useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";

const reports = [
  { id: "equipmentList", format: "Excel", categoryKey: "equipment", icon: "equipment", path: "/reports/equipments.xlsx", filename: "rapport_equipements.xlsx" },
  { id: "equipmentPdf", format: "PDF", categoryKey: "equipment", icon: "equipment", path: "/reports/equipments.pdf", filename: "rapport_equipements.pdf" },
  { id: "maintenanceHistory", format: "Excel", categoryKey: "maintenance", icon: "maintenance", path: "/reports/maintenance.xlsx", filename: "rapport_maintenance.xlsx" },
  { id: "technicianPerformance", format: "Excel", categoryKey: "team", icon: "audit", path: "/reports/technicians.xlsx", filename: "rapport_performance_techniciens.xlsx" },
  { id: "partsConsumption", format: "Excel", categoryKey: "stock", icon: "inventory", path: "/reports/parts-consumption.xlsx", filename: "rapport_consommation_pieces.xlsx" },
  { id: "downtime", format: "Excel", categoryKey: "analysis", icon: "warning", path: "/reports/downtime.xlsx", filename: "rapport_temps_arret.xlsx" },
  { id: "maintenanceCost", format: "Excel", categoryKey: "finance", icon: "iot", path: "/reports/maintenance-cost.xlsx", filename: "rapport_couts_maintenance.xlsx" },
  { id: "failureAnalysis", format: "Excel", categoryKey: "analysis", icon: "warning", path: "/reports/failures.xlsx", filename: "rapport_analyse_pannes.xlsx" },
];

function ReportIcon({ kind }: { kind: string }) {
  if (kind === "equipment") return <Icons.Equipment size={24} />;
  if (kind === "maintenance") return <Icons.Maintenance size={24} />;
  if (kind === "inventory") return <Icons.Inventory size={24} />;
  if (kind === "warning") return <Icons.Warning size={24} />;
  if (kind === "iot") return <Icons.IoT size={24} />;
  return <Icons.AuditLogs size={24} />;
}

export default function Reports() {
  const { t } = useTranslation();
  const [downloading, setDownloading] = useState("");

  async function download(report: typeof reports[number]) {
    setDownloading(report.path);
    try {
      await api.downloadReport(report.path, report.filename);
    } finally {
      setDownloading("");
    }
  }

  return <div className="reports-page">
    <header className="reports-hero">
      <div>
        <span className="reports-eyebrow">{t("reports.eyebrow")}</span>
        <h2>{t("reports.title")}</h2>
        <p>{t("reports.description")}</p>
      </div>
      <div className="reports-hero-icon"><Icons.AuditLogs size={38} /></div>
    </header>

    <div className="reports-summary">
      <div><strong>{reports.length}</strong><span>{t("reports.summary.availableReports")}</span></div>
      <div><strong>{new Set(reports.map((report) => report.categoryKey)).size}</strong><span>{t("reports.summary.analyzedDomains")}</span></div>
      <div><strong>Excel + PDF</strong><span>{t("reports.summary.formatsProfessional")}</span></div>
      <div className="reports-live"><i></i><strong>{t("reports.summary.liveDatabase")}</strong><span>{t("reports.summary.dataUpdated")}</span></div>
    </div>

    <div className="reports-section-head">
      <div><h3>{t("reports.sectionTitle")}</h3><p>{t("reports.sectionSubtitle")}</p></div>
      <span>{t("reports.modelsCount", { count: reports.length })}</span>
    </div>

    <div className="reports-grid">{reports.map((report) => <article key={report.path}>
      <div className="report-card-top">
        <div className={`report-icon report-icon-${report.icon}`}><ReportIcon kind={report.icon} /></div>
        <div className="report-tags"><span>{t(`reports.categories.${report.categoryKey}`)}</span><b className={`format-${report.format.toLowerCase()}`}>{report.format}</b></div>
      </div>
      <div className="report-copy"><h3>{t(`reports.items.${report.id}.title`)}</h3><p>{t(`reports.items.${report.id}.description`)}</p></div>
      <button className="report-export-button" disabled={Boolean(downloading)} onClick={() => download(report)}>
        <span>{downloading === report.path ? t("reports.generating") : t("reports.exportButton", { format: report.format })}</span><b>↓</b>
      </button>
    </article>)}</div>
  </div>;
}
