import React, { Suspense, lazy, useState, useEffect, useCallback } from "react";
import { useTranslation } from "react-i18next";
import { api } from "./services/api";
import { Icons } from "./components/Icons";
import emdsWorldLogo from "./assets/branding/emds-world-logo.png";

const Dashboard = lazy(() => import("./components/Dashboard"));
const FactoryMap = lazy(() => import("./components/FactoryMap"));
const Calendar = lazy(() => import("./components/Calendar"));
const Equipment = lazy(() => import("./components/Equipment"));
const Maintenance = lazy(() => import("./components/Maintenance"));
const Inventory = lazy(() => import("./components/Inventory"));
const Suppliers = lazy(() => import("./components/Suppliers"));
const AuditLogs = lazy(() => import("./components/AuditLogs"));
const IoTSimulator = lazy(() => import("./components/IoTSimulator"));
const Reports = lazy(() => import("./components/Reports"));
const UsersAdmin = lazy(() => import("./components/UsersAdmin"));
const MaintenanceBot = lazy(() => import("./components/MaintenanceBot"));

type ActivePage =
  | "dashboard"
  | "map"
  | "calendar"
  | "equipment"
  | "maintenance"
  | "inventory"
  | "suppliers"
  | "audit"
  | "reports"
  | "users"
  | "iot";

