import React, { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { localizedValue, localeFor } from "../utils/status";
import { api } from "../services/api";
import { useTranslatedTexts } from "../hooks/useTranslatedText";

interface CalendarProps {
  onSelectWorkOrder: (id: number) => void;
  triggerRefresh: boolean;
  onRefreshTrigger: () => void;
}

export default function Calendar({ onSelectWorkOrder, triggerRefresh, onRefreshTrigger }: CalendarProps) {
  const { t, i18n } = useTranslation();
  const [workOrders, setWorkOrders] = useState<any[]>([]);
  const [equipments, setEquipments] = useState<any[]>([]);
  const [equipmentFilter, setEquipmentFilter] = useState("");
  const [calendarMode, setCalendarMode] = useState<"year" | "week">("year");
  const [calendarYear, setCalendarYear] = useState(new Date().getFullYear());
  const [draggedWoId, setDraggedWoId] = useState<number | null>(null);
  const [dragOverDayIdx, setDragOverDayIdx] = useState<number | null>(null);
  const [weekStart, setWeekStart] = useState(() => currentMonday());
  const [showPlanningModal, setShowPlanningModal] = useState(false);
  const [planningTab, setPlanningTab] = useState<"manual" | "excel">("manual");
  const [planningEquipmentId, setPlanningEquipmentId] = useState("");
  const [planningRows, setPlanningRows] = useState([{ weeks: "", code: "MPM", maintenance_type: "Preventif", label: "" }]);
  const [planningFile, setPlanningFile] = useState<File | null>(null);
  const [planningBusy, setPlanningBusy] = useState(false);
  const [planningMessage, setPlanningMessage] = useState("");

  const daysOfWeek = useMemo(() => Array.from({ length: 7 }, (_, index) => {
    const day = new Date(weekStart);
    day.setDate(weekStart.getDate() + index);
    return day;
  }), [weekStart]);
  const dayNames = t("calendar.days", { returnObjects: true }) as string[];

  async function loadData() {
    try {
      const [orders, machines] = await Promise.all([api.getWorkOrders(), api.getEquipmentOverview()]);
      setWorkOrders(orders);
      setEquipments(machines);
    } catch (error) {
      console.error("Impossible de charger le calendrier", error);
    }
  }

  useEffect(() => {
    loadData();
  }, [triggerRefresh]);

  const saveManualPlanning = async () => {
    if (!planningEquipmentId) return setPlanningMessage(t("calendar.messages.selectMachine"));
    const events = planningRows.flatMap((row) => row.weeks.split(/[,;\s]+/).filter(Boolean).map(Number)
      .filter((week) => Number.isInteger(week) && week >= 1 && week <= 53)
      .map((week) => ({ week, code: row.code, maintenance_type: row.maintenance_type, label: row.label || undefined })));
    if (!events.length) return setPlanningMessage(t("calendar.messages.addValidWeek"));
    setPlanningBusy(true);
    setPlanningMessage("");
    try {
      await api.saveAnnualPlanning(Number(planningEquipmentId), calendarYear, events);
      await loadData();
      setEquipmentFilter(planningEquipmentId);
      setPlanningMessage(t("calendar.messages.planningAdded", { count: events.length, year: calendarYear }));
    } catch (error) {
      setPlanningMessage((error as Error).message);
    } finally {
      setPlanningBusy(false);
    }
  };

  const importPlanning = async () => {
    if (!planningEquipmentId) return setPlanningMessage(t("calendar.messages.selectMachineFirst"));
    if (!planningFile) return setPlanningMessage(t("calendar.messages.selectExcelFile"));
    setPlanningBusy(true);
    setPlanningMessage("");
    try {
      const result = await api.importAnnualPlanning(Number(planningEquipmentId), planningFile);
      await loadData();
      setEquipmentFilter(planningEquipmentId);
      setPlanningMessage(result.output || t("calendar.messages.importSuccess"));
    } catch (error) {
      setPlanningMessage((error as Error).message);
    } finally {
      setPlanningBusy(false);
    }
  };

  const moveWeek = (offset: number) => {
    const next = new Date(weekStart);
    next.setDate(next.getDate() + offset * 7);
    setWeekStart(next);
  };

  const openWeek = (week: number) => {
    setWeekStart(getISOWeekMonday(calendarYear, week));
    setCalendarMode("week");
  };

  const handleDrop = async (event: React.DragEvent, targetDayIndex: number) => {
    event.preventDefault();
    setDragOverDayIdx(null);
    const workOrderId = Number(event.dataTransfer.getData("text/plain") || draggedWoId);
    if (!workOrderId) return;
    const draggedOrder = workOrders.find((order) => order.id === workOrderId);
    const originalTime = draggedOrder ? new Date(draggedOrder.scheduled_date) : null;
    const date = new Date(daysOfWeek[targetDayIndex]);
    if (originalTime && !isNaN(originalTime.getTime())) {
      date.setHours(originalTime.getHours(), originalTime.getMinutes(), 0, 0);
    } else {
      date.setHours(9, 0, 0, 0);
    }
    try {
      await api.updateWorkOrder(workOrderId, { scheduled_date: date.toISOString() });
      onRefreshTrigger();
    } catch (error) {
      alert(t("calendar.errors.moveError", { message: (error as Error).message }));
    } finally {
      setDraggedWoId(null);
    }
  };

  const workOrdersForDay = (day: Date) => workOrders.filter((order) => {
    const date = new Date(order.scheduled_date);
    return (!equipmentFilter || String(order.equipment_id) === equipmentFilter)
      && date.toDateString() === day.toDateString()
      && order.status !== "Terminée" && order.status !== "Annulée";
  });

  const annualEvents = React.useMemo(() => {
    return equipments.flatMap((machine) =>
      (machine.maintenance_plans || []).flatMap((plan: any) =>
        (plan.annual_events || []).map((event: any) => ({ ...event, machine }))
      )
    );
  }, [equipments]);

  const eventsByWeek = React.useMemo(() => {
    const groups: { [key: number]: any[] } = {};
    for (const event of annualEvents) {
      if (!equipmentFilter || String(event.machine.id) === equipmentFilter) {
        const weekNum = Number(event.week);
        if (!groups[weekNum]) groups[weekNum] = [];
        groups[weekNum].push(event);
      }
    }
    return groups;
  }, [annualEvents, equipmentFilter]);

  const eventsForWeek = (week: number) => eventsByWeek[week] || [];
  const translated = useTranslatedTexts(daysOfWeek.flatMap((day) => workOrdersForDay(day).map((order) => order.title)));
  const tr = (text?: string | null) => (text ? translated[text] || text : "");
  const machinesPlanned = new Set(annualEvents.map((event: any) => event.machine.id)).size;
  const busiestWeek = Object.entries(eventsByWeek).reduce((best, [week, events]) => events.length > best.count ? { week: Number(week), count: events.length } : best, { week: 0, count: 0 });
  const currentWeekNumber = getISOWeekNumber(new Date());

  return <div className="calendar-card">
    <header className="planning-hero">
      <div><span>{t("calendar.eyebrow")}</span><h2>{t("calendar.title")}</h2><p>{t("calendar.description")}</p></div>
      <button className="btn btn-primary" onClick={() => { setShowPlanningModal(true); setPlanningMessage(""); }}>{t("calendar.addPlanningButton")}</button>
    </header>

    <div className="planning-kpis">
      <div><i className="cyan">Σ</i><span>{t("calendar.kpi.totalMaintenances")}</span><strong>{annualEvents.length}</strong></div>
      <div><i className="green">M</i><span>{t("calendar.kpi.plannedMachines")}</span><strong>{machinesPlanned}</strong></div>
      <div><i className="amber">↑</i><span>{t("calendar.kpi.busiestWeek")}</span><strong>{busiestWeek.week ? `S${String(busiestWeek.week).padStart(2, "0")} · ${busiestWeek.count}` : "—"}</strong></div>
      <div><i className="violet">◷</i><span>{t("calendar.kpi.currentWeek")}</span><strong>S{String(currentWeekNumber).padStart(2, "0")}</strong></div>
    </div>

    <div className="planning-toolbar">
      <div className="planning-toolbar-label"><strong>{calendarMode === "year" ? t("calendar.yearView", { year: calendarYear }) : t("calendar.weekView")}</strong><span>{equipmentFilter ? t("calendar.filteredByMachine") : t("calendar.allMachines")}</span></div>
      <div className="calendar-controls">
        {/* Machine select filter */}
        <div className="calendar-filter-wrapper" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="filter-icon">
              <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>
            </svg>
            <select className="calendar-select-filter" aria-label={t("calendar.filterByMachineAria")} value={equipmentFilter} onChange={(event) => setEquipmentFilter(event.target.value)}>
              <option value="">{t("calendar.allMachines")}</option>
              {equipments.map((machine) => <option key={machine.id} value={machine.id}>{machine.name} ({machine.equipment_id})</option>)}
            </select>
          </div>
          {equipmentFilter && (
            <button
              className="btn btn-secondary"
              style={{ padding: '6px 12px', fontSize: '0.75rem', height: '36px', whiteSpace: 'nowrap' }}
              onClick={() => setEquipmentFilter("")}
            >
              {t("calendar.showAll")}
            </button>
          )}
        </div>

        {/* View mode segmented toggles */}
        <div className="btn-group">
          <button className={`btn-group-item ${calendarMode === "year" ? "active" : ""}`} onClick={() => setCalendarMode("year")}>{t("calendar.yearToggle")}</button>
          <button className={`btn-group-item ${calendarMode === "week" ? "active" : ""}`} onClick={() => setCalendarMode("week")}>{t("calendar.weekToggle")}</button>
        </div>

        {/* Calendar pagination */}
        <div className="calendar-navigator">
          {calendarMode === "year" ? <>
            <button className="nav-arrow-btn" title={t("calendar.prevYear")} onClick={() => setCalendarYear((year) => year - 1)}>
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="15 18 9 12 15 6"/></svg>
            </button>
            <span className="nav-current-label">{calendarYear}</span>
            <button className="nav-arrow-btn" title={t("calendar.nextYear")} onClick={() => setCalendarYear((year) => year + 1)}>
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="9 18 15 12 9 6"/></svg>
            </button>
          </> : <>
            <button className="nav-arrow-btn" title={t("calendar.prevWeek")} onClick={() => moveWeek(-1)}>
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="15 18 9 12 15 6"/></svg>
            </button>
            <button className="nav-today-btn" onClick={() => setWeekStart(currentMonday())}>{t("calendar.today")}</button>
            <button className="nav-arrow-btn" title={t("calendar.nextWeek")} onClick={() => moveWeek(1)}>
              <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><polyline points="9 18 15 12 9 6"/></svg>
            </button>
            <span className="nav-range-label">{formatDateRange(daysOfWeek[0], daysOfWeek[6])}</span>
          </>}
        </div>
      </div>
    </div>

    {calendarMode === "year" ? <div className="annual-calendar-grid">
      {Array.from({ length: getISOWeeksInYear(calendarYear) }, (_, index) => index + 1).map((week) => {
        const events = eventsForWeek(week);
        const monday = getISOWeekMonday(calendarYear, week);
        const isCurrent = getISOWeekNumber(new Date()) === week && new Date().getFullYear() === calendarYear;
        const loadClass = events.length >= 15 ? "load-high" : events.length >= 8 ? "load-medium" : "load-light";
        return <button key={week} className={`annual-week-card ${events.length ? "has-events" : ""} ${loadClass} ${isCurrent ? "current" : ""}`} onClick={() => openWeek(week)}>
          <div className="week-card-number"><span>{t("calendar.weekLabel")}</span><strong>{String(week).padStart(2, "0")}</strong></div>
          <small>{t("calendar.sinceDate", { date: monday.toLocaleDateString(localeFor(i18n.language), { day: "2-digit", month: "short" }) })}</small>
          <em>{events.length ? t("calendar.maintenanceCount", { count: events.length }) : t("calendar.free")}</em>
          <div className="week-card-tags">{events.slice(0, 3).map((event: any, index: number) => <i key={`${event.machine.id}-${event.code}-${index}`} title={`${event.machine.name}: ${event.label}`}>{event.code}</i>)}</div>
        </button>;
      })}
    </div> : <div className="calendar-grid">
      {daysOfWeek.map((day, index) => {
        const orders = workOrdersForDay(day);
        const isToday = day.toDateString() === new Date().toDateString();
        return <div key={day.toISOString()} className={`calendar-col ${isToday ? "today" : ""} ${dragOverDayIdx === index ? "drag-over" : ""}`} onDragOver={(event) => { event.preventDefault(); setDragOverDayIdx(index); }} onDragLeave={() => setDragOverDayIdx(null)} onDrop={(event) => handleDrop(event, index)}>
          <div className="calendar-day-header">
            <div>
              <span className="calendar-day-name">{dayNames[index]} {isToday && t("calendar.todaySuffix")}</span>
              <span className="calendar-day-date">{day.getDate()} {day.toLocaleString(localeFor(i18n.language), { month: "short" })}</span>
            </div>
            <span className="calendar-day-count">{orders.length}</span>
          </div>
          <div className="calendar-day-body">{orders.length ? orders.map((order) => <div key={order.id} draggable onDragStart={(event) => { setDraggedWoId(order.id); event.dataTransfer.setData("text/plain", String(order.id)); }} onClick={() => onSelectWorkOrder(order.id)} className={`wo-card-mini prio-${order.priority}`}>
            <div className="wo-mini-title">{tr(order.title)}</div><div className="wo-mini-meta"><span className="wo-mini-tech">👤 {order.assigned_tech?.full_name?.split(" ")[0] || t("calendar.unassigned")}</span><span className="wo-mini-tag">{localizedValue(t, order.type)}</span></div>
          </div>) : <span className="calendar-empty">{t("calendar.noTasks")}</span>}</div>
        </div>;
      })}
    </div>}

    {showPlanningModal && <div className="modal-overlay" onMouseDown={() => setShowPlanningModal(false)}>
      <div className="modal-content planning-modal" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-header">
          <div><h3>{t("calendar.modal.title")}</h3><small>{t("calendar.modal.subtitle")}</small></div>
          <button className="nav-arrow-btn" aria-label={t("calendar.modal.close")} onClick={() => setShowPlanningModal(false)}>×</button>
        </div>
        <div className="modal-body">
          <div className="btn-group planning-tabs">
            <button className={`btn-group-item ${planningTab === "manual" ? "active" : ""}`} onClick={() => { setPlanningTab("manual"); setPlanningMessage(""); }}>{t("calendar.modal.manualTab")}</button>
            <button className={`btn-group-item ${planningTab === "excel" ? "active" : ""}`} onClick={() => { setPlanningTab("excel"); setPlanningMessage(""); }}>{t("calendar.modal.excelTab")}</button>
          </div>

          {planningTab === "manual" ? <>
            <label className="planning-field">{t("calendar.modal.machineLabel")}
              <select value={planningEquipmentId} onChange={(event) => setPlanningEquipmentId(event.target.value)}>
                <option value="">{t("calendar.modal.selectMachinePlaceholder")}</option>
                {equipments.map((machine) => <option key={machine.id} value={machine.id}>{machine.equipment_id} — {machine.name}</option>)}
              </select>
            </label>
            <div className="planning-year-note">{t("calendar.modal.recurringNote", { year: calendarYear })}</div>
            {planningRows.map((row, index) => <div className="planning-row" key={index}>
              <label>{t("calendar.modal.weeksLabel")}<input placeholder={t("calendar.modal.weeksPlaceholder")} value={row.weeks} onChange={(event) => setPlanningRows((rows) => rows.map((item, i) => i === index ? { ...item, weeks: event.target.value } : item))} /></label>
              <label>{t("calendar.modal.codeLabel")}<input placeholder="MPM" value={row.code} onChange={(event) => setPlanningRows((rows) => rows.map((item, i) => i === index ? { ...item, code: event.target.value.toUpperCase() } : item))} /></label>
              <label>{t("calendar.modal.typeLabel")}<select value={row.maintenance_type} onChange={(event) => setPlanningRows((rows) => rows.map((item, i) => i === index ? { ...item, maintenance_type: event.target.value } : item))}><option>Preventif</option><option>Predictif</option></select></label>
              <label>{t("calendar.modal.descriptionLabel")}<input placeholder={t("calendar.modal.descriptionPlaceholder")} value={row.label} onChange={(event) => setPlanningRows((rows) => rows.map((item, i) => i === index ? { ...item, label: event.target.value } : item))} /></label>
              {planningRows.length > 1 && <button className="planning-remove" onClick={() => setPlanningRows((rows) => rows.filter((_, i) => i !== index))}>×</button>}
            </div>)}
            <button className="btn btn-secondary" onClick={() => setPlanningRows((rows) => [...rows, { weeks: "", code: "MPM", maintenance_type: "Preventif", label: "" }])}>{t("calendar.modal.addMaintenanceType")}</button>
          </> : <div className="planning-upload">
            <strong>{t("calendar.modal.uploadTitle")}</strong>
            <label className="planning-field">{t("calendar.modal.machineConcernedLabel")}
              <select value={planningEquipmentId} onChange={(event) => setPlanningEquipmentId(event.target.value)}>
                <option value="">{t("calendar.modal.selectMachineBeforeFile")}</option>
                {equipments.map((machine) => <option key={machine.id} value={machine.id}>{machine.equipment_id} — {machine.name}</option>)}
              </select>
            </label>
            <p>{t("calendar.modal.uploadNote")}</p>
            <input type="file" accept=".xlsx,.xlsm" onChange={(event) => setPlanningFile(event.target.files?.[0] || null)} />
            {planningFile && <small>{t("calendar.modal.fileSelected", { filename: planningFile.name })}</small>}
          </div>}
          {planningMessage && <div className="planning-message">{planningMessage}</div>}
        </div>
        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={() => setShowPlanningModal(false)}>{t("calendar.modal.close")}</button>
          <button className="btn btn-primary" disabled={planningBusy} onClick={planningTab === "manual" ? saveManualPlanning : importPlanning}>{planningBusy ? t("calendar.modal.processing") : planningTab === "manual" ? t("calendar.modal.savePlanning") : t("calendar.modal.importFile")}</button>
        </div>
      </div>
    </div>}
  </div>;
}

function currentMonday() {
  const today = new Date();
  const monday = new Date(today);
  monday.setDate(today.getDate() - (today.getDay() || 7) + 1);
  monday.setHours(0, 0, 0, 0);
  return monday;
}

function getISOWeekMonday(year: number, week: number) {
  const fourthJanuary = new Date(year, 0, 4);
  const day = fourthJanuary.getDay() || 7;
  const monday = new Date(fourthJanuary);
  monday.setDate(fourthJanuary.getDate() - day + 1 + (week - 1) * 7);
  monday.setHours(0, 0, 0, 0);
  return monday;
}

function getISOWeekNumber(date: Date) {
  const utc = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  const day = utc.getUTCDay() || 7;
  utc.setUTCDate(utc.getUTCDate() + 4 - day);
  const start = new Date(Date.UTC(utc.getUTCFullYear(), 0, 1));
  return Math.ceil((((utc.getTime() - start.getTime()) / 86400000) + 1) / 7);
}

function getISOWeeksInYear(year: number) { return getISOWeekNumber(new Date(year, 11, 28)); }

function formatDateRange(start: Date, end: Date) {
  return `${start.toLocaleDateString("fr-FR", { day: "numeric", month: "short" })} – ${end.toLocaleDateString("fr-FR", { day: "numeric", month: "short", year: "numeric" })}`;
}
