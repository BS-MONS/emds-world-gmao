import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";
import { statusToClass, localizedValue, localeFor } from "../utils/status";
import { useCurrentUserRole } from "../hooks/useCurrentUserRole";
import { useTranslatedTexts } from "../hooks/useTranslatedText";

const workflow = ["Besoin", "Approbation", "Commandé", "Livré", "Installé"];

export default function Inventory() {
  const { t, i18n } = useTranslation();
  const [parts, setParts] = useState<any[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<any[]>([]);
  const [activeTab, setActiveTab] = useState<"stock" | "purchases">("stock");
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [stockFilter, setStockFilter] = useState<"all" | "low" | "available">("all");
  const [stockView, setStockView] = useState<"cards" | "list">(() => localStorage.getItem("gmao_stock_view") === "list" ? "list" : "cards");
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [partModalOpen, setPartModalOpen] = useState(false);
  const [partSaving, setPartSaving] = useState(false);
  const [partForm, setPartForm] = useState<any>({ code: "", name: "", description: "", location: "", quantity: 0, min_stock: 5, max_stock: 100, price: 0, lead_time: 5, supplier_id: "" });
  const [loadError, setLoadError] = useState<string | null>(null);
  const [partsDisplayLimit, setPartsDisplayLimit] = useState(80);
  const [ordersDisplayLimit, setOrdersDisplayLimit] = useState(80);
  const activeRole = useCurrentUserRole();

  const loadData = async () => {
    try {
      const [partsData, poData, supplierData] = await Promise.all([api.getSpareParts(), api.getPurchaseOrders(), api.getSuppliers()]);
      setParts(partsData);
      setPurchaseOrders(poData);
      setSuppliers(supplierData);
      setLoadError(null);
    } catch (error) {
      console.error(error);
      setLoadError(t("inventory.loadError"));
    }
  };

  useEffect(() => { loadData(); }, []);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(search), 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => { setPartsDisplayLimit(80); }, [debouncedSearch, stockFilter]);

  const handleStockUpdate = async (partId: number, currentQty: number, offset: number) => {
    try {
      await api.updateStock(partId, Math.max(0, currentQty + offset));
      loadData();
    } catch (error) { alert(t("inventory.errorUpdate", { message: (error as Error).message })); }
  };

  const handleDeletePart = async (partId: number) => {
    if (!window.confirm(t("inventory.confirmDeletePart"))) return;
    try {
      await api.deleteSparePart(partId);
      loadData();
    } catch (error) { alert((error as Error).message); }
  };

  const handlePoStatusUpdate = async (poId: number, newStatus: string) => {
    try {
      await api.updatePurchaseOrderStatus(poId, newStatus);
      loadData();
    } catch (error) { alert(t("inventory.errorStatus", { message: (error as Error).message })); }
  };

  const handleCreatePart = async (event: FormEvent) => {
    event.preventDefault();
    if (Number(partForm.max_stock) < Number(partForm.min_stock)) return alert(t("inventory.errorMaxStock"));
    setPartSaving(true);
    try {
      await api.createSparePart({ ...partForm, code: partForm.code.trim().toUpperCase(), name: partForm.name.trim(), description: partForm.description.trim() || null, location: partForm.location.trim() || null, quantity: Number(partForm.quantity), min_stock: Number(partForm.min_stock), max_stock: Number(partForm.max_stock), price: Number(partForm.price), lead_time: Number(partForm.lead_time), supplier_id: partForm.supplier_id ? Number(partForm.supplier_id) : null });
      setPartForm({ code: "", name: "", description: "", location: "", quantity: 0, min_stock: 5, max_stock: 100, price: 0, lead_time: 5, supplier_id: "" });
      setPartModalOpen(false);
      await loadData();
    } catch (error) { alert((error as Error).message); }
    finally { setPartSaving(false); }
  };

  const lowStock = useMemo(() => parts.filter((part) => part.quantity <= part.min_stock), [parts]);
  const stockValue = useMemo(() => parts.reduce((sum, part) => sum + (part.quantity || 0) * (part.price || 0), 0), [parts]);
  const pendingOrders = useMemo(() => purchaseOrders.filter((order) => !["Livré", "Installé"].includes(order.status)), [purchaseOrders]);
  const filteredParts = useMemo(() => parts.filter((part) => {
    const matchesSearch = [part.code, part.name, part.description, part.location, part.supplier?.name]
      .some((value) => String(value || "").toLowerCase().includes(debouncedSearch.toLowerCase()));
    const isLow = part.quantity <= part.min_stock;
    return matchesSearch && (stockFilter === "all" || (stockFilter === "low" ? isLow : !isLow));
  }), [parts, debouncedSearch, stockFilter]);

  const descriptionsToTranslate = useMemo(() => filteredParts.map((part) => part.description), [filteredParts]);
  const translatedDescriptions = useTranslatedTexts(descriptionsToTranslate);
  const tr = (text?: string | null) => (text ? translatedDescriptions[text] || text : "");
  const displayedParts = useMemo(() => filteredParts.slice(0, partsDisplayLimit), [filteredParts, partsDisplayLimit]);
  const displayedOrders = useMemo(() => purchaseOrders.slice(0, ordersDisplayLimit), [purchaseOrders, ordersDisplayLimit]);

  function nextAction(order: any) {
    if (order.status === "Besoin") return [t("inventory.nextActionRequestApproval"), "Approbation"];
    if (order.status === "Approbation" && (activeRole === "Admin" || activeRole === "Responsable Maintenance")) return [t("inventory.nextActionApproveOrder"), "Commandé"];
    if (order.status === "Commandé") return [t("inventory.nextActionValidateReceipt"), "Livré"];
    if (order.status === "Livré") return [t("inventory.nextActionMarkInstalled"), "Installé"];
    return null;
  }

  function changeStockView(view: "cards" | "list") {
    setStockView(view);
    localStorage.setItem("gmao_stock_view", view);
  }

  return <div className="inventory-page">
    <header className="inventory-hero">
      <div><span>{t("inventory.kicker")}</span><h2>{t("inventory.title")}</h2><p>{t("inventory.subtitle")}</p></div>
      <div className="inventory-hero-icon"><Icons.Inventory size={36} /></div>
    </header>

    {loadError && <div className="data-load-error" role="alert">{loadError}</div>}

    <div className="inventory-kpis">
      <div><i className="cyan"><Icons.Inventory /></i><span>{t("inventory.kpiPartsInStock")}</span><strong>{parts.length}</strong></div>
      <div><i className="red"><Icons.Warning /></i><span>{t("inventory.kpiLowStockAlerts")}</span><strong>{lowStock.length}</strong></div>
      <div><i className="green"><Icons.IoT /></i><span>{t("inventory.kpiStockValue")}</span><strong>{stockValue.toLocaleString(localeFor(i18n.language), { maximumFractionDigits: 0 })} EUR</strong></div>
      <div><i className="violet"><Icons.AuditLogs /></i><span>{t("inventory.kpiPendingOrders")}</span><strong>{pendingOrders.length}</strong></div>
    </div>

    <div className="inventory-tabs">
      <button className={activeTab === "stock" ? "active" : ""} onClick={() => setActiveTab("stock")}><Icons.Inventory size={17} /><span>{t("inventory.tabStock")}</span><b>{parts.length}</b></button>
      <button className={activeTab === "purchases" ? "active" : ""} onClick={() => setActiveTab("purchases")}><Icons.Suppliers size={17} /><span>{t("inventory.tabPurchases")}</span><b>{purchaseOrders.length}</b></button>
    </div>

    {activeTab === "stock" && <>
      <div className="inventory-directory-head">
        <div><h3>{t("inventory.catalogTitle")}</h3><span>{t("inventory.catalogCount", { count: filteredParts.length })}</span></div>
        <div className="inventory-filters">
          <div><Icons.Search size={17} /><input placeholder={t("inventory.searchPlaceholder")} value={search} onChange={(event) => setSearch(event.target.value)} /></div>
          <select value={stockFilter} onChange={(event) => setStockFilter(event.target.value as any)}><option value="all">{t("inventory.filterAll")}</option><option value="low">{t("inventory.filterLow")}</option><option value="available">{t("inventory.filterAvailable")}</option></select>
          <div className="view-switcher inventory-view-switcher" aria-label={t("inventory.viewModeLabel")}><button className={stockView === "cards" ? "active" : ""} onClick={() => changeStockView("cards")}>▦ {t("inventory.viewCards")}</button><button className={stockView === "list" ? "active" : ""} onClick={() => changeStockView("list")}>☷ {t("inventory.viewList")}</button></div>
          {activeRole !== "Technicien" && <button className="btn btn-primary inventory-add-part" onClick={() => setPartModalOpen(true)}><Icons.Plus size={17} /> {t("inventory.addPart")}</button>}
        </div>
      </div>
      {stockView === "cards" && <div className="inventory-part-grid">{displayedParts.map((part) => {
        const isLow = part.quantity <= part.min_stock;
        const fill = Math.min(100, Math.round((part.quantity / Math.max(part.max_stock, 1)) * 100));
        return <article className={`inventory-part-card ${isLow ? "is-low" : ""}`} key={part.id}>
          <div className="part-card-head"><div className="part-card-icon"><Icons.Inventory size={21} /></div><div><span>{part.code}</span><h3>{part.name}</h3></div><b className={isLow ? "low" : "ok"}>{isLow ? t("inventory.statusLow") : t("inventory.statusAvailable")}</b>{activeRole !== "Technicien" && <button type="button" className="part-card-delete" aria-label={t("inventory.deletePart")} title={t("inventory.deletePart")} onClick={() => handleDeletePart(part.id)}><Icons.Close size={15} /></button>}</div>
          <p>{tr(part.description) || t("inventory.descriptionMissing")}</p>
          <div className="part-card-meta"><div><span>{t("inventory.locationLabel")}</span><strong>{part.location || t("inventory.locationMissing")}</strong></div><div><span>{t("inventory.supplierLabel")}</span><strong>{part.supplier?.name || t("inventory.supplierUnknown")}</strong></div><div><span>{t("inventory.unitPriceLabel")}</span><strong>{Number(part.price || 0).toFixed(2)} EUR</strong></div><div><span>{t("inventory.leadTimeLabel")}</span><strong>{part.lead_time || 0} {t("inventory.daysUnit")}</strong></div></div>
          <div className="part-stock-level"><div><span>{t("inventory.stockLevelLabel")}</span><strong>{part.quantity} <small>/ {part.max_stock}</small></strong></div><div className="stock-progress"><i style={{ width: `${fill}%` }}></i></div><small>{t("inventory.alertThresholdLabel", { value: part.min_stock })}</small></div>
          <div className="part-adjust"><span>{t("inventory.adjustQuantityLabel")}</span><div><button onClick={() => handleStockUpdate(part.id, part.quantity, -1)}>−</button><strong>{part.quantity}</strong><button onClick={() => handleStockUpdate(part.id, part.quantity, 1)}>+</button></div></div>
        </article>;
      })}</div>}
      {stockView === "list" && <div className="inventory-list-view"><div className="inventory-list-head"><span>{t("inventory.listPiece")}</span><span>{t("inventory.locationLabel")}</span><span>{t("inventory.supplierLabel")}</span><span>{t("inventory.listPrice")}</span><span>{t("inventory.listStock")}</span><span>{t("inventory.listThreshold")}</span><span>{t("inventory.listStatus")}</span><span>{t("inventory.listAdjust")}</span>{activeRole !== "Technicien" && <span></span>}</div>{displayedParts.map((part) => { const isLow = part.quantity <= part.min_stock; return <div className={`inventory-list-row ${isLow ? "is-low" : ""}`} key={part.id}><span><b>{part.code}</b><strong>{part.name}</strong></span><span>{part.location || t("inventory.locationMissing")}</span><span>{part.supplier?.name || t("inventory.supplierUnknown")}</span><span>{Number(part.price || 0).toFixed(2)} EUR</span><span><strong>{part.quantity}</strong> / {part.max_stock}</span><span>{part.min_stock}</span><span><i className={isLow ? "low" : "ok"}>{isLow ? t("inventory.statusLow") : t("inventory.statusAvailable")}</i></span><span className="inventory-list-adjust"><button onClick={() => handleStockUpdate(part.id, part.quantity, -1)}>−</button><b>{part.quantity}</b><button onClick={() => handleStockUpdate(part.id, part.quantity, 1)}>+</button></span>{activeRole !== "Technicien" && <span><button type="button" className="part-list-delete" aria-label={t("inventory.deletePart")} title={t("inventory.deletePart")} onClick={() => handleDeletePart(part.id)}><Icons.Close size={15} /></button></span>}</div>; })}</div>}
      {displayedParts.length < filteredParts.length && <div className="work-order-load-more"><span>{t("inventory.partsRemaining", { count: filteredParts.length - displayedParts.length })}</span><button className="btn btn-secondary" onClick={() => setPartsDisplayLimit((limit) => limit + 80)}>{t("inventory.loadMore80")}</button><button className="btn btn-primary" onClick={() => setPartsDisplayLimit(filteredParts.length)}>{t("inventory.showAll")}</button></div>}
    </>}

    {activeTab === "purchases" && <div className="purchase-workspace">
      <div className="inventory-directory-head"><div><h3>{t("inventory.ordersTrackingTitle")}</h3><span>{t("inventory.ordersCount", { count: purchaseOrders.length })}</span></div></div>
      {displayedOrders.map((order) => {
        const currentIndex = workflow.indexOf(order.status);
        const action = nextAction(order);
        return <article className="purchase-card" key={order.id}>
          <div className="purchase-card-head"><div><span>{t("inventory.orderNumberLabel", { number: order.order_number })}</span><h3>{order.supplier?.name || t("inventory.supplierNotSet")}</h3></div><div><span className={`eq-status-badge status-badge-${statusToClass(order.status)}`}>{localizedValue(t, order.status)}</span><strong>{Number(order.total_amount || 0).toLocaleString(localeFor(i18n.language))} EUR</strong></div></div>
          <div className="purchase-flow">{workflow.map((step, index) => <div className={index <= currentIndex ? "done" : ""} key={step}><i>{index < currentIndex ? "✓" : index + 1}</i><span>{step}</span></div>)}</div>
          <div className="purchase-items">{order.items.map((item: any) => <div key={item.id}><span>{item.spare_part?.name} <small>{item.spare_part?.code}</small></span><strong>{item.quantity} × {item.unit_price} EUR</strong></div>)}</div>
          <div className="purchase-card-foot"><span>{t("inventory.itemsCount", { count: order.items.length })}</span>{activeRole !== "Technicien" && action && <button className="btn btn-primary" onClick={() => handlePoStatusUpdate(order.id, action[1])}>{action[0]} →</button>}</div>
        </article>;
      })}
      {displayedOrders.length < purchaseOrders.length && <div className="work-order-load-more"><span>{t("inventory.ordersRemaining", { count: purchaseOrders.length - displayedOrders.length })}</span><button className="btn btn-secondary" onClick={() => setOrdersDisplayLimit((limit) => limit + 80)}>{t("inventory.loadMore80")}</button><button className="btn btn-primary" onClick={() => setOrdersDisplayLimit(purchaseOrders.length)}>{t("inventory.showAll")}</button></div>}
      {!purchaseOrders.length && <div className="supplier-empty">{t("inventory.noPurchaseOrders")}</div>}
    </div>}
    {partModalOpen && <div className="modal-overlay" role="dialog" aria-modal="true" onMouseDown={(event) => event.target === event.currentTarget && setPartModalOpen(false)}>
      <form className="modal-content part-create-modal" onSubmit={handleCreatePart}>
        <div className="modal-header"><div><span className="part-modal-kicker">{t("inventory.newPartKicker")}</span><h2>{t("inventory.addPartModalTitle")}</h2><p>{t("inventory.addPartModalSubtitle")}</p></div><button type="button" className="modal-close-button" onClick={() => setPartModalOpen(false)}><Icons.Close /></button></div>
        <div className="modal-body part-create-grid">
          <label>{t("inventory.fieldPartCode")}<input className="form-input-custom" required placeholder={t("inventory.fieldPartCodePlaceholder")} value={partForm.code} onChange={(event) => setPartForm({ ...partForm, code: event.target.value })} /></label>
          <label>{t("inventory.fieldPartName")}<input className="form-input-custom" required placeholder={t("inventory.fieldPartNamePlaceholder")} value={partForm.name} onChange={(event) => setPartForm({ ...partForm, name: event.target.value })} /></label>
          <label className="part-field-wide">{t("inventory.fieldDescription")}<textarea className="form-input-custom" rows={3} value={partForm.description} onChange={(event) => setPartForm({ ...partForm, description: event.target.value })} /></label>
          <label>{t("inventory.fieldLocation")}<input className="form-input-custom" placeholder={t("inventory.fieldLocationPlaceholder")} value={partForm.location} onChange={(event) => setPartForm({ ...partForm, location: event.target.value })} /></label>
          <label>{t("inventory.fieldSupplier")}<select className="form-input-custom" value={partForm.supplier_id} onChange={(event) => setPartForm({ ...partForm, supplier_id: event.target.value })}><option value="">{t("inventory.fieldSupplierNotSet")}</option>{suppliers.map((supplier) => <option key={supplier.id} value={supplier.id}>{supplier.name}</option>)}</select></label>
          <label>{t("inventory.fieldInitialQuantity")}<input className="form-input-custom" type="number" min="0" required value={partForm.quantity} onChange={(event) => setPartForm({ ...partForm, quantity: event.target.value })} /></label>
          <label>{t("inventory.fieldAlertThreshold")}<input className="form-input-custom" type="number" min="0" required value={partForm.min_stock} onChange={(event) => setPartForm({ ...partForm, min_stock: event.target.value })} /></label>
          <label>{t("inventory.fieldMaxStock")}<input className="form-input-custom" type="number" min="1" required value={partForm.max_stock} onChange={(event) => setPartForm({ ...partForm, max_stock: event.target.value })} /></label>
          <label>{t("inventory.fieldUnitPrice")}<input className="form-input-custom" type="number" min="0" step="0.01" required value={partForm.price} onChange={(event) => setPartForm({ ...partForm, price: event.target.value })} /></label>
          <label>{t("inventory.fieldLeadTime")}<input className="form-input-custom" type="number" min="0" required value={partForm.lead_time} onChange={(event) => setPartForm({ ...partForm, lead_time: event.target.value })} /></label>
        </div>
        <div className="modal-footer"><button type="button" className="btn btn-secondary" onClick={() => setPartModalOpen(false)}>{t("inventory.cancel")}</button><button className="btn btn-primary" disabled={partSaving}>{partSaving ? t("inventory.saving") : t("inventory.addToStock")}</button></div>
      </form>
    </div>}
  </div>;
}
