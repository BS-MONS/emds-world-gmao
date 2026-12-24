import React, { useState } from "react";
import { useTranslation } from "react-i18next";
import { api } from "../services/api";
import { useApiResource } from "../hooks/useApiResource";
import { Icons } from "./Icons";

const EMPTY_FORM = {
  username: "",
  full_name: "",
  email: "",
  phone: "",
  password: "",
  role_id: "",
  email_otp_enabled: true,
};

const EMPTY_EDIT_FORM = {
  full_name: "",
  email: "",
  phone: "",
  role_id: "",
  email_otp_enabled: true,
  password: "",
};

function initials(name: string) {
  if (!name) return "?";
  const parts = name.trim().split(/\s+/);
  return ((parts[0]?.[0] || "") + (parts[1]?.[0] || "")).toUpperCase();
}

export default function UsersAdmin() {
  const { t } = useTranslation();
  const { data: users, loading, error, reload } = useApiResource(() => api.getUsers(), []);
  const { data: roles } = useApiResource(() => api.getRoles(), []);
  const currentUsername = api.getCurrentUser()?.username;

  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [formError, setFormError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [successMessage, setSuccessMessage] = useState("");

  const [editingUser, setEditingUser] = useState<any>(null);
  const [editForm, setEditForm] = useState({ ...EMPTY_EDIT_FORM });
  const [editError, setEditError] = useState("");
  const [editSubmitting, setEditSubmitting] = useState(false);

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    setFormError("");
    setSuccessMessage("");
    if (!form.role_id) {
      setFormError(t("users.roleRequired"));
      return;
    }
    setSubmitting(true);
    try {
      await api.createUser({
        username: form.username,
        full_name: form.full_name,
        email: form.email,
        phone: form.phone,
        password: form.password,
        role_id: Number(form.role_id),
        email_otp_enabled: form.email_otp_enabled,
      });
      setForm({ ...EMPTY_FORM });
      setSuccessMessage(t("users.createSuccess", { phone: form.phone }));
      reload();
    } catch (err) {
      setFormError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  function openEdit(u: any) {
    setEditingUser(u);
    setEditForm({
      full_name: u.full_name || "",
      email: u.email || "",
      phone: u.phone || "",
      role_id: u.role?.id ? String(u.role.id) : "",
      email_otp_enabled: !!u.email_otp_enabled,
      password: "",
    });
    setEditError("");
  }

  function closeEdit() {
    setEditingUser(null);
    setEditError("");
  }

  async function handleEditSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!editingUser) return;
    setEditError("");
    setEditSubmitting(true);
    try {
      const payload: Record<string, any> = {
        full_name: editForm.full_name,
        email: editForm.email,
        phone: editForm.phone,
        role_id: editForm.role_id ? Number(editForm.role_id) : undefined,
        email_otp_enabled: editForm.email_otp_enabled,
      };
      if (editForm.password) {
        payload.password = editForm.password;
      }
      await api.updateUser(editingUser.id, payload);
      closeEdit();
      reload();
    } catch (err) {
      setEditError((err as Error).message);
    } finally {
      setEditSubmitting(false);
    }
  }

  async function handleToggleAccess(u: any) {
    const isSelf = u.username === currentUsername;
    if (isSelf) return;
    const confirmMessage = u.is_active
      ? t("users.confirmRemoveAccess", { username: u.username })
      : t("users.confirmRestoreAccess", { username: u.username });
    if (!window.confirm(confirmMessage)) return;
    try {
      await api.updateUser(u.id, { is_active: !u.is_active });
      reload();
    } catch (err) {
      alert((err as Error).message);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <div className="chart-card">
        <div className="chart-header">
          <div>
            <span className="chart-title">{t("users.createTitle")}</span>
            <p style={{ fontSize: "0.8rem", color: "var(--text-secondary)", marginTop: "4px" }}>
              {t("users.createSubtitle")}
            </p>
          </div>
        </div>

        <form onSubmit={handleCreate} style={{ padding: "16px", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "16px" }}>
          <div className="form-group-custom">
            <label>{t("users.fieldUsername")}</label>
            <input
              type="text"
              className="form-input-custom"
              value={form.username}
              onChange={(e) => setForm({ ...form, username: e.target.value })}
              required
            />
          </div>

          <div className="form-group-custom">
            <label>{t("users.fieldFullName")}</label>
            <input
              type="text"
              className="form-input-custom"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              required
            />
          </div>

          <div className="form-group-custom">
            <label>{t("users.fieldEmail")}</label>
            <input
              type="email"
              className="form-input-custom"
              placeholder="name@example.com"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              required
            />
          </div>

          <div className="form-group-custom">
            <label>{t("users.fieldPhone")}</label>
            <input
              type="tel"
              className="form-input-custom"
              placeholder="+15551234567"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
              required={form.email_otp_enabled}
            />
          </div>

          <div className="form-group-custom">
            <label>{t("users.fieldPassword")}</label>
            <input
              type="password"
              className="form-input-custom"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              required
            />
          </div>

          <div className="form-group-custom">
            <label>{t("users.fieldRole")}</label>
            <select
              className="form-input-custom"
              value={form.role_id}
              onChange={(e) => setForm({ ...form, role_id: e.target.value })}
              required
            >
              <option value="">{t("users.selectRole")}</option>
              {(roles || []).map((role: any) => (
                <option key={role.id} value={role.id}>{role.name}</option>
              ))}
            </select>
          </div>

          <div className="form-group-custom" style={{ justifyContent: "center" }}>
            <label style={{ display: "flex", alignItems: "center", gap: "8px", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={form.email_otp_enabled}
                onChange={(e) => setForm({ ...form, email_otp_enabled: e.target.checked })}
              />
              {t("users.fieldEmailOtp")}
            </label>
          </div>

          <div style={{ gridColumn: "1 / -1", display: "flex", flexDirection: "column", gap: "10px" }}>
            {formError && (
              <div style={{ color: "var(--status-down)", fontSize: "0.8rem", background: "var(--status-down-bg)", padding: "8px", borderRadius: "6px" }}>
                {formError}
              </div>
            )}
            {successMessage && (
              <div style={{ color: "var(--status-running)", fontSize: "0.8rem" }}>
                {successMessage}
              </div>
            )}
            <button type="submit" className="btn btn-primary" disabled={submitting} style={{ alignSelf: "flex-start" }}>
              {submitting ? t("users.creating") : t("users.createButton")}
            </button>
          </div>
        </form>
      </div>

      <div className="chart-card">
        <div className="chart-header">
          <div>
            <span className="chart-title">{t("users.listTitle")}</span>
          </div>
        </div>

        {loading && <p style={{ padding: "16px", color: "var(--text-secondary)" }}>{t("users.loading")}</p>}
        {!loading && error && <p style={{ padding: "16px", color: "var(--status-down)" }}>{t("users.loadError")}</p>}

        {!loading && !error && users && users.length > 0 && (
          <div className="table-wrapper">
            <table className="custom-table" style={{ fontSize: "0.85rem" }}>
              <thead>
                <tr>
                  <th>{t("users.table.username")}</th>
                  <th>{t("users.table.email")}</th>
                  <th>{t("users.table.phone")}</th>
                  <th>{t("users.table.role")}</th>
                  <th>{t("users.table.emailOtp")}</th>
                  <th>{t("users.table.status")}</th>
                  <th style={{ textAlign: "right" }}>{t("users.table.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u: any) => {
                  const isSelf = u.username === currentUsername;
                  return (
                    <tr key={u.id}>
                      <td>
                        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                          <div className="user-avatar" style={{ width: "32px", height: "32px", fontSize: "0.75rem", flexShrink: 0 }}>
                            {initials(u.full_name || u.username)}
                          </div>
                          <div className="user-info">
                            <span className="user-name">{u.full_name || u.username}</span>
                            <span style={{ fontSize: "0.75rem", color: "var(--text-secondary)" }}>@{u.username}</span>
                          </div>
                        </div>
                      </td>
                      <td>{u.email || "-"}</td>
                      <td>{u.phone || <span style={{ color: "var(--text-secondary)" }}>-</span>}</td>
                      <td>
                        <span style={{
                          fontSize: "0.75rem", fontWeight: 600, padding: "3px 10px", borderRadius: "999px",
                          background: "var(--status-info-bg)", color: "var(--status-info)",
                        }}>
                          {u.role?.name || "-"}
                        </span>
                      </td>
                      <td>
                        <span style={{
                          fontSize: "0.75rem", fontWeight: 600, padding: "3px 10px", borderRadius: "999px",
                          background: u.email_otp_enabled ? "var(--status-running-bg)" : "var(--bg-hover)",
                          color: u.email_otp_enabled ? "var(--status-running)" : "var(--text-secondary)",
                        }}>
                          {u.email_otp_enabled ? t("users.enabled") : t("users.disabled")}
                        </span>
                      </td>
                      <td>
                        <span style={{
                          fontSize: "0.75rem", fontWeight: 600, padding: "3px 10px", borderRadius: "999px",
                          background: u.is_active ? "var(--status-running-bg)" : "var(--status-down-bg)",
                          color: u.is_active ? "var(--status-running)" : "var(--status-down)",
                        }}>
                          {u.is_active ? t("users.active") : t("users.inactive")}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: "flex", justifyContent: "flex-end", gap: "8px" }}>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ padding: "5px 10px", fontSize: "0.75rem", display: "flex", alignItems: "center", gap: "5px" }}
                            onClick={() => openEdit(u)}
                          >
                            <Icons.Edit size={14} />
                            {t("common.edit")}
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary"
                            disabled={isSelf}
                            title={isSelf ? t("users.cannotChangeSelf") : undefined}
                            style={{
                              padding: "5px 10px", fontSize: "0.75rem",
                              color: isSelf ? undefined : (u.is_active ? "var(--status-down)" : "var(--status-running)"),
                              opacity: isSelf ? 0.5 : 1,
                              cursor: isSelf ? "not-allowed" : "pointer",
                            }}
                            onClick={() => handleToggleAccess(u)}
                          >
                            {u.is_active ? t("users.removeAccess") : t("users.restoreAccess")}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {editingUser && (
        <div
          className="modal-overlay"
          role="dialog"
          aria-modal="true"
          onMouseDown={(event) => event.target === event.currentTarget && closeEdit()}
        >
          <form className="modal-content" onSubmit={handleEditSubmit} style={{ maxWidth: "520px" }}>
            <div className="modal-header">
              <div>
                <h2 style={{ margin: 0, fontSize: "1.1rem" }}>{t("users.editTitle")}</h2>
                <p style={{ margin: "4px 0 0", fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                  @{editingUser.username}
                </p>
              </div>
              <button type="button" className="modal-close-button" onClick={closeEdit} aria-label={t("common.close")}>
                <Icons.Close />
              </button>
            </div>
            <div className="modal-body" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "16px" }}>
              <div className="form-group-custom">
                <label>{t("users.fieldFullName")}</label>
                <input
                  type="text"
                  className="form-input-custom"
                  value={editForm.full_name}
                  onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
                  required
                />
              </div>
              <div className="form-group-custom">
                <label>{t("users.fieldEmail")}</label>
                <input
                  type="email"
                  className="form-input-custom"
                  value={editForm.email}
                  onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
                  required
                />
              </div>
              <div className="form-group-custom">
                <label>{t("users.fieldPhone")}</label>
                <input
                  type="tel"
                  className="form-input-custom"
                  placeholder="+15551234567"
                  value={editForm.phone}
                  onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
                />
              </div>
              <div className="form-group-custom">
                <label>{t("users.fieldRole")}</label>
                <select
                  className="form-input-custom"
                  value={editForm.role_id}
                  onChange={(e) => setEditForm({ ...editForm, role_id: e.target.value })}
                  required
                >
                  <option value="">{t("users.selectRole")}</option>
                  {(roles || []).map((role: any) => (
                    <option key={role.id} value={role.id}>{role.name}</option>
                  ))}
                </select>
              </div>
              <div className="form-group-custom">
                <label>{t("users.fieldNewPassword")}</label>
                <input
                  type="password"
                  className="form-input-custom"
                  placeholder={t("users.fieldNewPasswordHint")}
                  value={editForm.password}
                  onChange={(e) => setEditForm({ ...editForm, password: e.target.value })}
                />
              </div>
              <div className="form-group-custom" style={{ justifyContent: "center" }}>
                <label style={{ display: "flex", alignItems: "center", gap: "8px", cursor: "pointer" }}>
                  <input
                    type="checkbox"
                    checked={editForm.email_otp_enabled}
                    onChange={(e) => setEditForm({ ...editForm, email_otp_enabled: e.target.checked })}
                  />
                  {t("users.fieldEmailOtp")}
                </label>
              </div>
              {editError && (
                <div style={{ gridColumn: "1 / -1", color: "var(--status-down)", fontSize: "0.8rem", background: "var(--status-down-bg)", padding: "8px", borderRadius: "6px" }}>
                  {editError}
                </div>
              )}
            </div>
            <div className="modal-footer">
              <button type="button" className="btn btn-secondary" onClick={closeEdit}>
                {t("common.cancel")}
              </button>
              <button type="submit" className="btn btn-primary" disabled={editSubmitting}>
                {editSubmitting ? t("users.savingChanges") : t("common.save")}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