export default function App() {
  const { t } = useTranslation();
  const [showSplash, setShowSplash] = useState(true);
  const [splashLeaving, setSplashLeaving] = useState(false);
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<any>(null);
  const [activePage, setActivePage] = useState<ActivePage>(() => {
    return (localStorage.getItem("gmao_active_page") as ActivePage) || "dashboard";
  });
  
  // Navigation overrides for nested links
  const [selectedEquipmentCode, setSelectedEquipmentCode] = useState<string>("");
  const [selectedWorkOrderId, setSelectedWorkOrderId] = useState<number | undefined>(undefined);
  const clearSelectedCode = useCallback(() => setSelectedEquipmentCode(""), []);
  const clearSelectedWorkOrder = useCallback(() => setSelectedWorkOrderId(undefined), []);

  // Reload trigger
  const [refreshTrigger, setRefreshTrigger] = useState(false);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [showNotifications, setShowNotifications] = useState(false);
  const [globalQuery, setGlobalQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);

  // Login form states
  const [usernameInput, setUsernameInput] = useState("manager"); // default to manager for quick preview
  const [passwordInput, setPasswordInput] = useState("manager");
  const [loginError, setLoginError] = useState("");
  const [customLogin, setCustomLogin] = useState(false); // real accounts created by the admin, not the 4 demo profiles

  // Email OTP login step (shown after password is accepted for accounts with email_otp_enabled)
  const [otpUsername, setOtpUsername] = useState<string | null>(null);
  const [otpEmailHint, setOtpEmailHint] = useState("");
  const [otpInput, setOtpInput] = useState("");
  const [otpError, setOtpError] = useState("");
  const [otpSubmitting, setOtpSubmitting] = useState(false);
  const [otpResendMessage, setOtpResendMessage] = useState("");

  const [theme, setTheme] = useState<"dark" | "light">(() => {
    return (localStorage.getItem("gmao_theme") as "dark" | "light") || "dark";
  });

  type Palette = "cyan" | "amber" | "indigo" | "copper";
  const [palette] = useState<Palette>(() => {
    return (localStorage.getItem("gmao_palette") as Palette) || "cyan";
  });

  useEffect(() => {
    if (theme === "light") {
      document.body.classList.add("light-theme");
    } else {
      document.body.classList.remove("light-theme");
    }
    localStorage.setItem("gmao_theme", theme);
  }, [theme]);

  useEffect(() => {
    document.body.classList.remove("palette-amber", "palette-indigo", "palette-copper");
    if (palette !== "cyan") {
      document.body.classList.add(`palette-${palette}`);
    }
    localStorage.setItem("gmao_palette", palette);
  }, [palette]);

  useEffect(() => {
    localStorage.setItem("gmao_active_page", activePage);
  }, [activePage]);

  const triggerRefresh = () => {
    setRefreshTrigger(prev => !prev);
  };

  const loadNotifications = async () => {
    try {
      const notes = await api.getNotifications();
      setNotifications(notes);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    const leaveTimer = setTimeout(() => setSplashLeaving(true), 1100);
    const hideTimer = setTimeout(() => setShowSplash(false), 1500);
    return () => {
      clearTimeout(leaveTimer);
      clearTimeout(hideTimer);
    };
  }, []);

  useEffect(() => {
    const machineCode = new URLSearchParams(window.location.search).get("machine");
    if (machineCode) {
      setSelectedEquipmentCode(machineCode);
      setActivePage("equipment");
    }
    const savedToken = localStorage.getItem("gmao_token");
    const savedUser = api.getCurrentUser();
    if (savedToken && savedUser) {
      setToken(savedToken);
      setUser(savedUser);
    }
  }, []);

  // Technicien can't see dashboard/suppliers/iot (backend now rejects those
  // calls for that role) — bounce off them to an operational page instead.
  useEffect(() => {
    if (user?.role === "Technicien" && ["dashboard", "suppliers", "iot", "reports", "users", "audit"].includes(activePage)) {
      setActivePage("maintenance");
    }
  }, [user, activePage]);

  useEffect(() => {
    if (!user) return;
    loadNotifications();
    let interval: ReturnType<typeof setInterval> | null = null;
    const startPolling = () => {
      if (interval) return;
      interval = setInterval(loadNotifications, 8000);
    };
    const stopPolling = () => {
      if (interval) {
        clearInterval(interval);
        interval = null;
      }
    };
    const handleVisibility = () => {
      if (document.visibilityState === "visible") {
        loadNotifications();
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
  }, [refreshTrigger, user]);

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError("");
    try {
      const res = await api.login(usernameInput, passwordInput);
      if (res.requires_email_otp) {
        setOtpUsername(res.username);
        setOtpEmailHint(res.email_hint || "");
        setOtpInput("");
        setOtpError("");
        setOtpResendMessage("");
        return;
      }
      setToken(res.access_token);
      setUser(res);
      triggerRefresh();
    } catch (err) {
      setLoginError((err as Error).message);
    }
  };

  const handleOtpSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!otpUsername) return;
    setOtpError("");
    setOtpSubmitting(true);
    try {
      const res = await api.verifyEmailOtp(otpUsername, otpInput);
      setToken(res.access_token);
      setUser(res);
      setOtpUsername(null);
      setOtpInput("");
      triggerRefresh();
    } catch (err) {
      setOtpError((err as Error).message);
    } finally {
      setOtpSubmitting(false);
    }
  };

  const handleOtpResend = async () => {
    if (!otpUsername) return;
    setOtpResendMessage("");
    setOtpError("");
    try {
      await api.resendEmailOtp(otpUsername);
      setOtpResendMessage(t("login.otpResent"));
    } catch (err) {
      setOtpError((err as Error).message);
    }
  };

  const handleOtpBack = () => {
    setOtpUsername(null);
    setOtpInput("");
    setOtpError("");
    setOtpResendMessage("");
  };

  const handleLogout = () => {
    api.logout();
    setToken(null);
    setUser(null);
    localStorage.removeItem("gmao_active_page");
    setActivePage("dashboard");
  };

  const handleNotificationRead = async (noteId: number) => {
    await api.markNotificationRead(noteId);
    triggerRefresh();
  };

  const handleMarkAllRead = async () => {
    await api.markAllNotificationsRead();
    triggerRefresh();
  };

  // Nav helpers
  const handleSelectMachineFromMap = (code: string) => {
    setSelectedEquipmentCode(code);
    setActivePage("equipment");
  };

  const handleSelectWorkOrderFromCalendar = (id: number) => {
    setSelectedWorkOrderId(id);
    setActivePage("maintenance");
  };

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (globalQuery.trim().length < 2) return setSearchResults([]);
      try { setSearchResults(await api.globalSearch(globalQuery)); } catch { setSearchResults([]); }
    }, 250);
    return () => clearTimeout(timer);
  }, [globalQuery]);

  const openSearchResult = (result: any) => {
    if (result.type === "equipment") {
      setSelectedEquipmentCode(result.code);
      setActivePage("equipment");
    } else if (result.type === "part") setActivePage("inventory");
    else if (result.type === "supplier") setActivePage("suppliers");
    else setActivePage("maintenance");
    setGlobalQuery("");
    setSearchResults([]);
  };

  if (showSplash) {
    return (
      <div className={`splash-screen${splashLeaving ? " splash-leaving" : ""}`}>
        <img className="splash-logo" src={emdsWorldLogo} alt="EMDS World" />
      </div>
    );
  }

  if (!token || !user) {
    return (
      <div className="login-screen">
        <div style={{ position: 'absolute', top: '20px', right: '20px', display: 'flex', alignItems: 'center', gap: '10px' }}>
          <button
            className="btn btn-secondary"
            style={{
              padding: '8px',
              borderRadius: '50%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              background: 'rgba(255, 255, 255, 0.05)',
              border: '1px solid rgba(255, 255, 255, 0.1)',
              cursor: 'pointer'
            }}
            type="button"
            onClick={() => setTheme(prev => prev === "dark" ? "light" : "dark")}
            title={theme === "dark" ? t("login.themeToLight") : t("login.themeToDark")}
          >
            {theme === "dark" ? (
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: '#fff' }}>
                <circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>
              </svg>
            ) : (
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: '#fff' }}>
                <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
              </svg>
            )}
          </button>
        </div>
        <div className="login-card">
          <div className="login-header">
            <img className="login-logo" src={emdsWorldLogo} alt="EMDS World" />
            <h1 className="login-title">{t("app.name")}</h1>
            <span className="login-subtitle">{t("login.subtitle")}</span>
          </div>

          {otpUsername ? (
            <form onSubmit={handleOtpSubmit} className="login-form">
              <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', textAlign: 'center', marginTop: 0 }}>
                {t("login.otpSubtitle", { phone: otpEmailHint })}
              </p>
              <div className="form-group-custom">
                <label>{t("login.otpCodeLabel")}</label>
                <input
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  className="form-input-custom"
                  style={{ letterSpacing: '0.3em', textAlign: 'center', fontSize: '1.2rem' }}
                  value={otpInput}
                  onChange={(e) => setOtpInput(e.target.value.replace(/\D/g, ""))}
                  autoFocus
                  required
                />
              </div>

              {otpError && (
                <div style={{ color: 'var(--status-down)', fontSize: '0.8rem', textAlign: 'center', background: 'var(--status-down-bg)', padding: '8px', borderRadius: '6px' }}>
                  {otpError}
                </div>
              )}
              {otpResendMessage && (
                <div style={{ color: 'var(--status-running)', fontSize: '0.8rem', textAlign: 'center' }}>
                  {otpResendMessage}
                </div>
              )}

              <button type="submit" className="btn btn-primary" disabled={otpSubmitting} style={{ width: '100%', justifyContent: 'center', marginTop: '10px' }}>
                {otpSubmitting ? t("login.otpVerifying") : t("login.otpSubmit")}
              </button>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '6px' }}>
                <button type="button" className="btn-link" onClick={handleOtpBack} style={{ fontSize: '0.8rem' }}>
                  {t("login.otpBack")}
                </button>
                <button type="button" className="btn-link" onClick={handleOtpResend} style={{ fontSize: '0.8rem' }}>
                  {t("login.otpResend")}
                </button>
              </div>
            </form>
          ) : (
          <form onSubmit={handleLoginSubmit} className="login-form">
            {customLogin ? (
              <div className="form-group-custom">
                <label>{t("login.usernameLabel")}</label>
                <input
                  type="text"
                  className="form-input-custom"
                  value={usernameInput}
                  onChange={(e) => setUsernameInput(e.target.value)}
                  autoFocus
                  required
                />
              </div>
            ) : (
              <div className="form-group-custom">
                <label>{t("login.profileLabel")}</label>
                <select
                  className="form-input-custom"
                  value={usernameInput}
                  onChange={(e) => {
                    const val = e.target.value;
                    setUsernameInput(val);
                    setPasswordInput(val === "admin" ? "admin" : val === "manager" ? "manager" : "tech");
                  }}
                >
                  <option value="manager">{t("login.roleManager")}</option>
                  <option value="admin">{t("login.roleAdmin")}</option>
                  <option value="tech1">{t("login.roleTech1")}</option>
                  <option value="tech2">{t("login.roleTech2")}</option>
                </select>
              </div>
            )}

            <div className="form-group-custom">
              <label>{t("login.password")}</label>
              <input
                type="password"
                className="form-input-custom"
                value={passwordInput}
                onChange={(e) => setPasswordInput(e.target.value)}
                required
              />
            </div>

            {loginError && (
              <div style={{ color: 'var(--status-down)', fontSize: '0.8rem', textAlign: 'center', background: 'var(--status-down-bg)', padding: '8px', borderRadius: '6px' }}>
                {loginError}
              </div>
            )}

            <button type="submit" className="btn btn-primary" style={{ width: '100%', justifyContent: 'center', marginTop: '10px' }}>
              {t("login.submit")}
            </button>
            {!customLogin && (
              <button
                type="button"
                className="btn-link"
                style={{ fontSize: '0.8rem', marginTop: '8px', alignSelf: 'center' }}
                onClick={() => {
                  setCustomLogin(true);
                  setUsernameInput("");
                  setPasswordInput("");
                  setLoginError("");
                }}
              >
                {t("login.useCustomAccount")}
              </button>
            )}
          </form>
          )}
        </div>
      </div>
    );
  }

  const unreadCount = notifications.filter(n => !n.is_read).length;

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-brand">
          <img className="sidebar-logo" src={emdsWorldLogo} alt="" />
          <span className="sidebar-title">{t("app.name")}</span>
        </div>

        <nav className="sidebar-nav">
          {user.role !== "Technicien" && (
            <button className={`nav-item ${activePage === 'dashboard' ? 'active' : ''}`} onClick={() => setActivePage("dashboard")}>
              <Icons.Dashboard className="nav-icon" />
              {t("nav.dashboard")}
            </button>
          )}

          <button className={`nav-item ${activePage === 'map' ? 'active' : ''}`} onClick={() => setActivePage("map")}>
            <Icons.IoT className="nav-icon" />
            {t("nav.map")}
          </button>

          <button className={`nav-item ${activePage === 'calendar' ? 'active' : ''}`} onClick={() => setActivePage("calendar")}>
            <Icons.Maintenance className="nav-icon" />
            {t("nav.calendar")}
          </button>

          <button className={`nav-item ${activePage === 'equipment' ? 'active' : ''}`} onClick={() => setActivePage("equipment")}>
            <Icons.Equipment className="nav-icon" />
            {t("nav.equipment")}
          </button>

          <button className={`nav-item ${activePage === 'maintenance' ? 'active' : ''}`} onClick={() => setActivePage("maintenance")}>
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="nav-icon"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
            {t("nav.maintenance")}
          </button>

          <button className={`nav-item ${activePage === 'inventory' ? 'active' : ''}`} onClick={() => setActivePage("inventory")}>
            <Icons.Inventory className="nav-icon" />
            {t("nav.inventory")}
          </button>

          {user.role !== "Technicien" && (
            <button className={`nav-item ${activePage === 'suppliers' ? 'active' : ''}`} onClick={() => setActivePage("suppliers")}>
              <Icons.Suppliers className="nav-icon" />
              {t("nav.suppliers")}
            </button>
          )}

          {user.role !== "Technicien" && (
            <button className={`nav-item ${activePage === 'reports' ? 'active' : ''}`} onClick={() => setActivePage("reports")}>
              <Icons.AuditLogs className="nav-icon" />
              {t("nav.reports")}
            </button>
          )}

          {user.role !== "Technicien" && (
          <button className={`nav-item ${activePage === 'iot' ? 'active' : ''}`} onClick={() => setActivePage("iot")}>
            <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="nav-icon"><circle cx="12" cy="12" r="10"/><path d="M12 2v20"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
            {t("nav.iot")}
          </button>
          )}

          {user.role === "Admin" && (
            <button className={`nav-item ${activePage === 'audit' ? 'active' : ''}`} onClick={() => setActivePage("audit")}>
              <Icons.AuditLogs className="nav-icon" />
              {t("nav.audit")}
            </button>
          )}

          {user.role === "Admin" && (
            <button className={`nav-item ${activePage === 'users' ? 'active' : ''}`} onClick={() => setActivePage("users")}>
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="nav-icon"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
              {t("nav.users")}
            </button>
          )}
        </nav>

        {/* Sidebar Footer: User details and simulated role change tool */}
        <div className="sidebar-footer">
          <div className="user-profile-summary">
            <div className="user-avatar">{user.full_name[0]}</div>
            <div className="user-info">
              <span className="user-name">{user.full_name.split(' ')[0]}</span>
              <span className="user-role-badge">{user.role}</span>
            </div>
          </div>
          <button className="btn btn-secondary" style={{ width: '100%', padding: '6px', fontSize: '0.8rem' }} onClick={handleLogout}>
            {t("nav.logout")}
          </button>
        </div>
      </aside>

      {/* Main Area */}
      <div className="main-wrapper">
        <header className="topbar">
          <div className="page-title-area">
            <h2>
              {activePage === "dashboard" && t("header.dashboardTitle")}
              {activePage === "map" && t("header.mapTitle")}
              {activePage === "calendar" && t("header.calendarTitle")}
              {activePage === "equipment" && t("header.equipmentTitle")}
              {activePage === "maintenance" && t("header.maintenanceTitle")}
              {activePage === "inventory" && t("header.inventoryTitle")}
              {activePage === "suppliers" && t("header.suppliersTitle")}
              {activePage === "iot" && t("header.iotTitle")}
              {activePage === "audit" && t("header.auditTitle")}
              {activePage === "reports" && t("header.reportsTitle")}
              {activePage === "users" && t("header.usersTitle")}
            </h2>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            <div className="global-search">
              <Icons.Search size={17} />
              <input value={globalQuery} onChange={(e) => setGlobalQuery(e.target.value)} placeholder={t("header.searchPlaceholder")} aria-label={t("header.searchPlaceholder")} />
              {searchResults.length > 0 && <div className="global-results">{searchResults.map((result) => <button key={`${result.type}-${result.id}`} onClick={() => openSearchResult(result)}><span>{result.type}</span><strong>{result.title}</strong><small>{result.code || result.subtitle}</small></button>)}</div>}
            </div>

            {/* Theme Toggle Button */}
            <button
              className="btn btn-secondary"
              style={{ padding: '8px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
              onClick={() => setTheme(prev => prev === "dark" ? "light" : "dark")}
              title={theme === "dark" ? t("login.themeToLight") : t("login.themeToDark")}
              aria-label={theme === "dark" ? t("login.themeToLight") : t("login.themeToDark")}
            >
              {theme === "dark" ? (
                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>
                </svg>
              ) : (
                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>
                </svg>
              )}
            </button>

            {/* Notifications Alert Center */}
            <div style={{ position: 'relative' }}>
              <button className="btn btn-secondary" style={{ padding: '8px', position: 'relative', borderRadius: '50%' }} onClick={() => setShowNotifications(!showNotifications)} aria-label={t("header.alertsTitle")} aria-expanded={showNotifications}>
                <Icons.Notifications size={20} />
                {unreadCount > 0 && <span className="badge-count">{unreadCount}</span>}
              </button>

              {showNotifications && (
                <div style={{
                  position: 'absolute',
                  top: '48px',
                  right: 0,
                  width: '320px',
                  backgroundColor: 'var(--bg-sidebar)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '12px',
                  boxShadow: 'var(--shadow-lg)',
                  zIndex: 999,
                  maxHeight: '400px',
                  overflowY: 'auto'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 16px', borderBottom: '1px solid var(--border-color)' }}>
                    <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{t("header.alertsTitle")}</span>
                    {unreadCount > 0 && (
                      <button style={{ background: 'none', border: 'none', color: 'var(--primary-light)', fontSize: '0.75rem', cursor: 'pointer', fontWeight: 600 }} onClick={handleMarkAllRead}>
                        {t("header.markAllRead")}
                      </button>
                    )}
                  </div>
                  {notifications.length > 0 ? (
                    notifications.map((note) => (
                      <div 
                        key={note.id} 
                        style={{
                          padding: '12px 16px',
                          borderBottom: '1px solid var(--border-color)',
                          fontSize: '0.8rem',
                          background: note.is_read ? 'transparent' : 'rgba(13, 148, 136, 0.05)',
                          cursor: 'pointer',
                          display: 'flex',
                          flexDirection: 'column',
                          gap: '4px'
                        }}
                        onClick={() => handleNotificationRead(note.id)}
                      >
                        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                          <span style={{
                            width: '6px',
                            height: '6px',
                            borderRadius: '50%',
                            backgroundColor: note.type === 'machine_down' ? 'var(--status-down)' : note.type === 'stock_low' ? 'var(--status-maintenance)' : 'var(--primary)'
                          }} />
                          <span style={{ fontWeight: 500, color: note.is_read ? 'var(--text-secondary)' : 'var(--text-primary)' }}>{note.message}</span>
                        </div>
                        <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', alignSelf: 'flex-end' }}>
                          {new Date(note.created_at).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </div>
                    ))
                  ) : (
                    <div style={{ padding: '24px', color: 'var(--text-muted)', fontSize: '0.8rem', textAlign: 'center' }}>
                      {t("header.noAlerts")}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="content-area">
          <Suspense fallback={<div className="page-loading" role="status" aria-live="polite"><span className="page-loading-spinner" />{t("common.loadingWorkspace")}</div>}>
          {activePage === "dashboard" && <Dashboard />}
          
          {activePage === "map" && (
            <FactoryMap 
              onSelectMachine={handleSelectMachineFromMap} 
              triggerRefresh={refreshTrigger}
            />
          )}

          {activePage === "calendar" && (
            <Calendar 
              onSelectWorkOrder={handleSelectWorkOrderFromCalendar} 
              triggerRefresh={refreshTrigger} 
              onRefreshTrigger={triggerRefresh}
            />
          )}

          {activePage === "equipment" && (
            <Equipment 
              selectedEquipmentCode={selectedEquipmentCode}
              clearSelectedCode={clearSelectedCode}
              onOpenWorkOrder={(id) => {
                setSelectedWorkOrderId(id);
                setActivePage("maintenance");
              }}
            />
          )}

          {activePage === "maintenance" && (
            <Maintenance 
              selectedWorkOrderId={selectedWorkOrderId}
              clearSelectedWorkOrder={clearSelectedWorkOrder}
              onRefreshTrigger={triggerRefresh}
            />
          )}

          {activePage === "inventory" && <Inventory />}
          
          {activePage === "suppliers" && <Suppliers />}
          
          {activePage === "iot" && (
            <IoTSimulator 
              onRefreshTrigger={triggerRefresh}
            />
          )}

          {activePage === "audit" && user.role === "Admin" && <AuditLogs />}
          {activePage === "reports" && user.role !== "Technicien" && <Reports />}
          {activePage === "users" && user.role === "Admin" && <UsersAdmin />}
          </Suspense>
        </main>
      </div>

      <Suspense fallback={null}>
        <MaintenanceBot onOpenEquipment={handleSelectMachineFromMap} />
      </Suspense>
    </div>
  );
}
