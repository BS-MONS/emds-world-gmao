import React, { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { Icons } from "./Icons";
import { useCurrentUserRole } from "../hooks/useCurrentUserRole";

const EMPTY_SUPPLIER_FORM = {
  name: "",
  address: "",
  contact_name: "",
  email: "",
  phone: "",
  website: "",
  delivery_time: 7,
  rating: 5.0
};

function formatMoney(value: number) {
  return `${(value || 0).toLocaleString("fr-FR")} EUR`;
}

function formatRating(value: number) {
  return `${Number(value || 0).toFixed(1)}/5`;
}

export default function Suppliers() {
  const { t } = useTranslation();
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [purchaseOrders, setPurchaseOrders] = useState<any[]>([]);
  const activeRole = useCurrentUserRole();
  const [view, setView] = useState<"list" | "create" | "edit">("list");
  const [selectedSup, setSelectedSup] = useState<any>(null);
  const [form, setForm] = useState<any>({ ...EMPTY_SUPPLIER_FORM });
  const [search, setSearch] = useState("");
  const [activityFilter, setActivityFilter] = useState<"all" | "active" | "inactive">("all");

  useEffect(() => {
    async function loadSuppliers() {
      try {
        const [supData, poData] = await Promise.all([
          api.getSuppliers(),
          api.getPurchaseOrders(),
        ]);
        setSuppliers(supData);
        setPurchaseOrders(poData);
      } catch (e) {
        console.error(e);
      }
    }
    loadSuppliers();
  }, []);

  const getSupplierStats = (supplierId: number) => {
    const supPos = purchaseOrders.filter(po => po.supplier_id === supplierId);
    const totalOrders = supPos.length;
    const totalSpent = supPos.reduce((acc, current) => acc + (current.total_amount || 0), 0);
    const lastPurchaseDate = supPos.length > 0 ? new Date(supPos[0].order_date).toLocaleDateString("fr-FR") : t("suppliers.noPurchase");

    return {
      totalOrders,
      totalSpent,
      lastPurchaseDate
    };
  };

  const showEditActions = activeRole !== "Technicien";
  const suppliersWithContact = suppliers.filter((sup) => sup.email || sup.phone || sup.website).length;
  const activeSuppliers = suppliers.filter((sup) => {
    const stats = sup.orders_count !== undefined ? { totalOrders: sup.orders_count || 0 } : getSupplierStats(sup.id);
    return stats.totalOrders > 0;
  }).length;
  const totalSpent = suppliers.reduce((sum, sup) => {
    const stats = sup.orders_count !== undefined ? { totalSpent: sup.total_spent || 0 } : getSupplierStats(sup.id);
    return sum + (stats.totalSpent || 0);
  }, 0);
  const filteredSuppliers = suppliers.filter((sup) => {
    const stats = sup.orders_count !== undefined ? { totalOrders: sup.orders_count || 0 } : getSupplierStats(sup.id);
    const matchesSearch = [sup.name, sup.address, sup.contact_name, sup.email, sup.phone]
      .some((value) => String(value || "").toLowerCase().includes(search.toLowerCase()));
    const matchesActivity = activityFilter === "all" || (activityFilter === "active" ? stats.totalOrders > 0 : stats.totalOrders === 0);
    return matchesSearch && matchesActivity;
  });

  function startCreate() {
    setForm({ ...EMPTY_SUPPLIER_FORM });
    setView("create");
  }

  function startEdit(sup: any) {
    setSelectedSup(sup);
    setForm({
      name: sup.name || "",
      address: sup.address || "",
      contact_name: sup.contact_name || "",
      email: sup.email || "",
      phone: sup.phone || "",
      website: sup.website || "",
      delivery_time: sup.delivery_time ?? 7,
      rating: sup.rating ?? 5.0
    });
    setView("edit");
  }

  async function handleSave(event: React.FormEvent) {
    event.preventDefault();
    try {
      if (view === "edit") {
        await api.updateSupplier(selectedSup.id, form);
      } else {
        await api.createSupplier(form);
      }
      setForm({ ...EMPTY_SUPPLIER_FORM });
      setView("list");

      const supData = await api.getSuppliers();
      setSuppliers(supData);
    } catch (error) {
      alert((error as Error).message);
    }
  }

  return (
    <div className="machine-register supplier-register" style={{ width: "100%" }}>
      <div className="machine-toolbar">
        <div className="machine-tabs">
          <button className={`btn ${view === "list" ? "btn-primary" : "btn-secondary"}`} onClick={() => setView("list")}>
            {t("suppliers.tabList")}
          </button>
        </div>
        {view === "list" && <span className="machine-count">{t("suppliers.supplierCount", { count: suppliers.length })}</span>}
      </div>

      {view === "list" && (
        <>
          <header className="supplier-hero">
            <div><span>{t("suppliers.kicker")}</span><h2>{t("suppliers.title")}</h2><p>{t("suppliers.subtitle")}</p></div>
            {showEditActions && <button className="btn btn-primary" onClick={startCreate}><Icons.Plus /> {t("suppliers.newSupplier")}</button>}
          </header>

          <div className="supplier-insights">
            <div className="supplier-metric supplier-metric-cyan">
              <i><Icons.Suppliers size={20} /></i>
              <span className="supplier-metric-label">{t("suppliers.metricReferenced")}</span>
              <strong>{suppliers.length}</strong>
            </div>
            <div className="supplier-metric supplier-metric-violet">
              <i><Icons.AuditLogs size={20} /></i>
              <span className="supplier-metric-label">{t("suppliers.metricContactsAvailable")}</span>
              <strong>{suppliersWithContact}</strong>
            </div>
            <div className="supplier-metric supplier-metric-amber">
              <i><Icons.Inventory size={20} /></i>
              <span className="supplier-metric-label">{t("suppliers.metricWithOrders")}</span>
              <strong>{activeSuppliers}</strong>
            </div>
            <div className="supplier-metric supplier-metric-green">
              <i><Icons.IoT size={20} /></i>
              <span className="supplier-metric-label">{t("suppliers.metricTrackedSpend")}</span>
              <strong>{formatMoney(totalSpent)}</strong>
            </div>
          </div>

          <div className="supplier-directory-head">
            <div><h3>{t("suppliers.directoryTitle")}</h3><span>{t("suppliers.partnerCount", { count: filteredSuppliers.length })}</span></div>
            <div className="supplier-directory-filters">
              <div className="supplier-search"><Icons.Search size={17} /><input placeholder={t("suppliers.searchPlaceholder")} value={search} onChange={(event) => setSearch(event.target.value)} /></div>
              <select value={activityFilter} onChange={(event) => setActivityFilter(event.target.value as any)}><option value="all">{t("suppliers.filterAll")}</option><option value="active">{t("suppliers.filterActive")}</option><option value="inactive">{t("suppliers.filterInactive")}</option></select>
            </div>
          </div>

          <div className="supplier-directory-grid">
                {filteredSuppliers.map((sup) => {
                  const stats = sup.orders_count !== undefined ? {
                    totalOrders: sup.orders_count,
                    totalSpent: sup.total_spent || 0,
                    lastPurchaseDate: sup.last_purchase ? new Date(sup.last_purchase).toLocaleDateString("fr-FR") : t("suppliers.noPurchase")
                  } : getSupplierStats(sup.id);
                  const hasOrders = stats.totalOrders > 0;

                  return <article className="supplier-card" key={sup.id}>
                        <div className="supplier-card-head">
                          <div className="supplier-avatar">{String(sup.name || "?").slice(0, 2).toUpperCase()}</div>
                          <div><div className="supplier-name">{sup.name}</div><span className="supplier-rating">★ {formatRating(sup.rating)}</span></div>
                          {showEditActions && <button className="supplier-edit-button" title={t("suppliers.edit")} onClick={() => startEdit(sup)}><Icons.Edit size={15} /></button>}
                        </div>
                        <p className="supplier-address">{sup.address || t("suppliers.addressMissing")}</p>
                        <div className="supplier-contact-card">
                          <strong>{sup.contact_name || t("suppliers.contactMissing")}</strong>
                          <a href={sup.email ? `mailto:${sup.email}` : undefined}>{sup.email || t("suppliers.emailMissing")}</a>
                          <a href={sup.phone ? `tel:${sup.phone}` : undefined}>{sup.phone || t("suppliers.phoneMissing")}</a>
                        </div>
                        <div className="supplier-card-stats">
                          <div><span>{t("suppliers.averageLeadTime")}</span><strong>{sup.delivery_time || 0} {t("suppliers.daysUnit")}</strong></div>
                          <div><span>{t("suppliers.orders")}</span><strong>{stats.totalOrders}</strong></div>
                          <div><span>{t("suppliers.spending")}</span><strong className={hasOrders ? "supplier-amount" : ""}>{formatMoney(stats.totalSpent)}</strong></div>
                        </div>
                        <div className="supplier-card-foot">
                          <span>{t("suppliers.lastPurchase", { date: stats.lastPurchaseDate })}</span>
                          {sup.website ? <a href={sup.website} target="_blank" rel="noreferrer">{t("suppliers.visitSite")} ↗</a> : <span>{t("suppliers.siteMissing")}</span>}
                        </div>
                    </article>;
                })}
            {!filteredSuppliers.length && <div className="supplier-empty">{t("suppliers.emptySearch")}</div>}
          </div>
        </>
      )}

      {(view === "create" || view === "edit") && (
        <form className="machine-create" onSubmit={handleSave}>
          <div className="section-title">
            <h2>{view === "edit" ? t("suppliers.editSupplierTitle") : t("suppliers.newSupplierTitle")}</h2>
          </div>
          <div className="machine-form-grid">
            <label>
              {t("suppliers.fieldCompanyName")}
              <input
                className="form-input-custom"
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldAddress")}
              <input
                className="form-input-custom"
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldContactName")}
              <input
                className="form-input-custom"
                value={form.contact_name}
                onChange={(e) => setForm({ ...form, contact_name: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldEmail")}
              <input
                type="email"
                className="form-input-custom"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldPhone")}
              <input
                className="form-input-custom"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldWebsite")}
              <input
                type="url"
                className="form-input-custom"
                placeholder="https://example.com"
                value={form.website}
                onChange={(e) => setForm({ ...form, website: e.target.value })}
              />
            </label>
            <label>
              {t("suppliers.fieldDeliveryTime")}
              <input
                type="number"
                min="0"
                className="form-input-custom"
                value={form.delivery_time}
                onChange={(e) => setForm({ ...form, delivery_time: Number(e.target.value) })}
              />
            </label>
            <label>
              {t("suppliers.fieldRating")}
              <input
                type="number"
                min="0"
                max="5"
                step="0.1"
                className="form-input-custom"
                value={form.rating}
                onChange={(e) => setForm({ ...form, rating: Number(e.target.value) })}
              />
            </label>
          </div>
          <div className="form-actions">
            <button type="button" className="btn btn-secondary" onClick={() => setView("list")}>
              {t("suppliers.cancel")}
            </button>
            <button className="btn btn-primary">
              {t("suppliers.save")}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
