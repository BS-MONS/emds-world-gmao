import React, { useState, useEffect, useRef, useMemo } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";
import { statusToClass, priorityToClass, localizedValue, localeFor } from "../utils/status";
import { useCurrentUserRole } from "../hooks/useCurrentUserRole";
import { useTranslatedTexts } from "../hooks/useTranslatedText";

interface MaintenanceProps {
  selectedWorkOrderId?: number;
  clearSelectedWorkOrder: () => void;
  onRefreshTrigger: () => void;
}

function defaultScheduledDate() {
  const next = new Date();
  next.setMinutes(0, 0, 0);
  next.setHours(next.getHours() + 1);
  return next.toISOString().slice(0, 16);
}

export default function Maintenance({ selectedWorkOrderId, clearSelectedWorkOrder, onRefreshTrigger }: MaintenanceProps) {
  const { t, i18n } = useTranslation();
  const [workOrders, setWorkOrders] = useState<any[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [selectedWo, setSelectedWo] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"list" | "details" | "create">("list");
  const [statusFilter, setStatusFilter] = useState("");
  const [importanceFilter, setImportanceFilter] = useState<"important" | "all">("important");
  const [displayLimit, setDisplayLimit] = useState(80);
  const [search, setSearch] = useState("");
  const [workOrderView, setWorkOrderView] = useState<"cards" | "list">(() => localStorage.getItem("gmao_work_order_view") === "list" ? "list" : "cards");
  const activeRole = useCurrentUserRole();
  const [equipments, setEquipments] = useState<any[]>([]);
  
  // Closing Form state
  const [closingDuration, setClosingDuration] = useState("2.5");
  const [closingComment, setClosingComment] = useState("");
  const [closingTechnicianName, setClosingTechnicianName] = useState("");
  const [closingStartTime, setClosingStartTime] = useState("");
  const [closingEndTime, setClosingEndTime] = useState("");
  const [isClosingModalOpen, setIsClosingModalOpen] = useState(false);
  const [closeFeedback, setCloseFeedback] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasSignature, setHasSignature] = useState(false);
  const [closingPhoto, setClosingPhoto] = useState<File | null>(null);
  const [closingPhotoPreview, setClosingPhotoPreview] = useState<string | null>(null);

  // Create WO form
  const [newWoForm, setNewWoForm] = useState({
    title: "",
    description: "",
    type: "Corrective",
    priority: "Moyenne",
    scheduled_date: defaultScheduledDate(),
    estimated_duration: "2.0",
    equipment_id: 1,
    assigned_tech_id: 3,
    checklist_templates: "Vérification visuelle\nMesure température\nTest redémarrage"
  });

  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  function localDateTimeValue(date: Date) {
    const offset = date.getTimezoneOffset() * 60_000;
    return new Date(date.getTime() - offset).toISOString().slice(0, 16);
  }

  function openClosingModal() {
    const end = new Date();
    const start = new Date(end.getTime() - 2.5 * 60 * 60 * 1000);
    const currentUser = api.getCurrentUser();
    setClosingTechnicianName(currentUser?.full_name || selectedWo?.assigned_tech?.full_name || "");
    setClosingStartTime(localDateTimeValue(start));
    setClosingEndTime(localDateTimeValue(end));
    setClosingDuration("2.50");
    setHasSignature(false);
    setClosingPhoto(null);
    setClosingPhotoPreview(null);
    setIsClosingModalOpen(true);
  }

  function handleClosingPhotoChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0] || null;
    setClosingPhoto(file);
    setClosingPhotoPreview(file ? URL.createObjectURL(file) : null);
  }

  useEffect(() => {
    if (!closingStartTime || !closingEndTime) return;
    const milliseconds = new Date(closingEndTime).getTime() - new Date(closingStartTime).getTime();
    setClosingDuration(milliseconds >= 0 ? (milliseconds / 3_600_000).toFixed(2) : "");
  }, [closingStartTime, closingEndTime]);

  const loadData = async () => {
    try {
      const data = await api.getWorkOrders();
      setWorkOrders(data);
      setLoadError(null);
    } catch (e) {
      console.error(e);
      setLoadError(t("maintenance.loadError"));
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Load equipments for creation drop down
  useEffect(() => {
    async function loadEquipments() {
      const data = await api.getEquipments();
      setEquipments(data);
    }
    loadEquipments();
  }, []);

  // Handle selectedWorkOrderId from calendar click
  useEffect(() => {
    if (selectedWorkOrderId) {
      const fetchAndSelect = async () => {
        try {
          const wo = await api.getWorkOrderById(selectedWorkOrderId);
          const readyWo = wo.checklist_items?.length ? wo : await api.initializeWorkOrderChecklist(wo.id);
          setSelectedWo(readyWo);
          setActiveTab("details");
        } catch {
          alert(t("maintenance.detail.notFoundAlert"));
        } finally {
          clearSelectedWorkOrder();
        }
      };
      fetchAndSelect();
    }
  }, [selectedWorkOrderId, clearSelectedWorkOrder, t]);

  // Canvas drawing logic for digital signature (mouse & touch)
  function pointerPosition(canvas: HTMLCanvasElement, e: React.MouseEvent | React.TouchEvent) {
    const rect = canvas.getBoundingClientRect();
    const point = "touches" in e ? e.touches[0] : e;
    return { x: point.clientX - rect.left, y: point.clientY - rect.top };
  }

  const startDrawing = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    if ("touches" in e) e.preventDefault();

    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 3;
    ctx.lineCap = "round";
    ctx.beginPath();

    const { x, y } = pointerPosition(canvas, e);
    ctx.moveTo(x, y);
    setIsDrawing(true);
  };

  const visibleWorkOrders = useMemo(() => workOrders.filter((order) => {
    const matchesStatus = !statusFilter || order.status === statusFilter;
    const matchesSearch = [order.title, order.type, order.priority, order.equipment?.name, order.equipment?.equipment_id, order.assigned_tech?.full_name]
      .some((value) => String(value || "").toLowerCase().includes(search.toLowerCase()));
    const isImportant = ["Critique", "Haute"].includes(order.priority) || order.status === "En cours" || order.status === "En attente de pièces";
    return matchesStatus && matchesSearch && (importanceFilter === "all" || (isImportant && order.status !== "Terminée"));
  }).sort((a, b) => {
    const score = (order: any) => ({ Critique: 4, Haute: 3, Moyenne: 2, Basse: 1 }[order.priority as "Critique" | "Haute" | "Moyenne" | "Basse"] || 0) + (order.status === "En cours" ? 5 : 0);
    return score(b) - score(a) || new Date(a.scheduled_date).getTime() - new Date(b.scheduled_date).getTime();
  }), [workOrders, statusFilter, search, importanceFilter]);
  const displayedWorkOrders = useMemo(() => visibleWorkOrders.slice(0, displayLimit), [visibleWorkOrders, displayLimit]);

  const translationInputs = useMemo(() => [
    ...displayedWorkOrders.map((order) => order.title),
    selectedWo?.title,
    selectedWo?.description,
    ...(selectedWo?.checklist_items || []).map((item: any) => item.description),
  ], [displayedWorkOrders, selectedWo]);
  const translated = useTranslatedTexts(translationInputs);
  const tr = (text?: string | null) => (text ? translated[text] || text : "");

  function changeImportanceFilter(value: "important" | "all") {
    setImportanceFilter(value);
    setDisplayLimit(80);
  }

  function changeWorkOrderView(view: "cards" | "list") {
    setWorkOrderView(view);
    localStorage.setItem("gmao_work_order_view", view);
  }

  const openWorkOrder = async (order: any) => {
    try {
      const details = await api.getWorkOrderById(order.id);
      setSelectedWo(details.checklist_items?.length ? details : await api.initializeWorkOrderChecklist(details.id));
      setActiveTab("details");
    } catch (error) {
      alert((error as Error).message);
    }
  };
  const plannedCount = workOrders.filter((order) => order.status === "Planifiée").length;
  const activeCount = workOrders.filter((order) => order.status === "En cours").length;
  const criticalCount = workOrders.filter((order) => order.priority === "Critique" && order.status !== "Terminée").length;
  const unassignedCount = workOrders.filter((order) => !order.assigned_tech && order.status !== "Terminée").length;

  const draw = (e: React.MouseEvent<HTMLCanvasElement> | React.TouchEvent<HTMLCanvasElement>) => {
    if (!isDrawing) return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    if ("touches" in e) e.preventDefault();

    const { x, y } = pointerPosition(canvas, e);
    ctx.lineTo(x, y);
    ctx.stroke();
    setHasSignature(true);
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearCanvas = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    setHasSignature(false);
  };

  // Checklist updates
  const handleCheckChange = async (itemId: number, checked: boolean, extraData = {}) => {
    try {
      await api.updateChecklistItem(itemId, checked, extraData);
      // Reload current details
      const updatedWo = await api.getWorkOrderById(selectedWo.id);
      setSelectedWo(updatedWo);
    } catch (e) {
      alert(t("maintenance.detail.saveErrorAlert", { message: (e as Error).message }));
    }
  };

  // Close order submission
  const handleClotureSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const canvas = canvasRef.current;
    if (!canvas) return;
    if (!hasSignature) {
      setCloseFeedback({ type: "error", message: t("maintenance.closing.signatureRequiredAlert") });
      return;
    }
    if (!closingTechnicianName.trim()) {
      setCloseFeedback({ type: "error", message: t("maintenance.closing.technicianRequiredAlert") });
      return;
    }
    if (!closingStartTime || !closingEndTime || !closingDuration) {
      setCloseFeedback({ type: "error", message: t("maintenance.closing.timeRangeInvalidAlert") });
      return;
    }

    // Convert signature pad to base64 image string
    const signatureBase64 = canvas.toDataURL();
    
    try {
      await api.closeWorkOrderWithSignature(
        selectedWo.id,
        Number(closingDuration),
        signatureBase64,
        closingComment,
        closingTechnicianName.trim(),
        closingStartTime,
        closingEndTime,
        closingPhoto
      );

      setCloseFeedback({ type: "success", message: t("maintenance.closing.successAlert") });
      window.setTimeout(() => setCloseFeedback(null), 6000);
      setIsClosingModalOpen(false);
      setClosingComment("");
      setClosingPhoto(null);
      setClosingPhotoPreview(null);
      
      // Return to list and reload
      setActiveTab("list");
      loadData();
      onRefreshTrigger(); // trigger calendar & dashboard updates
    } catch (err) {
      setCloseFeedback({ type: "error", message: t("maintenance.closing.closeErrorAlert", { message: (err as Error).message }) });
    }
  };

  async function downloadBlankWorkOrderChecklist() {
    if (!selectedWo) return;
    try {
      await api.downloadReport(
        `/reports/work-orders/${selectedWo.id}/blank-checklist.pdf`,
        `checklist_vide_intervention_${selectedWo.id}.pdf`,
      );
    } catch (error) {
      alert((error as Error).message);
    }
  }

  // Create WO submission
  const handleCreateWoSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const templates = newWoForm.checklist_templates.split('\n').filter(x => x.trim()).map(x => {
        let type = "checkbox";
        if (x.toLowerCase().includes("temp") || x.toLowerCase().includes("pression") || x.toLowerCase().includes("mesure")) {
          type = "number";
        }
        return {
          description: x.trim(),
          checked: false,
          type: type
        };
      });

      // Add a signature item automatically to the end
      templates.push({
        description: "Signature de conformité",
        checked: false,
        type: "signature"
      });

      await api.createWorkOrder({
        ...newWoForm,
        scheduled_date: new Date(newWoForm.scheduled_date).toISOString(),
        estimated_duration: Number(newWoForm.estimated_duration),
        checklist_items: templates
      });

      alert(t("maintenance.create.successAlert"));
      setNewWoForm({
        title: "",
        description: "",
        type: "Corrective",
        priority: "Moyenne",
        scheduled_date: defaultScheduledDate(),
        estimated_duration: "2.0",
        equipment_id: 1,
        assigned_tech_id: 3,
        checklist_templates: "Vérification visuelle\nMesure température\nTest redémarrage"
      });
      setActiveTab("list");
      loadData();
      onRefreshTrigger();
    } catch (err) {
      alert((err as Error).message);
    }
  };

  return (
    <div className="maintenance-page">
      {closeFeedback && (
        <div className={`maintenance-feedback ${closeFeedback.type}`} role="status" aria-live="polite">
          <span>{closeFeedback.type === "success" ? "✓" : "!"}</span>
          <p>{closeFeedback.message}</p>
          <button type="button" onClick={() => setCloseFeedback(null)} aria-label={t("common.close", { defaultValue: "Close" })}>×</button>
        </div>
      )}
      {/* Navigation Headers */}
      {activeTab !== "list" && <div className="maintenance-backbar"><button className="btn btn-secondary" onClick={() => setActiveTab("list")}>{t("maintenance.backToList")}</button></div>}

      {loadError && <div className="data-load-error" role="alert">{loadError}</div>}

      {activeTab === "list" && (
        <>
          <header className="maintenance-hero"><div><span>{t("maintenance.hero.eyebrow")}</span><h2>{t("maintenance.hero.title")}</h2><p>{t("maintenance.hero.subtitle")}</p></div>{activeRole !== "Technicien" && <button className="btn btn-primary" onClick={() => setActiveTab("create")}><Icons.Plus /> {t("maintenance.hero.createButton")}</button>}</header>
          <div className="maintenance-kpis"><div><i className="cyan"><Icons.Maintenance /></i><span>{t("maintenance.kpis.planned")}</span><strong>{plannedCount}</strong></div><div><i className="green"><Icons.Equipment /></i><span>{t("maintenance.kpis.active")}</span><strong>{activeCount}</strong></div><div><i className="red"><Icons.Warning /></i><span>{t("maintenance.kpis.critical")}</span><strong>{criticalCount}</strong></div><div><i className="violet"><Icons.AuditLogs /></i><span>{t("maintenance.kpis.unassigned")}</span><strong>{unassignedCount}</strong></div></div>
          <div className="maintenance-directory-head"><div><h3>{importanceFilter === "important" ? t("maintenance.list.titlePriority") : t("maintenance.list.titleAll")}</h3><span>{t("maintenance.list.countDisplayed", { count: visibleWorkOrders.length, shown: Math.min(displayLimit, visibleWorkOrders.length) })}</span></div><div className="maintenance-filters"><div><Icons.Search size={17} /><input placeholder={t("maintenance.filters.searchPlaceholder")} value={search} onChange={(event) => { setSearch(event.target.value); setDisplayLimit(80); }} /></div><select className="importance-filter" value={importanceFilter} onChange={(event) => changeImportanceFilter(event.target.value as "important" | "all")}><option value="important">{t("maintenance.filters.importantOnly")}</option><option value="all">{t("maintenance.filters.allWithCount", { count: workOrders.length })}</option></select><select value={statusFilter} onChange={(event) => { setStatusFilter(event.target.value); setDisplayLimit(80); }}><option value="">{t("maintenance.filters.allStatuses")}</option><option value="Planifiée">{t("maintenance.filters.statusPlanned")}</option><option value="En cours">{t("maintenance.filters.statusInProgress")}</option><option value="En attente de pièces">{t("maintenance.filters.statusWaitingParts")}</option><option value="Terminée">{t("maintenance.filters.statusDone")}</option></select><div className="view-switcher" aria-label={t("maintenance.filters.viewModeLabel")}><button className={workOrderView === "cards" ? "active" : ""} onClick={() => changeWorkOrderView("cards")} title={t("maintenance.filters.viewCardsTitle")}>▦ {t("maintenance.filters.viewCardsLabel")}</button><button className={workOrderView === "list" ? "active" : ""} onClick={() => changeWorkOrderView("list")} title={t("maintenance.filters.viewListTitle")}>☷ {t("maintenance.filters.viewListLabel")}</button></div></div></div>
          {workOrderView === "cards" && <div className="work-order-grid">{displayedWorkOrders.map((order) => {
            const priorityClass = priorityToClass(order.priority);
            return <article className={`work-order-card priority-${priorityClass}`} key={order.id} onClick={() => openWorkOrder(order)}>
              <div className="work-order-head"><span>{t("maintenance.card.orderId", { id: order.id })}</span><span className={`eq-status-badge status-badge-${statusToClass(order.status)}`}>{localizedValue(t, order.status)}</span></div>
              <h3>{tr(order.title)}</h3><p><Icons.Equipment size={14} /> {order.equipment?.name || t("maintenance.card.noEquipment")} <small>{order.equipment?.equipment_id}</small></p>
              <div className="work-order-meta"><div><span>{t("maintenance.card.typeLabel")}</span><strong>{localizedValue(t, order.type)}</strong></div><div><span>{t("maintenance.card.priorityLabel")}</span><strong className={priorityClass}>{localizedValue(t, order.priority)}</strong></div><div><span>{t("maintenance.card.scheduledDateLabel")}</span><strong>{new Date(order.scheduled_date).toLocaleString(localeFor(i18n.language), { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}</strong></div></div>
              <div className="work-order-foot"><div className="work-order-tech"><i>{String(order.assigned_tech?.full_name || "?").slice(0, 1)}</i><span>{order.assigned_tech?.full_name || t("maintenance.common.unassigned")}</span></div><button>{t("maintenance.card.inspect")} →</button></div>
            </article>;
          })}</div>}
          {workOrderView === "list" && <div className="work-order-list-view">
            <div className="work-order-list-head"><span>{t("maintenance.list.colIntervention")}</span><span>{t("maintenance.list.colMachine")}</span><span>{t("maintenance.list.colType")}</span><span>{t("maintenance.list.colPriority")}</span><span>{t("maintenance.list.colScheduledDate")}</span><span>{t("maintenance.list.colTechnician")}</span><span>{t("maintenance.list.colStatus")}</span><span></span></div>
            {displayedWorkOrders.map((order) => {
              const priorityClass = priorityToClass(order.priority);
              return <button className={`work-order-list-row priority-${priorityClass}`} key={order.id} onClick={() => openWorkOrder(order)}><span><b>{t("maintenance.card.orderId", { id: order.id })}</b><strong>{tr(order.title)}</strong></span><span>{order.equipment?.name || t("maintenance.common.notProvided")}<small>{order.equipment?.equipment_id}</small></span><span>{localizedValue(t, order.type)}</span><span className={priorityClass}>{localizedValue(t, order.priority)}</span><span>{new Date(order.scheduled_date).toLocaleString(localeFor(i18n.language), { day:"2-digit", month:"short", hour:"2-digit", minute:"2-digit" })}</span><span>{order.assigned_tech?.full_name || t("maintenance.common.unassigned")}</span><span><i className={`eq-status-badge status-badge-${statusToClass(order.status)}`}>{localizedValue(t, order.status)}</i></span><span>→</span></button>;
            })}
          </div>}
          {displayedWorkOrders.length < visibleWorkOrders.length && <div className="work-order-load-more"><span>{t("maintenance.list.remaining", { count: visibleWorkOrders.length - displayedWorkOrders.length })}</span><button className="btn btn-secondary" onClick={() => setDisplayLimit((limit) => limit + 80)}>{t("maintenance.list.loadMore80")}</button><button className="btn btn-primary" onClick={() => setDisplayLimit(visibleWorkOrders.length)}>{t("maintenance.list.showAll")}</button></div>}
          {!visibleWorkOrders.length && <div className="supplier-empty">{t("maintenance.list.emptyState")}</div>}
        </>
      )}

      {/* Details / Checklist Execution Tab */}
      {activeTab === "details" && selectedWo && (
        <div className="chart-card" style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '32px' }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <div>
                <span className="role-sim-label">{t("maintenance.detail.orderHeading", { id: selectedWo.id, type: localizedValue(t, selectedWo.type) })}</span>
                <h2 style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginTop: '4px' }}>{tr(selectedWo.title)}</h2>
              </div>
              <span className={`eq-status-badge status-badge-${statusToClass(selectedWo.status)}`} style={{ fontSize: '0.9rem' }}>
                {localizedValue(t, selectedWo.status)}
              </span>
            </div>

            <div style={{ background: 'rgba(0,0,0,0.2)', padding: '16px', borderRadius: '8px', border: '1px solid var(--border-color)', marginBottom: '24px', fontSize: '0.9rem' }}>
              <strong style={{ color: 'var(--text-secondary)' }}>{t("maintenance.detail.descriptionLabel")}</strong>
              <p style={{ marginTop: '6px', color: 'var(--text-primary)' }}>{tr(selectedWo.description) || t("maintenance.detail.noDescription")}</p>
            </div>

            {/* Checklists */}
            <h3 style={{ fontFamily: 'var(--font-display)', fontSize: '1.2rem', fontWeight: 600, borderBottom: '1px solid var(--border-color)', paddingBottom: '8px' }}>
              📋 {t("maintenance.detail.checklistTitle")}
            </h3>
            
            <div className="checklist-container">
              {selectedWo.checklist_items.map((item: any) => {
                const disabled = selectedWo.status === "Terminée";
                return (
                  <div key={item.id} className="checklist-row">
                    <div className="checklist-top">
                      <label className="checklist-desc-label">
                        <input 
                          type="checkbox" 
                          className="check-input-custom" 
                          checked={item.checked}
                          disabled={disabled || item.type === "signature"}
                          onChange={(e) => handleCheckChange(item.id, e.target.checked)}
                        />
                        <span>{tr(item.description)}</span>
                      </label>
                      <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', textTransform: 'uppercase' }}>
                        {item.type}
                      </span>
                    </div>

                    {/* Show interactive inputs if checked (except simple checklist) */}
                    {item.checked && item.type === "number" && (
                      <div className="checklist-fields">
                        <div className="form-group-custom">
                          <label>{t("maintenance.detail.measurementLabel", { unit: item.numeric_unit || t("maintenance.detail.defaultUnit") })}</label>
                          <input
                            type="number"
                            className="form-input-custom"
                            defaultValue={item.numeric_value || ""}
                            disabled={disabled}
                            placeholder={t("maintenance.detail.measurementPlaceholder")}
                            onBlur={(e) => handleCheckChange(item.id, true, { numeric_value: Number(e.target.value) })}
                          />
                        </div>
                      </div>
                    )}

                    {item.checked && item.type === "pass_fail" && (
                      <div className="checklist-fields">
                        <div className="form-group-custom">
                          <label>{t("maintenance.detail.diagnosticTest")}</label>
                          <div className="pass-fail-btns">
                            <button
                              type="button"
                              className={`pf-btn pass ${item.pass_fail === 'Pass' ? 'active' : ''}`}
                              disabled={disabled}
                              onClick={() => handleCheckChange(item.id, true, { pass_fail: 'Pass' })}
                            >
                              {t("maintenance.detail.passLabel")}
                            </button>
                            <button
                              type="button"
                              className={`pf-btn fail ${item.pass_fail === 'Fail' ? 'active' : ''}`}
                              disabled={disabled}
                              onClick={() => handleCheckChange(item.id, true, { pass_fail: 'Fail' })}
                            >
                              {t("maintenance.detail.failLabel")}
                            </button>
                          </div>
                        </div>
                      </div>
                    )}

                    {item.checked && item.type === "signature" && (
                      <div className="checklist-fields" style={{ display: 'block' }}>
                        <span className="role-sim-label">{t("maintenance.detail.signatureRecorded")}</span>
                        <div style={{ marginTop: '8px', border: '1px solid var(--border-color)', borderRadius: '6px', background: '#fff', width: '200px', padding: '4px' }}>
                          <img src={item.signature_data} alt={t("maintenance.detail.signatureAlt")} style={{ width: '100%', height: 'auto', display: 'block' }} />
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right side info & closure triggers */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '20px', borderLeft: '1px solid var(--border-color)', paddingLeft: '32px' }}>
            <div>
              <span className="role-sim-label">{t("maintenance.detail.linkedEquipment")}</span>
              <h4 style={{ fontFamily: 'var(--font-display)', fontSize: '1.05rem', fontWeight: 600, marginTop: '4px' }}>
                {selectedWo.equipment?.name} ({selectedWo.equipment?.equipment_id})
              </h4>
            </div>

            <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '8px', borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>{t("maintenance.detail.priorityLabel")}</span>
                <span style={{ fontWeight: 600 }}>{localizedValue(t, selectedWo.priority)}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>{t("maintenance.detail.executionDateLabel")}</span>
                <span>{new Date(selectedWo.scheduled_date).toLocaleDateString(localeFor(i18n.language))}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)' }}>{t("maintenance.detail.assignedToLabel")}</span>
                <span>👤 {selectedWo.assigned_tech?.full_name}</span>
              </div>
              {selectedWo.closed_at && (
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>{t("maintenance.detail.closedAtLabel")}</span>
                  <span>{new Date(selectedWo.closed_at).toLocaleString(localeFor(i18n.language))}</span>
                </div>
              )}
              {selectedWo.status === "Terminée" && (
                <button className="btn btn-primary" onClick={() => api.downloadReport(`/reports/work-orders/${selectedWo.id}.pdf`, `rapport_intervention_${selectedWo.id}.pdf`)}>
                  {t("maintenance.detail.downloadReport")}
                </button>
              )}
            </div>

            {/* Action buttons */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginTop: '24px' }}>
              <button className="btn checklist-pdf-button" onClick={downloadBlankWorkOrderChecklist}>
                <span>PDF</span> {t("maintenance.detail.downloadBlankChecklist")}
              </button>
              {selectedWo.status !== "Terminée" && (
                <button className="btn btn-primary" onClick={openClosingModal}>
                  🔐 {t("maintenance.detail.closeButton")}
                </button>
              )}
              <button className="btn btn-secondary" onClick={() => setActiveTab("list")}>
                {t("maintenance.detail.backToList")}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Clôture / Closure Signature Pad Modal */}
      {isClosingModalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <span className="chart-title">{t("maintenance.closing.title")}</span>
              <button className="btn btn-secondary" style={{ padding: '4px' }} onClick={() => setIsClosingModalOpen(false)}>
                <Icons.Close size={18} />
              </button>
            </div>
            <form onSubmit={handleClotureSubmit}>
              <div className="modal-body" style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div className="form-group-custom">
                  <label>{t("maintenance.closing.technicianNameLabel")}</label>
                  <input type="text" className="form-input-custom" value={closingTechnicianName} onChange={(e) => setClosingTechnicianName(e.target.value)} required />
                </div>
                {selectedWo?.type === "Corrective" && selectedWo?.description?.includes("[DECLARATION MANUELLE]") && <div className="curative-report-block">
                  <div><b>{t("maintenance.closing.manualDeclarationTitle")}</b><span>{t("maintenance.closing.manualDeclarationSubtitle")}</span></div>
                  <label>{t("maintenance.closing.manualDeclarationDateLabel")}<input type="datetime-local" className="form-input-custom" value={selectedWo.scheduled_date?.slice(0, 16) || ""} readOnly /></label>
                </div>}
                <div className="closing-time-grid">
                  <div className="form-group-custom"><label>{t("maintenance.closing.startTimeLabel")}</label><input type="datetime-local" className="form-input-custom" value={closingStartTime} onChange={(e) => setClosingStartTime(e.target.value)} required /></div>
                  <div className="form-group-custom"><label>{t("maintenance.closing.endTimeLabel")}</label><input type="datetime-local" className="form-input-custom" value={closingEndTime} min={closingStartTime} onChange={(e) => setClosingEndTime(e.target.value)} required /></div>
                </div>
                <div className="form-group-custom">
                  <label>{t("maintenance.closing.durationLabel")}</label>
                  <input
                    type="number"
                    step="0.1"
                    className="form-input-custom"
                    value={closingDuration}
                    readOnly
                    required
                  />
                </div>

                <div className="form-group-custom">
                  <label>{t("maintenance.closing.reportLabel")}</label>
                  <textarea
                    className="form-input-custom"
                    rows={3}
                    placeholder={t("maintenance.closing.reportPlaceholder")}
                    value={closingComment}
                    onChange={(e) => setClosingComment(e.target.value)}
                  />
                </div>

                <div className="form-group-custom">
                  <label>{t("maintenance.closing.signatureLabel")}</label>
                  <div className="signature-pad-wrapper">
                    <canvas
                      ref={canvasRef}
                      className="signature-canvas"
                      width="400"
                      height="150"
                      onMouseDown={startDrawing}
                      onMouseMove={draw}
                      onMouseUp={stopDrawing}
                      onMouseLeave={stopDrawing}
                      onTouchStart={startDrawing}
                      onTouchMove={draw}
                      onTouchEnd={stopDrawing}
                      onTouchCancel={stopDrawing}
                    />
                    <div className="signature-actions">
                      <button type="button" className="btn btn-secondary" style={{ padding: '4px 8px', fontSize: '0.75rem' }} onClick={clearCanvas}>
                        {t("maintenance.closing.clearSignature")}
                      </button>
                    </div>
                  </div>
                </div>

                <div className="form-group-custom">
                  <label>{t("maintenance.closing.photoLabel")}</label>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    className="form-input-custom"
                    onChange={handleClosingPhotoChange}
                  />
                  <small style={{ color: 'var(--text-muted, #64748b)' }}>{t("maintenance.closing.photoHint")}</small>
                  {closingPhotoPreview && (
                    <div style={{ marginTop: '8px', position: 'relative', display: 'inline-block' }}>
                      <img src={closingPhotoPreview} alt={t("maintenance.closing.photoLabel")} style={{ maxWidth: '160px', maxHeight: '160px', borderRadius: '8px', display: 'block' }} />
                      <button
                        type="button"
                        className="btn btn-secondary"
                        style={{ padding: '4px 8px', fontSize: '0.75rem', marginTop: '6px' }}
                        onClick={() => { setClosingPhoto(null); setClosingPhotoPreview(null); }}
                      >
                        {t("maintenance.closing.photoRemove")}
                      </button>
                    </div>
                  )}
                </div>
              </div>
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={() => setIsClosingModalOpen(false)}>{t("maintenance.closing.cancel")}</button>
                <button type="submit" className="btn btn-primary">{t("maintenance.closing.submit")}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Create Intervention Tab */}
      {activeTab === "create" && (
        <div className="chart-card">
          <h2 style={{ fontFamily: 'var(--font-display)', fontWeight: 700, marginBottom: '24px' }}>{t("maintenance.create.title")}</h2>
          <form onSubmit={handleCreateWoSubmit} className="login-form" style={{ maxWidth: '100%' }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
              <div className="form-group-custom">
                <label>{t("maintenance.create.titleLabel")}</label>
                <input
                  type="text"
                  className="form-input-custom"
                  placeholder={t("maintenance.create.titlePlaceholder")}
                  value={newWoForm.title}
                  onChange={(e) => setNewWoForm({...newWoForm, title: e.target.value})}
                  required
                />
              </div>
              <div className="form-group-custom">
                <label>{t("maintenance.create.equipmentLabel")}</label>
                <select className="form-input-custom" value={newWoForm.equipment_id} onChange={(e) => setNewWoForm({...newWoForm, equipment_id: Number(e.target.value)})}>
                  {equipments.map(eq => <option key={eq.id} value={eq.id}>{eq.name} ({eq.equipment_id})</option>)}
                </select>
              </div>
              <div className="form-group-custom">
                <label>{t("maintenance.create.typeLabel")}</label>
                <select className="form-input-custom" value={newWoForm.type} onChange={(e) => setNewWoForm({...newWoForm, type: e.target.value})}>
                  <option value="Préventive">{t("maintenance.create.typePreventive")}</option>
                  <option value="Corrective">{t("maintenance.create.typeCorrective")}</option>
                  <option value="Prédictive">{t("maintenance.create.typePredictive")}</option>
                  <option value="Urgente">{t("maintenance.create.typeUrgent")}</option>
                </select>
              </div>
              <div className="form-group-custom">
                <label>{t("maintenance.create.priorityLabel")}</label>
                <select className="form-input-custom" value={newWoForm.priority} onChange={(e) => setNewWoForm({...newWoForm, priority: e.target.value})}>
                  <option value="Basse">{t("maintenance.create.priorityLow")}</option>
                  <option value="Moyenne">{t("maintenance.create.priorityMedium")}</option>
                  <option value="Haute">{t("maintenance.create.priorityHigh")}</option>
                  <option value="Critique">{t("maintenance.create.priorityCritical")}</option>
                </select>
              </div>
              <div className="form-group-custom">
                <label>{t("maintenance.create.dateLabel")}</label>
                <input
                  type="datetime-local"
                  className="form-input-custom"
                  value={newWoForm.scheduled_date}
                  onChange={(e) => setNewWoForm({...newWoForm, scheduled_date: e.target.value})}
                  required
                />
              </div>
              <div className="form-group-custom">
                <label>{t("maintenance.create.durationLabel")}</label>
                <input
                  type="number"
                  step="0.5"
                  className="form-input-custom"
                  value={newWoForm.estimated_duration}
                  onChange={(e) => setNewWoForm({...newWoForm, estimated_duration: e.target.value})}
                  required
                />
              </div>
            </div>

            <div className="form-group-custom">
              <label>{t("maintenance.create.descriptionLabel")}</label>
              <textarea
                className="form-input-custom"
                rows={3}
                placeholder={t("maintenance.create.descriptionPlaceholder")}
                value={newWoForm.description}
                onChange={(e) => setNewWoForm({...newWoForm, description: e.target.value})}
              />
            </div>

            <div className="form-group-custom">
              <label>{t("maintenance.create.checklistLabel")}</label>
              <textarea
                className="form-input-custom"
                rows={4}
                placeholder={t("maintenance.create.checklistPlaceholder")}
                value={newWoForm.checklist_templates}
                onChange={(e) => setNewWoForm({...newWoForm, checklist_templates: e.target.value})}
              />
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '20px' }}>
              <button type="button" className="btn btn-secondary" onClick={() => setActiveTab("list")}>{t("maintenance.create.cancel")}</button>
              <button type="submit" className="btn btn-primary">{t("maintenance.create.submit")}</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
