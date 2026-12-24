import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";
import { QRCodeSVG } from "qrcode.react";
import { statusToClass, localizedValue, localeFor } from "../utils/status";
import { useCurrentUserRole } from "../hooks/useCurrentUserRole";
import { useTranslatedTexts } from "../hooks/useTranslatedText";
import i18n from "../i18n";

interface EquipmentProps {
  selectedEquipmentCode?: string;
  clearSelectedCode: () => void;
  onOpenWorkOrder: (id: number) => void;
}

const EMPTY_FORM: any = {
  equipment_id: "", name: "", qr_code: "", barcode: "", serial_number: "", asset_number: "",
  model: "", manufacturer: "", category_id: "", department_id: "", location_id: "",
  production_line: "", supplier_id: "", date_manufactured: "", date_purchased: "",
  date_installed: "", date_warranty_end: "", status: "En marche", description: "", notes: "",
};

const API_ORIGIN = window.location.origin;
const PUBLIC_APP_ORIGIN = (import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin).replace(/\/$/, "");

function imageUrl(path?: string | null) {
  if (!path) return "";
  return path.startsWith("http") ? path : `${API_ORIGIN}${path}`;
}

function machinePhoto(machine: any) {
  if (machine?.photo_main) return machine.photo_main;
  const gallery = machine?.photos || [];
  return gallery.find((photo: any) => photo.is_main)?.file_url || gallery[0]?.file_url || "";
}

function formatDate(value?: string | null) {
  if (!value) return i18n.t("common.notSpecified");
  return new Intl.DateTimeFormat(localeFor(i18n.language), { day: "2-digit", month: "short", year: "numeric" }).format(new Date(value));
}

const RISK_FACTOR_UNITS: Record<string, "days" | "count" | "percent"> = {
  age_days: "days", days_since_last_work_order: "days", days_since_last_failure: "days",
  avg_days_between_failures: "days", work_orders_90d: "count", failures_90d: "count",
  failures_180d: "count", failures_all_time: "count", preventive_90d: "count",
  checklist_fail_rate: "percent",
};

function formatRiskFactorValue(t: (key: string, options?: any) => string, key: string, value: number) {
  const unit = RISK_FACTOR_UNITS[key] || "count";
  if (unit === "days") return t("equipment.predictive.units.days", { count: Math.round(value) });
  if (unit === "percent") return `${value}%`;
  return String(Math.round(value));
}

