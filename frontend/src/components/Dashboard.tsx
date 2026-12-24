import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";

export default function Dashboard() {
  const { t } = useTranslation();
  const [kpis, setKpis] = useState<any>(null);
  const [charts, setCharts] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [sensorStatus, setSensorStatus] = useState<any>(null);

  useEffect(() => {
    async function loadData() {
      try {
        const [kpiRes, chartRes] = await Promise.all([
          api.getDashboardKPIs(),
          api.getDashboardCharts(),
        ]);
        setKpis(kpiRes);
        setCharts(chartRes);
        setLoadError(null);
      } catch (err) {
        console.error("Error loading dashboard data", err);
        setLoadError(t("dashboard.loadError"));
      } finally {
        setLoading(false);
      }
    }
    loadData();
    let interval: ReturnType<typeof setInterval> | null = null;
    const startPolling = () => {
      if (interval) return;
      interval = setInterval(loadData, 30000);
    };
    const stopPolling = () => {
      if (interval) {
        clearInterval(interval);
        interval = null;
      }
    };
    const handleVisibility = () => {
      if (document.visibilityState === "visible") {
        loadData();
        startPolling();
      } else {
        stopPolling();
      }
    };
    if (document.visibilityState === "visible") startPolling();
    document.addEventListener("visibilitychange", handleVisibility);
    return () => {
      stopPolling();
      document.removeEventListener("visibilitychange", handleVisibility);
    };
  }, [t]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    try {
      ws = api.getTelemetryWebSocket();
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.status) {
          setSensorStatus(data.status);
        }
      };
    } catch (e) {
      console.warn("WS error in dashboard", e);
    }
    return () => {
      if (ws) ws.close();
    };
  }, []);

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '50vh' }}>
        <div style={{ fontSize: '1.2rem', color: 'var(--text-secondary)' }}>{t("dashboard.loadingKpis")}</div>
      </div>
    );
  }

  if (loadError || !kpis || !charts) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '50vh' }}>
        <div style={{ fontSize: '1.2rem', color: 'var(--status-down, #c0392b)' }}>
          {loadError || t("dashboard.kpisUnavailable")}
        </div>
      </div>
    );
  }

  // Dynamic overrides based on live WebSocket telemetry
  let liveRunning = kpis.running_equipments;
  let liveAvailability = kpis.availability_percent;
  let liveOee = kpis.oee;

  if (sensorStatus) {
    const alertsCount = Object.values(sensorStatus).filter(s => s === "ALERT").length;
    if (alertsCount > 0) {
      liveRunning = Math.max(0, kpis.total_equipments - alertsCount - kpis.maintenance_equipments);
      liveAvailability = Math.max(50, Math.round((kpis.availability_percent - alertsCount * 7.2) * 10) / 10);
      liveOee = Math.max(40, Math.round((kpis.oee - alertsCount * 8.5) * 10) / 10);
    }
  }

  // Calculate OEE circular dash offset
  const oeeRadius = 60;
  const oeeCircumference = 2 * Math.PI * oeeRadius;
  const oeeOffset = oeeCircumference - (liveOee / 100) * oeeCircumference;

  return (
    <div className="analytics-dashboard">
      <header className="dashboard-hero">
        <div><span>{t("dashboard.hero.eyebrow")}</span><h2>{t("dashboard.hero.title")}</h2><p>{t("dashboard.hero.subtitle")}</p></div>
        <div className="dashboard-live"><i></i><div><strong>{t("dashboard.hero.liveData")}</strong><span>{t("dashboard.hero.autoRefresh")}</span></div></div>
      </header>
      {/* KPI Cards Grid */}
      <div className="kpi-grid">
        <div className="kpi-card kpi-cyan">
          <div className="kpi-content">
            <span className="kpi-label">{t("dashboard.kpi.activeMachines")}</span>
            <span className="kpi-value">{liveRunning} / {kpis.total_equipments}</span>
            <span className="kpi-trend trend-up">
              <Icons.Check size={12} /> {(liveRunning / kpis.total_equipments * 100).toFixed(0)}% {t("dashboard.kpi.ofFleet")}
            </span>
          </div>
          <div className="kpi-icon-box">
            <Icons.Equipment size={24} />
          </div>
        </div>

        <div className="kpi-card kpi-green">
          <div className="kpi-content">
            <span className="kpi-label">{t("dashboard.kpi.globalAvailability")}</span>
            <span className="kpi-value">{liveAvailability}%</span>
            <span className="kpi-trend trend-up">
              {t("dashboard.kpi.target")}
            </span>
          </div>
          <div className="kpi-icon-box" style={{ color: 'var(--status-running)' }}>
            <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          </div>
        </div>

        <div className="kpi-card kpi-amber">
          <div className="kpi-content">
            <span className="kpi-label">{t("dashboard.kpi.monthlyCost")}</span>
            <span className="kpi-value">{kpis.total_maintenance_cost.toLocaleString()} €</span>
            <span className="kpi-trend trend-down" style={{ color: 'var(--status-maintenance)' }}>
              {t("dashboard.kpi.budgetOk")}
            </span>
          </div>
          <div className="kpi-icon-box" style={{ color: 'var(--status-maintenance)' }}>
            <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
          </div>
        </div>

        <div className={`kpi-card ${kpis.low_stock_alerts_count > 0 ? "kpi-red" : "kpi-violet"}`}>
          <div className="kpi-content">
            <span className="kpi-label">{t("dashboard.kpi.partsInStock")}</span>
            <span className="kpi-value">{kpis.spare_parts_value.toLocaleString()} €</span>
            <span className="kpi-trend trend-down" style={{ color: kpis.low_stock_alerts_count > 0 ? 'var(--status-down)' : 'var(--status-running)' }}>
              <Icons.Warning size={12} /> {kpis.low_stock_alerts_count} {t("dashboard.kpi.lowStockAlerts")}
            </span>
          </div>
          <div className="kpi-icon-box">
            <Icons.Inventory size={24} />
          </div>
        </div>
      </div>

      {/* Main Charts & Analytics Grid */}
      <div className="charts-grid">
        {/* Left Side: Cost evolution & Breakdowns */}
        <div className="dashboard-chart-column dashboard-chart-main">
          
          <div className="chart-card dashboard-chart-card">
            <div className="chart-header">
              <span className="chart-title">{t("dashboard.chart.costEvolutionTitle")}</span>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{t("dashboard.chart.inEuros")}</span>
            </div>
            <div className="chart-content">
              {/* Custom SVG Cost Bar Chart */}
              <svg className="bar-chart-svg">
                {/* Horizontal Guide Lines */}
                <line x1="40" y1="40" x2="90%" y2="40" stroke="var(--border-color)" strokeWidth="1" />
                <line x1="40" y1="120" x2="90%" y2="120" stroke="var(--border-color)" strokeWidth="1" />
                <line x1="40" y1="200" x2="90%" y2="200" stroke="var(--border-color)" strokeWidth="1" />
                
                {/* Y-Axis Labels */}
                <text x="30" y="45" fill="var(--text-muted)" fontSize="10" textAnchor="end">5k</text>
                <text x="30" y="125" fill="var(--text-muted)" fontSize="10" textAnchor="end">3k</text>
                <text x="30" y="205" fill="var(--text-muted)" fontSize="10" textAnchor="end">1k</text>
                
                {/* Budget Limit Line (e.g. 5000) */}
                <line className="budget-line" x1="40" y1="40" x2="95%" y2="40" />
                <text x="94%" y="35" fill="var(--status-down)" fontSize="10" textAnchor="end" fontWeight="600">{t("dashboard.chart.budgetMax")}</text>

                {/* Bars */}
                {charts.cost_evolution.map((item: any, idx: number) => {
                  const x = 60 + idx * 80;
                  const maxVal = 6000;
                  const height = (item.cost / maxVal) * 180;
                  const y = 220 - height;
                  
                  return (
                    <g key={idx}>
                      <rect className="bar-rect" x={x} y={y} width="35" height={height} />
                      <text x={x + 17.5} y={y - 8} fill="var(--text-primary)" fontSize="10" textAnchor="middle" fontWeight="500">{item.cost}</text>
                      <text x={x + 17.5} y="235" fill="var(--text-secondary)" fontSize="11" textAnchor="middle">{item.month}</text>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>

          <div className="chart-card dashboard-chart-card">
            <div className="chart-header">
              <span className="chart-title">{t("dashboard.chart.breakdownsTitle")}</span>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{t("dashboard.chart.breakdownsSubtitle")}</span>
            </div>
            <div className="chart-content">
              {/* Custom SVG Line Chart */}
              <svg className="line-chart-svg">
                {/* Horizontal Guide Lines */}
                <line x1="40" y1="40" x2="90%" y2="40" stroke="var(--border-color)" strokeWidth="1" />
                <line x1="40" y1="120" x2="90%" y2="120" stroke="var(--border-color)" strokeWidth="1" />
                <line x1="40" y1="200" x2="90%" y2="200" stroke="var(--border-color)" strokeWidth="1" />
                
                {/* Y-Axis Labels */}
                <text x="30" y="45" fill="var(--text-muted)" fontSize="10" textAnchor="end">10</text>
                <text x="30" y="125" fill="var(--text-muted)" fontSize="10" textAnchor="end">5</text>
                <text x="30" y="205" fill="var(--text-muted)" fontSize="10" textAnchor="end">0</text>

                {/* Plot Line */}
                {(() => {
                  let pathPoints = "";
                  const maxVal = 10;
                  charts.breakdown_evolution.forEach((item: any, idx: number) => {
                    const x = 77 + idx * 80;
                    const y = 220 - (item.count / maxVal) * 180;
                    pathPoints += `${idx === 0 ? 'M' : 'L'} ${x} ${y} `;
                  });
                  return <path className="line-path" d={pathPoints} />;
                })()}

                {/* Plot Dots and Labels */}
                {charts.breakdown_evolution.map((item: any, idx: number) => {
                  const x = 77 + idx * 80;
                  const maxVal = 10;
                  const y = 220 - (item.count / maxVal) * 180;
                  return (
                    <g key={idx}>
                      <circle className="line-dot" cx={x} cy={y} r="5" />
                      <text x={x} y={y - 12} fill="var(--text-primary)" fontSize="11" textAnchor="middle" fontWeight="600">{item.count}</text>
                      <text x={x} y="235" fill="var(--text-secondary)" fontSize="11" textAnchor="middle">{item.month}</text>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>

        </div>

        {/* Right Side: OEE & Breakdown types */}
        <div className="dashboard-chart-column dashboard-chart-side">
          
          <div className="chart-card dashboard-chart-card oee-card">
            <div className="chart-header">
              <span className="chart-title">{t("dashboard.chart.oeeTitle")}</span>
            </div>
            <div className="chart-content">
              <div className="oee-gauge-container">
                <svg className="oee-svg" viewBox="0 0 140 140">
                  <circle className="oee-bg-circle" cx="70" cy="70" r={oeeRadius} />
                  <circle 
                    className="oee-fill-circle" 
                    cx="70" 
                    cy="70" 
                    r={oeeRadius} 
                    strokeDasharray={oeeCircumference}
                    strokeDashoffset={oeeOffset}
                  />
                  <text className="oee-value-text" x="70" y="72">{liveOee}%</text>
                  <text className="oee-label-text" x="70" y="92">{liveOee >= 85 ? t("dashboard.chart.oeeExcellent") : liveOee >= 70 ? t("dashboard.chart.oeeGood") : t("dashboard.chart.oeeAlert")}</text>
                </svg>
                <div style={{ marginTop: '16px', display: 'flex', flexDirection: 'column', gap: '8px', width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("dashboard.chart.availability")} :</span>
                    <span style={{ fontWeight: 600 }}>{liveAvailability}%</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("dashboard.chart.performance")} :</span>
                    <span style={{ fontWeight: 600 }}>90.2%</span>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                    <span style={{ color: 'var(--text-secondary)' }}>{t("dashboard.chart.quality")} :</span>
                    <span style={{ fontWeight: 600 }}>95.0%</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="chart-card dashboard-chart-card distribution-card">
            <div className="chart-header">
              <span className="chart-title">{t("dashboard.chart.interventionsByType")}</span>
            </div>
            <div className="chart-content">
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', justifyContent: 'center', height: '100%' }}>
                {charts.type_distribution.map((item: any, idx: number) => {
                  const total = charts.type_distribution.reduce((acc: number, cur: any) => acc + cur.value, 0);
                  const percent = total > 0 ? (item.value / total * 100).toFixed(0) : "0";
                  return (
                    <div key={idx} style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem' }}>
                        <span style={{ display: 'flex', alignItems: 'center', gap: '8px', fontWeight: 500 }}>
                          <span style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: item.color }} />
                          {item.name}
                        </span>
                        <span style={{ color: 'var(--text-secondary)' }}>{item.value} ({percent}%)</span>
                      </div>
                      <div style={{ width: '100%', height: '6px', borderRadius: '3px', backgroundColor: 'var(--bg-hover)', overflow: 'hidden' }}>
                        <div style={{ width: `${percent}%`, height: '100%', backgroundColor: item.color }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* MTBF / MTTR Indicators */}
          <div className="chart-card reliability-card">
            <div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>{t("dashboard.chart.mtbf")}</span>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.6rem', fontWeight: 700, margin: '8px 0', color: 'var(--primary-light)' }}>
                {kpis.mtbf_hours}h
              </div>
              <span style={{ fontSize: '0.7rem', color: 'var(--status-running)' }}>{t("dashboard.chart.mtbfTrend")}</span>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textTransform: 'uppercase', fontWeight: 600 }}>{t("dashboard.chart.mttr")}</span>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.6rem', fontWeight: 700, margin: '8px 0', color: 'var(--status-down)' }}>
                {kpis.mttr_hours}h
              </div>
              <span style={{ fontSize: '0.7rem', color: 'var(--status-running)' }}>{t("dashboard.chart.mttrTrend")}</span>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
