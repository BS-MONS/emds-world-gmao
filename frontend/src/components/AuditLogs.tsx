import React from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { useApiResource } from "../hooks/useApiResource";
import { localeFor } from "../utils/status";

export default function AuditLogs() {
  const { t, i18n } = useTranslation();
  const { data: logs, loading, error } = useApiResource(() => api.getAuditLogs(), []);

  return (
    <div className="chart-card">
      <div className="chart-header">
        <div>
          <span className="chart-title">{t("audit.title")}</span>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {t("audit.subtitle")}
          </p>
        </div>
      </div>

      {loading && (
        <p style={{ padding: '16px', color: 'var(--text-secondary)' }}>{t("audit.loading")}</p>
      )}

      {!loading && error && (
        <p style={{ padding: '16px', color: 'var(--status-down)' }}>
          {t("audit.loadError")}
        </p>
      )}

      {!loading && !error && (!logs || logs.length === 0) && (
        <p style={{ padding: '16px', color: 'var(--text-secondary)' }}>{t("audit.empty")}</p>
      )}

      {!loading && !error && logs && logs.length > 0 && (
        <div className="table-wrapper">
          <table className="custom-table" style={{ fontSize: '0.85rem' }}>
            <thead>
              <tr>
                <th>{t("audit.table.user")}</th>
                <th>{t("audit.table.action")}</th>
                <th>{t("audit.table.dateTime")}</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((log: any) => (
                <tr key={log.id}>
                  <td style={{ fontWeight: 600 }}>👤 {log.user?.full_name || t("audit.systemUser")} ({log.user?.username || 'GMAO'})</td>
                  <td>
                    <span style={{ fontFamily: 'monospace', color: 'var(--primary-light)' }}>{log.action}</span>
                  </td>
                  <td>{new Date(log.timestamp).toLocaleString(localeFor(i18n.language))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