export default function Equipment({ selectedEquipmentCode, clearSelectedCode, onOpenWorkOrder }: EquipmentProps) {
  const { t } = useTranslation();
  const [equipments, setEquipments] = useState<any[]>([]);
  const [selectedEq, setSelectedEq] = useState<any>(null);
  const [view, setView] = useState<"list" | "details" | "create" | "edit">("list");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [equipmentView, setEquipmentView] = useState<"cards" | "list">(() => localStorage.getItem("gmao_equipment_view") === "list" ? "list" : "cards");
  const [categories, setCategories] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [locations, setLocations] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [allParts, setAllParts] = useState<any[]>([]);
  const [partToLink, setPartToLink] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [displayLimit, setDisplayLimit] = useState(80);
  const [uploading, setUploading] = useState(false);
  const [zoomPhoto, setZoomPhoto] = useState<string | null>(null);
  const [emergencyOpen, setEmergencyOpen] = useState(false);
  const [emergencySaving, setEmergencySaving] = useState(false);
  const [emergencyForm, setEmergencyForm] = useState({ title: t("equipment.emergency.defaultIncidentTitle"), description: "", priority: "Critique", problem_occurred_at: "" });
  const activeRole = useCurrentUserRole();
  const currentUsername = useMemo(() => api.getCurrentUser()?.username, []);
  const uploadRef = useRef<HTMLInputElement>(null);
  const cameraRef = useRef<HTMLInputElement>(null);
  const documentRef = useRef<HTMLInputElement>(null);
  const qrRef = useRef<HTMLDivElement>(null);
  const [form, setForm] = useState<any>({ ...EMPTY_FORM });
  const [checklistFile, setChecklistFile] = useState<File | null>(null);
  const [risk, setRisk] = useState<any>(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [modelInfo, setModelInfo] = useState<any>(null);
  const selectedEqRef = useRef(selectedEq);
  useEffect(() => { selectedEqRef.current = selectedEq; }, [selectedEq]);

  useEffect(() => {
    if (view !== "details" || !selectedEq?.id) { setRisk(null); setModelInfo(null); return; }
    let cancelled = false;
    setRisk(null);
    setRiskLoading(true);
    Promise.all([api.getEquipmentRisk(selectedEq.id), api.getModelInfo().catch(() => null)])
      .then(([result, info]: any) => { if (!cancelled) { setRisk(result); setModelInfo(info); } })
      .catch(() => { if (!cancelled) setRisk(null); })
      .finally(() => { if (!cancelled) setRiskLoading(false); });
    return () => { cancelled = true; };
  }, [view, selectedEq?.id]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [machines, categoryData, departmentData, locationData, supplierData, partData] = await Promise.all([
        api.getEquipmentOverview(debouncedSearch, categoryFilter, statusFilter),
        api.getEquipmentCategories(),
        api.getEquipmentDepartments(),
        api.getEquipmentLocations(),
        api.getSuppliers(),
        api.getSpareParts(),
      ]);
      setEquipments(machines);
      setCategories(categoryData);
      setDepartments(departmentData);
      setLocations(locationData);
      setSuppliers(supplierData);
      setAllParts(partData);
      if (selectedEqRef.current) {
        const refreshed = machines.find((machine: any) => machine.id === selectedEqRef.current.id);
        if (refreshed) setSelectedEq(refreshed);
      }
      setLoadError(null);
    } catch (error) {
      console.error(error);
      setLoadError(t("equipment.loadError"));
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, categoryFilter, statusFilter, t]);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => { loadData(); }, [loadData]);

  useEffect(() => { setDisplayLimit(80); }, [debouncedSearch, categoryFilter, statusFilter]);

  useEffect(() => {
    if (!selectedEquipmentCode) return;
    api.getEquipmentOverview().then((machines: any[]) => {
      const machine = machines.find((item) => item.equipment_id === selectedEquipmentCode);
      if (machine) { setSelectedEq(machine); setView("details"); }
      clearSelectedCode();
    });
  }, [selectedEquipmentCode, clearSelectedCode]);

  async function handlePhoto(file?: File) {
    if (!file || !selectedEq) return;
    setUploading(true);
    try {
      await api.uploadEquipmentPhoto(selectedEq.id, file);
      await loadData();
    } catch (error) {
      alert((error as Error).message);
    } finally {
      setUploading(false);
      if (uploadRef.current) uploadRef.current.value = "";
      if (cameraRef.current) cameraRef.current.value = "";
    }
  }

  async function setMainPhoto(photoId: number) {
    await api.setMainEquipmentPhoto(selectedEq.id, photoId);
    await loadData();
  }

  async function deletePhoto(photoId: number) {
    if (!window.confirm(t("equipment.detail.gallery.confirmDeletePhoto"))) return;
    await api.deleteEquipmentPhoto(selectedEq.id, photoId);
    await loadData();
  }

  async function uploadDocument(file?: File) {
    if (!file) return;
    await api.uploadEquipmentDocument(selectedEq.id, file, "Documentation technique");
    if (documentRef.current) documentRef.current.value = "";
    await loadData();
  }

  async function deleteDocument(documentId: number) {
    if (!window.confirm(t("equipment.documents.confirmDelete"))) return;
    await api.deleteEquipmentDocument(selectedEq.id, documentId);
    await loadData();
  }

  async function linkPart() {
    if (!partToLink) return;
    await api.linkEquipmentSparePart(selectedEq.id, Number(partToLink));
    setPartToLink("");
    await loadData();
  }

  async function unlinkPart(partId: number) {
    if (!window.confirm(t("equipment.spareParts.confirmUnlink"))) return;
    await api.unlinkEquipmentSparePart(selectedEq.id, partId);
    await loadData();
  }

  async function downloadInterventionReport(order: any) {
    try {
      await api.downloadReport(order.report_url, `rapport_${selectedEq.equipment_id}_intervention_${order.id}.pdf`);
    } catch (error) {
      alert((error as Error).message);
    }
  }

  async function downloadBlankChecklist() {
    try {
      await api.downloadReport(
        `/reports/equipments/${selectedEq.id}/blank-checklist.pdf`,
        `checklist_vide_${selectedEq.equipment_id}.pdf`,
      );
    } catch (error) {
      alert((error as Error).message);
    }
  }

  async function createEmergencyMaintenance(event: React.FormEvent) {
    event.preventDefault();
    if (!selectedEq || !emergencyForm.description.trim()) return;
    setEmergencySaving(true);
    try {
      const order = await api.createEmergencyMaintenance(selectedEq.id, {
        title: emergencyForm.title.trim() || t("equipment.emergency.defaultTitle", { name: selectedEq.name }),
        description: emergencyForm.description.trim(),
        priority: emergencyForm.priority,
        problem_occurred_at: emergencyForm.problem_occurred_at,
        manual_declaration: true,
      });
      setEmergencyOpen(false);
      setEmergencyForm({ title: t("equipment.emergency.defaultIncidentTitle"), description: "", priority: "Critique", problem_occurred_at: "" });
      onOpenWorkOrder(order.id);
    } catch (error) {
      alert((error as Error).message);
    } finally {
      setEmergencySaving(false);
    }
  }

  function formPayload() {
    const payload = { ...form };
    ["category_id", "department_id", "location_id", "supplier_id"].forEach((key) => {
      payload[key] = payload[key] === "" ? null : Number(payload[key]);
    });
    ["date_manufactured", "date_purchased", "date_installed", "date_warranty_end"].forEach((key) => {
      payload[key] = payload[key] || null;
    });
    return payload;
  }

  async function handleSave(event: React.FormEvent) {
    event.preventDefault();
    try {
      const payload = formPayload();
      if (view === "edit") {
        delete payload.equipment_id;
        await api.updateEquipment(selectedEq.id, payload);
      } else {
        const created = await api.createEquipment(payload);
        if (checklistFile) {
          try {
            const result = await api.importEquipmentChecklist(created.id, checklistFile);
            alert(t("equipment.form.checklistImportSuccess", { count: result.items_imported }));
          } catch (error) {
            alert(t("equipment.form.checklistImportError", { error: (error as Error).message }));
          }
        }
      }
      setForm({ ...EMPTY_FORM });
      setChecklistFile(null);
      setView(view === "edit" ? "details" : "list");
      await loadData();
    } catch (error) {
      alert((error as Error).message);
    }
  }

  function startEdit() {
    setForm({
      ...EMPTY_FORM,
      ...selectedEq,
      category_id: selectedEq.category?.id || "",
      department_id: selectedEq.department?.id || "",
      location_id: selectedEq.location?.id || "",
      supplier_id: selectedEq.supplier?.id || "",
      date_manufactured: selectedEq.date_manufactured?.slice(0, 10) || "",
      date_purchased: selectedEq.date_purchased?.slice(0, 10) || "",
      date_installed: selectedEq.date_installed?.slice(0, 10) || "",
      date_warranty_end: selectedEq.date_warranty_end?.slice(0, 10) || "",
    });
    setView("edit");
  }

  function openDetails(machine: any) {
    setSelectedEq(machine);
    setView("details");
  }

  function machineQrUrl(machine: any) {
    return `${PUBLIC_APP_ORIGIN}/?machine=${encodeURIComponent(machine.equipment_id)}`;
  }

  function downloadQrCode() {
    const svg = qrRef.current?.querySelector("svg");
    if (!svg || !selectedEq) return;
    const source = new XMLSerializer().serializeToString(svg);
    const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `QR-${selectedEq.equipment_id}.svg`;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  async function copyQrLink() {
    try {
      await navigator.clipboard.writeText(machineQrUrl(selectedEq));
      alert(t("equipment.detail.qr.linkCopiedAlert"));
    } catch {
      window.prompt(t("equipment.detail.qr.copyPromptMessage"), machineQrUrl(selectedEq));
    }
  }

  const checklistPlans = useMemo(() => selectedEq?.maintenance_plans?.filter((plan: any) => plan.checklist_items?.length) || [], [selectedEq]);
  const completedReports = useMemo(() => (selectedEq?.maintenance_history || [])
    .filter((order: any) => order.report_available)
    .sort((left: any, right: any) => new Date(right.closed_at).getTime() - new Date(left.closed_at).getTime()), [selectedEq]);
  const completedMaintenance = useMemo(() => (selectedEq?.maintenance_history || [])
    .filter((order: any) => Boolean(order.closed_at)), [selectedEq]);

  const freeTextToTranslate = useMemo(() => [
    ...checklistPlans.flatMap((plan: any) => [plan.title, ...plan.checklist_items.flatMap((item: any) => [item.description, item.tools])]),
    ...completedReports.map((order: any) => order.title),
    ...completedMaintenance.map((order: any) => order.title),
    ...(selectedEq?.timeline || []).filter((event: any) => event.kind !== "installation").map((event: any) => event.label),
  ], [checklistPlans, completedReports, completedMaintenance, selectedEq]);
  const translated = useTranslatedTexts(freeTextToTranslate);
  const tr = (text?: string | null) => (text ? translated[text] || text : "");
  const displayedEquipments = equipments.slice(0, displayLimit);

  return (
    <div className="machine-register">
      {view === "list" && <header className="equipment-list-hero">
        <div><span>{t("equipment.list.eyebrow")}</span><h2>{t("equipment.list.title")}</h2><p>{t("equipment.list.subtitle")}</p></div>
        <div className="equipment-hero-actions"><div><strong>{equipments.length}</strong><span>{t("equipment.list.machinesReferenced")}</span></div>{activeRole !== "Technicien" && <button className="btn btn-primary" onClick={() => setView("create")}><Icons.Plus /> {t("equipment.list.addMachine")}</button>}</div>
      </header>}
      {(view === "create" || view === "edit") && <div className="equipment-backbar"><button className="btn btn-secondary" onClick={() => setView(view === "edit" ? "details" : "list")}>← {view === "edit" ? t("equipment.list.backToRecord") : t("equipment.list.backToList")}</button></div>}

      {loadError && <div className="data-load-error" role="alert">{loadError}</div>}

      {view === "list" && <>
        <div className="controls-row machine-filters">
          <div className="search-input-wrapper">
            <Icons.Search className="search-icon-svg" />
            <input className="search-input" placeholder={t("equipment.list.searchPlaceholder")} value={search} onChange={(event) => setSearch(event.target.value)} />
          </div>
          <select className="form-input-custom" value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}>
            <option value="">{t("equipment.list.allCategories")}</option>
            {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
          </select>
          <select className="form-input-custom" value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
            <option value="">{t("equipment.list.allStatuses")}</option>
            <option value="En marche">{localizedValue(t, "En marche")}</option><option value="En maintenance">{localizedValue(t, "En maintenance")}</option><option value="En panne">{localizedValue(t, "En panne")}</option><option value="Hors service">{localizedValue(t, "Hors service")}</option><option value="Non renseigne">{localizedValue(t, "Non renseigne")}</option>
          </select>
          <div className="view-switcher equipment-view-switcher" aria-label={t("equipment.list.viewModeLabel")}><button className={equipmentView === "cards" ? "active" : ""} onClick={() => { setEquipmentView("cards"); localStorage.setItem("gmao_equipment_view", "cards"); }}>▦ {t("equipment.list.viewCards")}</button><button className={equipmentView === "list" ? "active" : ""} onClick={() => { setEquipmentView("list"); localStorage.setItem("gmao_equipment_view", "list"); }}>☷ {t("equipment.list.viewList")}</button></div>
        </div>

        {!loading && equipmentView === "cards" && <div className="equipment-directory-grid">{displayedEquipments.map((machine) => <article className={`equipment-directory-card status-${statusToClass(machine.status)}`} key={machine.id} onClick={() => openDetails(machine)}>
          <div className="equipment-card-visual">{machinePhoto(machine) ? <img src={imageUrl(machinePhoto(machine))} alt={machine.name} loading="lazy" decoding="async" /> : <div className="equipment-photo-empty"><Icons.Camera size={28} /><small>{t("equipment.common.photoPlaceholder")}</small></div>}<span className={`eq-status-badge status-badge-${statusToClass(machine.status)}`}>{localizedValue(t, machine.status)}</span></div>
          <div className="equipment-card-body">
            <div className="equipment-card-title"><div><span>{machine.equipment_id}</span><h3>{machine.name}</h3></div></div>
            <div className="equipment-card-specs"><div><span>{t("equipment.list.cardSpecs.model")}</span><strong>{machine.model || t("common.notSpecified")}</strong></div><div><span>{t("equipment.list.cardSpecs.serialNumber")}</span><strong>{machine.serial_number || t("common.notSpecified")}</strong></div><div><span>{t("equipment.list.cardSpecs.supplier")}</span><strong>{machine.supplier?.name || t("common.notSpecified")}</strong></div><div><span>{t("equipment.list.cardSpecs.location")}</span><strong>{machine.location?.name || machine.production_line || t("common.notSpecified")}</strong></div></div>
            <div className="equipment-maintenance-row"><div><span>{t("equipment.list.nextMaintenance")}</span><strong>{formatDate(machine.next_maintenance)}</strong></div><div className="equipment-data-counts"><span><b>{machine.maintenance_plans?.length || 0}</b> {t("equipment.list.plansUnit")}</span><span><b>{machine.spare_parts?.length || 0}</b> {t("equipment.list.partsUnit")}</span></div></div>
            <button className="equipment-open-button">{t("equipment.list.openCard")} <b>→</b></button>
          </div>
        </article>)}</div>}
        {!loading && equipmentView === "list" && <div className="equipment-list-view"><div className="equipment-list-head"><span>{t("equipment.list.columns.machine")}</span><span>{t("equipment.list.columns.modelSerial")}</span><span>{t("equipment.list.columns.supplier")}</span><span>{t("equipment.list.columns.location")}</span><span>{t("equipment.list.columns.nextMaintenance")}</span><span>{t("equipment.list.columns.linkedData")}</span><span>{t("equipment.list.columns.health")}</span><span>{t("equipment.list.columns.status")}</span><span></span></div>{displayedEquipments.map((machine) => <button className={`equipment-list-row status-${statusToClass(machine.status)}`} key={machine.id} onClick={() => openDetails(machine)}><span className="equipment-list-identity">{machinePhoto(machine) ? <img src={imageUrl(machinePhoto(machine))} alt="" /> : <i><Icons.Camera size={17} /></i>}<span><b>{machine.equipment_id}</b><strong>{machine.name}</strong></span></span><span><strong>{machine.model || t("common.notSpecified")}</strong><small>{machine.serial_number || t("equipment.list.noSerialNumber")}</small></span><span>{machine.supplier?.name || t("common.notSpecified")}</span><span>{machine.location?.name || machine.production_line || t("common.notSpecified")}</span><span className="maintenance-date">{formatDate(machine.next_maintenance)}</span><span>{machine.maintenance_plans?.length || 0} {t("equipment.list.plansUnit")} · {machine.spare_parts?.length || 0} {t("equipment.list.partsUnit")}</span><span>{machine.health_score != null ? `${machine.health_score}%` : "—"}</span><span><i className={`eq-status-badge status-badge-${statusToClass(machine.status)}`}>{localizedValue(t, machine.status)}</i></span><span>→</span></button>)}</div>}
        {!loading && displayedEquipments.length < equipments.length && <div className="work-order-load-more"><span>{t("equipment.list.remaining", { count: equipments.length - displayedEquipments.length })}</span><button className="btn btn-secondary" onClick={() => setDisplayLimit((limit) => limit + 80)}>{t("equipment.list.loadMore80")}</button><button className="btn btn-primary" onClick={() => setDisplayLimit(equipments.length)}>{t("equipment.list.showAll")}</button></div>}
        {loading && <div className="machine-empty">{t("equipment.list.loading")}</div>}
        {!loading && !equipments.length && <div className="machine-empty">{t("equipment.list.empty")}</div>}
      </>}

      {view === "details" && selectedEq && <div className="machine-dossier">
        <div className="machine-dossier-head">
          <button className="machine-back-button" onClick={() => setView("list")} aria-label={t("equipment.detail.backAriaLabel")}>‹</button>
          <div className="machine-title-block"><span>{t("equipment.detail.recordLabel")} · {selectedEq.equipment_id}</span><h2>{selectedEq.name}</h2><small>{selectedEq.production_line || selectedEq.location?.name || t("equipment.common.locationNotSpecified")}</small></div>
          <div className="machine-state-group">
            <button className="emergency-maintenance-button" onClick={() => { const now = new Date(); const local = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16); setEmergencyForm((form) => ({ ...form, problem_occurred_at: local })); setEmergencyOpen(true); }}><span>!</span> {t("equipment.detail.emergencyButton")}</button>
            <span className={`eq-status-badge status-badge-${statusToClass(selectedEq.status)}`}>{localizedValue(t, selectedEq.status)}</span>
            {selectedEq.health_label && <span className={`health-score-badge ${statusToClass(selectedEq.health_label)}`} title={t("equipment.detail.healthScoreTitle")}>{t("equipment.detail.healthScoreLabel", { score: selectedEq.health_score, label: selectedEq.health_label })}</span>}
          </div>
        </div>

        <div className="machine-overview-grid">
        <div className="machine-profile-band">
          <button className="machine-photo-large" onClick={() => machinePhoto(selectedEq) && setZoomPhoto(imageUrl(machinePhoto(selectedEq)))}>{machinePhoto(selectedEq) ? <img src={imageUrl(machinePhoto(selectedEq))} alt={selectedEq.name} /> : <div className="equipment-photo-empty"><Icons.Camera size={34} /><small>{t("equipment.detail.addPhotoPrompt")}</small></div>}</button>
          <div className="machine-facts">
            <div><span>{t("equipment.detail.facts.model")}</span><strong>{selectedEq.model || t("common.notSpecified")}</strong></div>
            <div><span>{t("equipment.detail.facts.manufacturer")}</span><strong>{selectedEq.manufacturer || t("common.notSpecified")}</strong></div>
            <div><span>{t("equipment.detail.facts.supplier")}</span><strong>{selectedEq.supplier?.name || t("common.notSpecified")}</strong></div>
            <div><span>{t("equipment.detail.facts.dateManufactured")}</span><strong>{formatDate(selectedEq.date_manufactured)}</strong></div>
            <div><span>{t("equipment.detail.facts.serialNumber")}</span><strong>{selectedEq.serial_number || t("common.notSpecified")}</strong></div>
            <div><span>{t("equipment.detail.facts.nextMaintenance")}</span><strong className="maintenance-date">{formatDate(selectedEq.next_maintenance)}</strong></div>
          </div>
          {activeRole !== "Technicien" && <div className="photo-actions">
            <input ref={uploadRef} hidden type="file" accept="image/jpeg,image/png,image/webp" onChange={(event) => handlePhoto(event.target.files?.[0])} />
            <input ref={cameraRef} hidden type="file" accept="image/*" capture="environment" onChange={(event) => handlePhoto(event.target.files?.[0])} />
            <button className="btn btn-secondary" disabled={uploading} onClick={() => uploadRef.current?.click()}>{t("equipment.detail.importPhoto")}</button>
            <button className="btn btn-primary" disabled={uploading} onClick={() => cameraRef.current?.click()}><Icons.Camera /> {t("equipment.detail.takePhoto")}</button>
            <button className="btn btn-secondary" onClick={startEdit}><Icons.Edit /> {t("equipment.detail.editRecord")}</button>
          </div>}
        </div>

        <div className="machine-identifiers">
          <div ref={qrRef} className="machine-qr-card"><span>{t("equipment.detail.qr.title")}</span><QRCodeSVG value={machineQrUrl(selectedEq)} size={132} marginSize={3} level="M" /><small>{selectedEq.qr_code || selectedEq.equipment_id}</small><div className="qr-actions"><button onClick={downloadQrCode}>{t("equipment.detail.qr.download")}</button><button onClick={copyQrLink}>{t("equipment.detail.qr.copyLink")}</button></div></div>
        </div>
        </div>

        {selectedEq.photos?.length > 0 && <div className="machine-gallery">
          {selectedEq.photos.map((photo: any) => <div key={photo.id} className={photo.is_main ? "is-main" : ""}>
            <button className="gallery-image" onClick={() => setZoomPhoto(imageUrl(photo.file_url))}><img src={imageUrl(photo.file_url)} alt={photo.caption || selectedEq.name} loading="lazy" decoding="async" /></button>
            <div><span>{photo.is_main ? t("equipment.detail.gallery.mainPhoto") : photo.caption || t("equipment.common.photoPlaceholder")}</span>{activeRole !== "Technicien" && <span className="gallery-actions"><button onClick={() => setMainPhoto(photo.id)} disabled={photo.is_main}>{t("equipment.detail.gallery.setMainButton")}</button><button onClick={() => deletePhoto(photo.id)}>{t("common.delete")}</button></span>}</div>
          </div>)}
        </div>}

        <div className="machine-sections">
          <section className="machine-section predictive-section">
            <div className="section-title"><h3>{t("equipment.predictive.title")}</h3>{risk && <span className={`predictive-risk-badge ${risk.risk_class}`}>{localizedValue(t, risk.risk_level)}</span>}</div>
            {riskLoading && <p className="section-empty">{t("equipment.predictive.loading")}</p>}
            {!riskLoading && !risk && <p className="section-empty">{t("equipment.predictive.unavailable")}</p>}
            {!riskLoading && risk && <div className="predictive-body">
              <div className="predictive-score-row">
                <div className={`predictive-score-bar ${risk.risk_class}`}><div style={{ width: `${risk.risk_score}%` }} /></div>
                <strong>{risk.risk_score}%</strong>
              </div>
              <p className="predictive-window">{t("equipment.predictive.windowLabel", { days: risk.prediction_window_days })}</p>
              {risk.top_factors?.length > 0 && <ul className="predictive-factors">
                {risk.top_factors.map((factor: any, index: number) => <li key={index}><span>{t(`equipment.predictive.factors.${factor.key}`, { defaultValue: factor.key })}</span><b>{formatRiskFactorValue(t, factor.key, factor.value)}</b></li>)}
              </ul>}
              <p className="predictive-basis">{risk.basis === "ml_model" ? t("equipment.predictive.basisMl", { count: risk.trained_on_samples }) : t("equipment.predictive.basisHeuristic")}</p>
              {risk.basis === "ml_model" && modelInfo?.metrics && <ul className="predictive-metrics">
                <li><span>{t("equipment.predictive.metrics.accuracy")}</span><b>{Math.round(modelInfo.metrics.accuracy * 100)}%</b></li>
                <li><span>{t("equipment.predictive.metrics.precision")}</span><b>{Math.round(modelInfo.metrics.precision * 100)}%</b></li>
                <li><span>{t("equipment.predictive.metrics.recall")}</span><b>{Math.round(modelInfo.metrics.recall * 100)}%</b></li>
                <li><span>{t("equipment.predictive.metrics.f1")}</span><b>{Math.round(modelInfo.metrics.f1 * 100)}%</b></li>
              </ul>}
            </div>}
          </section>

          <section className="machine-section reports-section">
            <div className="section-title"><h3>{t("equipment.reports.title")}</h3><span>{t("equipment.reports.countLabel", { count: completedReports.length })}</span></div>
            {completedReports.length ? <div className="machine-report-list">{completedReports.map((order: any) => <article key={order.id}>
              <div><span>{t("equipment.reports.interventionLabel", { id: order.id, date: formatDate(order.closed_at) })}</span><strong>{tr(order.title)}</strong><small>{order.technician || t("equipment.reports.technicianUnassigned")} · {order.actual_duration || 0} h</small></div>
              {(activeRole !== "Technicien" || order.technician_username === currentUsername) && <button className="btn btn-primary" onClick={() => downloadInterventionReport(order)}>{t("equipment.reports.downloadButton")}</button>}
            </article>)}</div> : <p className="section-empty">{t("equipment.reports.empty")}</p>}
          </section>

          <section className="machine-section">
            <div className="section-title"><h3>{t("equipment.checklists.title")}</h3><div className="checklist-title-actions"><span>{t("equipment.checklists.actionsCount", { count: checklistPlans.reduce((sum: number, plan: any) => sum + plan.checklist_items.length, 0) })}</span><button type="button" onClick={downloadBlankChecklist}>{t("equipment.checklists.downloadBlank")}</button></div></div>
            {!checklistPlans.length && <p className="section-empty">{t("equipment.checklists.empty")}</p>}
            {checklistPlans.map((plan: any) => <details key={plan.id} className="plan-block" open>
              <summary><strong>{tr(plan.title)}</strong><span>{t("equipment.checklists.pointsCount", { count: plan.checklist_items.length })}</span></summary>
              <ol>{plan.checklist_items.map((item: any, index: number) => <li key={`${plan.id}-${index}`}><span>{tr(item.description)}</span>{item.tools && <small>{tr(item.tools)}</small>}</li>)}</ol>
            </details>)}
          </section>

          <section className="machine-section history-section">
            <div className="section-title"><h3>{t("equipment.timeline.title")}</h3><span>{t("equipment.timeline.eventsCount", { count: selectedEq.timeline?.length || 0 })}</span></div>
            <div className="event-timeline">
              {selectedEq.timeline?.map((event: any, index: number) => (
                <article key={index} className={`timeline-event ${event.kind === "installation" ? "installation" : ""}`}>
                  <div className="timeline-event-icon">{event.kind === "installation" ? "✓" : event.kind?.toLowerCase().includes("predict") ? "P" : "M"}</div>
                  <div className="timeline-event-copy"><span>{formatDate(event.date)}</span><strong>{event.kind === "installation" ? t("equipment.timeline.installationLabel") : tr(event.label)}</strong><small>{event.kind === "installation" ? t("equipment.timeline.commissioning") : localizedValue(t, event.kind) || t("equipment.timeline.maintenanceFallback")}</small></div>
                  {event.status && <b className={`timeline-status status-badge-${statusToClass(event.status)}`}>{localizedValue(t, event.status)}</b>}
                </article>
              ))}
            </div>
            {!selectedEq.timeline?.length && <p className="section-empty">{t("equipment.timeline.empty")}</p>}
          </section>

          <section className="machine-section history-section">
            <div className="section-title"><h3>{t("equipment.historyMaintenance.title")}</h3><span>{t("equipment.historyMaintenance.count", { count: completedMaintenance.length })}</span></div>
            <div className="history-timeline">{completedMaintenance.map((order: any) => <div key={order.id}><i></i><div><span>{formatDate(order.closed_at)} · {localizedValue(t, order.type)}</span><strong>{tr(order.title)}</strong><small>{t("equipment.historyMaintenance.completedStatus")}{order.technician ? ` · ${order.technician}` : ` · ${t("equipment.historyMaintenance.unassigned")}`}{order.actual_duration ? ` · ${order.actual_duration} h` : ""}</small>{order.report_available && (activeRole !== "Technicien" || order.technician_username === currentUsername) && <button className="history-report-button" onClick={() => downloadInterventionReport(order)}>{t("equipment.historyMaintenance.reportButton")}</button>}</div></div>)}</div>
            {!completedMaintenance.length && <p className="section-empty">{t("equipment.historyMaintenance.empty")}</p>}
          </section>

          <section className="machine-section">
            <div className="section-title"><h3>{t("equipment.maintenance.title")}</h3><span>{t("equipment.maintenance.plansCount", { count: selectedEq.maintenance_plans?.length || 0 })}</span></div>
            <div className="maintenance-list">
              {selectedEq.maintenance_plans?.map((plan: any) => <div key={plan.id}><strong>{plan.title}</strong><span>{t("equipment.maintenance.nextLabel", { date: formatDate(plan.next_due) })}</span>{plan.annual_events?.length > 0 && <small>{t("equipment.maintenance.plannedEventsCount", { count: plan.annual_events.length })}</small>}</div>)}
              {!selectedEq.maintenance_plans?.length && <p className="section-empty">{t("equipment.maintenance.empty")}</p>}
            </div>
          </section>

          <section className="machine-section">
            <div className="section-title"><h3>{t("equipment.spareParts.title")}</h3><span>{t("equipment.spareParts.count", { count: selectedEq.spare_parts?.length || 0 })}</span></div>
            {!selectedEq.spare_parts?.length && <p className="section-empty">{t("equipment.spareParts.empty")}</p>}
            {activeRole !== "Technicien" && <div className="part-linker"><select className="form-input-custom" value={partToLink} onChange={(e) => setPartToLink(e.target.value)}><option value="">{t("equipment.spareParts.choosePart")}</option>{allParts.filter((part) => !selectedEq.spare_parts?.some((linked: any) => linked.id === part.id)).map((part) => <option key={part.id} value={part.id}>{part.code} - {part.name}</option>)}</select><button className="btn btn-secondary" onClick={linkPart}>{t("equipment.spareParts.linkButton")}</button></div>}
            <div className="parts-list">{selectedEq.spare_parts?.map((part: any) => <div key={part.id}><div><strong>{part.name}</strong><span>{part.code} · {part.location || t("equipment.common.locationNotSpecified")}</span></div><div className="part-stock"><b className={part.quantity <= part.min_stock ? "stock-low" : ""}>{t("equipment.spareParts.inStock", { count: part.quantity })}</b>{activeRole !== "Technicien" && <button onClick={() => unlinkPart(part.id)}>{t("equipment.spareParts.unlinkButton")}</button>}</div></div>)}</div>
          </section>

          <section className="machine-section">
            <div className="section-title"><h3>{t("equipment.documents.title")}</h3><span>{t("equipment.documents.count", { count: selectedEq.documents?.length || 0 })}</span></div>
            {activeRole !== "Technicien" && <><input ref={documentRef} hidden type="file" accept=".pdf,.docx,.jpg,.jpeg,.png" onChange={(e) => uploadDocument(e.target.files?.[0])} /><button className="btn btn-secondary" onClick={() => documentRef.current?.click()}>{t("equipment.documents.addButton")}</button></>}
            <div className="document-list">{selectedEq.documents?.map((document: any) => <div key={document.id}><a href={imageUrl(document.file_url)} target="_blank" rel="noreferrer"><strong>{document.name}</strong><span>{document.type}</span></a>{activeRole !== "Technicien" && <button onClick={() => deleteDocument(document.id)}><Icons.Trash size={15} /></button>}</div>)}</div>
            {!selectedEq.documents?.length && <p className="section-empty">{t("equipment.documents.empty")}</p>}
          </section>
        </div>
      </div>}

      {(view === "create" || view === "edit") && <form className="machine-create" onSubmit={handleSave}>
        <div className="section-title"><h2>{view === "edit" ? t("equipment.form.editTitle") : t("equipment.form.createTitle")}</h2></div>
        <div className="machine-form-grid">
          <label>{t("equipment.form.machineCode")}<input className="form-input-custom" required disabled={view === "edit"} value={form.equipment_id} onChange={(e) => setForm({ ...form, equipment_id: e.target.value })} /></label>
          <label>{t("equipment.form.name")}<input className="form-input-custom" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label>{t("equipment.form.qrCode")}<input className="form-input-custom" value={form.equipment_id ? t("equipment.form.qrAutoGenerated", { code: form.equipment_id }) : t("equipment.form.qrAfterCreation")} disabled /></label>
          {view === "create" && <label className="checklist-upload-field">{t("equipment.form.importChecklist")}
            <input type="file" accept=".pdf,.xlsx,.xlsm,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" onChange={(event) => setChecklistFile(event.target.files?.[0] || null)} />
            <span className={checklistFile ? "has-file" : ""}><b>{checklistFile ? checklistFile.name : t("equipment.form.addChecklistFile")}</b><small>{checklistFile ? t("equipment.form.checklistFileSize", { size: (checklistFile.size / 1024).toFixed(0) }) : t("equipment.form.checklistPrompt")}</small></span>
          </label>}
          <label>{t("equipment.form.serialNumber")}<input className="form-input-custom" value={form.serial_number} onChange={(e) => setForm({ ...form, serial_number: e.target.value })} /></label>
          <label>{t("equipment.form.assetNumber")}<input className="form-input-custom" value={form.asset_number} onChange={(e) => setForm({ ...form, asset_number: e.target.value })} /></label>
          <label>{t("equipment.form.model")}<input className="form-input-custom" value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })} /></label>
          <label>{t("equipment.form.manufacturer")}<input className="form-input-custom" value={form.manufacturer} onChange={(e) => setForm({ ...form, manufacturer: e.target.value })} /></label>
          <label>{t("equipment.form.category")}<select className="form-input-custom" value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}><option value="">{t("common.notSpecified")}</option>{categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <label>{t("equipment.form.department")}<select className="form-input-custom" value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}><option value="">{t("common.notSpecified")}</option>{departments.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <label>{t("equipment.form.location")}<select className="form-input-custom" value={form.location_id} onChange={(e) => setForm({ ...form, location_id: e.target.value })}><option value="">{t("common.notSpecified")}</option>{locations.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <label>{t("equipment.form.supplier")}<select className="form-input-custom" value={form.supplier_id} onChange={(e) => setForm({ ...form, supplier_id: e.target.value })}><option value="">{t("common.notSpecified")}</option>{suppliers.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
          <label>{t("equipment.form.productionLine")}<input className="form-input-custom" value={form.production_line} onChange={(e) => setForm({ ...form, production_line: e.target.value })} /></label>
          <label>{t("equipment.form.status")}<select className="form-input-custom" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}><option value="En marche">{localizedValue(t, "En marche")}</option><option value="En maintenance">{localizedValue(t, "En maintenance")}</option><option value="En panne">{localizedValue(t, "En panne")}</option><option value="Hors service">{localizedValue(t, "Hors service")}</option><option value="Non renseigne">{localizedValue(t, "Non renseigne")}</option></select></label>
          <label>{t("equipment.form.dateManufactured")}<input type="date" className="form-input-custom" value={form.date_manufactured} onChange={(e) => setForm({ ...form, date_manufactured: e.target.value })} /></label>
          <label>{t("equipment.form.datePurchased")}<input type="date" className="form-input-custom" value={form.date_purchased} onChange={(e) => setForm({ ...form, date_purchased: e.target.value })} /></label>
          <label>{t("equipment.form.dateInstalled")}<input type="date" className="form-input-custom" value={form.date_installed} onChange={(e) => setForm({ ...form, date_installed: e.target.value })} /></label>
          <label>{t("equipment.form.dateWarrantyEnd")}<input type="date" className="form-input-custom" value={form.date_warranty_end} onChange={(e) => setForm({ ...form, date_warranty_end: e.target.value })} /></label>
        </div>
        <label>{t("equipment.form.description")}<textarea className="form-input-custom" rows={4} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
        <div className="form-actions"><button type="button" className="btn btn-secondary" onClick={() => setView(view === "edit" ? "details" : "list")}>{t("common.cancel")}</button><button className="btn btn-primary">{t("common.save")}</button></div>
      </form>}

      {zoomPhoto && <div className="photo-zoom" role="dialog" onClick={() => setZoomPhoto(null)}><button title={t("common.close")} onClick={() => setZoomPhoto(null)}><Icons.Close /></button><img src={zoomPhoto} alt={t("equipment.zoom.altText")} /></div>}
      {emergencyOpen && selectedEq && <div className="modal-overlay emergency-modal-overlay" role="dialog" aria-modal="true" onMouseDown={(event) => event.target === event.currentTarget && setEmergencyOpen(false)}>
        <form className="modal-content emergency-modal" onSubmit={createEmergencyMaintenance}>
          <div className="modal-header"><div><span className="emergency-kicker">{t("equipment.emergency.kicker")}</span><h2>{t("equipment.emergency.modalTitle")}</h2><p>{selectedEq.equipment_id} · {selectedEq.name}</p></div><button type="button" className="modal-close-button" onClick={() => setEmergencyOpen(false)} aria-label={t("common.close")}><Icons.Close /></button></div>
          <div className="modal-body">
            <div className="emergency-warning"><b>!</b><div><strong>{t("equipment.emergency.warningTitle")}</strong><span>{t("equipment.emergency.warningText")}</span></div></div>
            <div className="manual-declaration-badge"><b>{t("equipment.emergency.manualBadgeTitle")}</b><span>{t("equipment.emergency.manualBadgeText")}</span></div>
            <label className="emergency-field">{t("equipment.emergency.fields.title")}<input className="form-input-custom" required value={emergencyForm.title} onChange={(event) => setEmergencyForm({ ...emergencyForm, title: event.target.value })} /></label>
            <label className="emergency-field">{t("equipment.emergency.fields.dateTime")}<input type="datetime-local" className="form-input-custom" required value={emergencyForm.problem_occurred_at} onChange={(event) => setEmergencyForm({ ...emergencyForm, problem_occurred_at: event.target.value })} /></label>
            <label className="emergency-field">{t("equipment.emergency.fields.description")}<textarea className="form-input-custom" required autoFocus rows={5} placeholder={t("equipment.emergency.fields.descriptionPlaceholder")} value={emergencyForm.description} onChange={(event) => setEmergencyForm({ ...emergencyForm, description: event.target.value })} /></label>
            <label className="emergency-field">{t("equipment.emergency.fields.priority")}<select className="form-input-custom" value={emergencyForm.priority} onChange={(event) => setEmergencyForm({ ...emergencyForm, priority: event.target.value })}><option value="Critique">{localizedValue(t, "Critique")}</option><option value="Haute">{localizedValue(t, "Haute")}</option><option value="Moyenne">{localizedValue(t, "Moyenne")}</option></select></label>
          </div>
          <div className="modal-footer"><button type="button" className="btn btn-secondary" onClick={() => setEmergencyOpen(false)}>{t("common.cancel")}</button><button className="btn emergency-submit" disabled={emergencySaving || !emergencyForm.description.trim()}>{emergencySaving ? t("equipment.emergency.submitting") : t("equipment.emergency.submitButton")}</button></div>
        </form>
      </div>}
    </div>
  );
}
