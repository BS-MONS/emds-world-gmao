// Dual-mode API Client: Tries to communicate with the FastAPI backend.
// If it fails or is unavailable, it transparently falls back to local storage!
// This makes the app bulletproof and fully functional offline or without backend.

const IS_FILE_APP = window.location.protocol === "file:";
const API_HOST = window.location.hostname || "localhost";
const API_PORT = window.location.port || "8000";
const API_BASE_URL = IS_FILE_APP ? "" : `${window.location.protocol}//${API_HOST}:${API_PORT}/api`;
const API_WS_URL = IS_FILE_APP ? "" : `${window.location.protocol === "https:" ? "wss" : "ws"}://${API_HOST}:${API_PORT}/api`;
const GET_CACHE_TTL_MS = 15000;

const getCache = new Map<string, { expiresAt: number; data: any }>();
const inFlightGets = new Map<string, Promise<any>>();

function clearGetCache() {
  getCache.clear();
}

// Fetch Helper with Auth token
async function request(endpoint: string, options: RequestInit = {}) {
  if (IS_FILE_APP) {
    throw new Error("Mode local: backend indisponible");
  }

  const token = localStorage.getItem("gmao_token");
  const method = (options.method || "GET").toUpperCase();
  const cacheKey = `${token || "anonymous"}:${endpoint}`;

  if (method === "GET") {
    const cached = getCache.get(cacheKey);
    if (cached && cached.expiresAt > Date.now()) {
      return cached.data;
    }
    const pending = inFlightGets.get(cacheKey);
    if (pending) return pending;
  }

  const headers = new Headers(options.headers || {});
  
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const fetchPromise = fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  }).then(async (response) => {
    if (!response.ok) {
      // Never disguise an expired authenticated session as the four-machine demo.
      // Clear stale credentials and return to login so the next request loads the
      // complete fleet from the database.
      if (response.status === 401 && token && endpoint !== "/auth/login") {
        localStorage.removeItem("gmao_token");
        localStorage.removeItem("gmao_user");
        clearGetCache();
        window.location.reload();
        throw new Error("Session expiree. Veuillez vous reconnecter.");
      }
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP Error ${response.status}`);
    }

    const data = response.status === 204 ? null : await response.json();
    if (method === "GET") {
      getCache.set(cacheKey, { expiresAt: Date.now() + GET_CACHE_TTL_MS, data });
    } else {
      clearGetCache();
    }
    return data;
  });

  if (method === "GET") {
    inFlightGets.set(cacheKey, fetchPromise);
    fetchPromise.finally(() => inFlightGets.delete(cacheKey));
  }

  return fetchPromise;
}

// -------------------------------------------------------------
// LOCALSTORAGE MOCK BACKEND DATA
// -------------------------------------------------------------
function getMockData(key: string, initial: any) {
  const data = localStorage.getItem(`mock_${key}`);
  if (!data) {
    localStorage.setItem(`mock_${key}`, JSON.stringify(initial));
    return initial;
  }
  return JSON.parse(data);
}

function setMockData(key: string, data: any) {
  localStorage.setItem(`mock_${key}`, JSON.stringify(data));
}

// Mock seed database
const MOCK_ROLES = [
  { id: 1, name: "Admin", permissions: "all" },
  { id: 2, name: "Responsable Maintenance", permissions: "create,read,update,delete_equipments" },
  { id: 3, name: "Technicien", permissions: "read_work_orders,check_list" }
];

const MOCK_USERS = [
  { id: 1, username: "admin", email: "admin@gmao.com", full_name: "Jean Administrateur", role_id: 1, role: MOCK_ROLES[0] },
  { id: 2, username: "manager", email: "manager@gmao.com", full_name: "Pierre Responsable", role_id: 2, role: MOCK_ROLES[1] },
  { id: 3, username: "tech1", email: "tech1@gmao.com", full_name: "Lucas Technicien", role_id: 3, role: MOCK_ROLES[2] },
  { id: 4, username: "tech2", email: "tech2@gmao.com", full_name: "Sophie Technicienne", role_id: 3, role: MOCK_ROLES[2] }
];

const MOCK_SUPPLIERS = [
  { id: 1, name: "Atlas Copco Service", address: "10 Rue des Compresseurs, Paris", contact_name: "Marc Lambert", email: "contact@atlascopco.fr", phone: "01 45 88 90 22", website: "https://www.atlascopco.com", delivery_time: 4, rating: 4.8 },
  { id: 2, name: "Schneider Parts", address: "25 Boulevard de l'Électricité, Lyon", contact_name: "Julie Martin", email: "support@schneider-electric.fr", phone: "04 72 15 30 40", website: "https://www.se.com", delivery_time: 3, rating: 4.5 },
  { id: 3, name: "KSB France", address: "4 Avenue des Pompes, Lille", contact_name: "Alain Dupont", email: "service@ksb-france.fr", phone: "03 20 55 11 00", website: "https://www.ksb.com", delivery_time: 6, rating: 4.2 }
];

const MOCK_PARTS = [
  { id: 1, code: "SP-001", name: "Roulement à billes SKF 6204", description: "Roulement à billes haute vitesse pour moteurs", quantity: 25, min_stock: 10, max_stock: 100, location: "Étagère A - Tiroir 3", price: 15.50, lead_time: 3, supplier_id: 3, supplier: MOCK_SUPPLIERS[2] },
  { id: 2, code: "SP-002", name: "Filtre à huile Atlas Copco 1613", description: "Filtre à huile d'origine", quantity: 4, min_stock: 5, max_stock: 30, location: "Étagère B - Tiroir 1", price: 45.00, lead_time: 4, supplier_id: 1, supplier: MOCK_SUPPLIERS[0] },
  { id: 3, code: "SP-003", name: "Relais Thermique Schneider LRD08", description: "Relais thermique de protection moteur", quantity: 12, min_stock: 5, max_stock: 25, location: "Étagère C - Armoire Électrique", price: 32.80, lead_time: 2, supplier_id: 2, supplier: MOCK_SUPPLIERS[1] },
  { id: 4, code: "SP-004", name: "Joint d'étanchéité Viton 80mm", description: "Joint haute température", quantity: 8, min_stock: 10, max_stock: 50, location: "Étagère A - Tiroir 12", price: 8.90, lead_time: 5, supplier_id: 3, supplier: MOCK_SUPPLIERS[2] }
];

const MOCK_EQUIPMENTS = [
  { id: 1, equipment_id: "EQ-001", name: "Compresseur d'Air AC-2000X", qr_code: "EQ-001", barcode: "100000001", serial_number: "SN-2000X-9982", asset_number: "AS-10029", model: "AC-2000X", manufacturer: "Atlas Copco", category_id: 1, category: { id: 1, name: "Moteurs & Pompes" }, department_id: 3, department: { id: 3, name: "Centrale Énergétique" }, location_id: 3, location: { id: 3, name: "Local Technique 1" }, production_line: "Ligne Utilités", supplier_id: 1, supplier: MOCK_SUPPLIERS[0], date_manufactured: "2023-05-12T00:00:00", date_purchased: "2023-06-20T00:00:00", date_installed: "2023-07-01T00:00:00", date_warranty_end: "2026-07-01T00:00:00", status: "En marche", description: "Fournit l'air comprimé pour toute l'usine.", notes: "Vérifier la pression d'huile tous les lundis.", spare_parts: [MOCK_PARTS[1]] },
  { id: 2, equipment_id: "EQ-002", name: "Pompe Centrifuge KSB", qr_code: "EQ-002", barcode: "100000002", serial_number: "SN-KSB-38291", asset_number: "AS-10030", model: "P-300 Centrifugal", manufacturer: "KSB", category_id: 1, category: { id: 1, name: "Moteurs & Pompes" }, department_id: 1, department: { id: 1, name: "Atelier Assemblage" }, location_id: 1, location: { id: 1, name: "Zone A1" }, production_line: "Ligne Assemblage A", supplier_id: 3, supplier: MOCK_SUPPLIERS[2], date_manufactured: "2022-10-05T00:00:00", date_purchased: "2022-11-10T00:00:00", date_installed: "2022-11-15T00:00:00", date_warranty_end: "2025-11-15T00:00:00", status: "En maintenance", description: "Pompe de circulation du circuit de refroidissement.", notes: "Sensible aux vibrations.", spare_parts: [MOCK_PARTS[0], MOCK_PARTS[3]] },
  { id: 3, equipment_id: "EQ-003", name: "Bras Robotisé ABB", qr_code: "EQ-003", barcode: "100000003", serial_number: "SN-ABB-4421-2", asset_number: "AS-10031", model: "IRB 2600", manufacturer: "ABB", category_id: 2, category: { id: 2, name: "Électronique & Automatisme" }, department_id: 2, department: { id: 2, name: "Atelier Emballage" }, location_id: 2, location: { id: 2, name: "Zone A2" }, production_line: "Ligne Emballage B", supplier_id: 2, supplier: MOCK_SUPPLIERS[1], date_manufactured: "2024-01-10T00:00:00", date_purchased: "2024-02-15T00:00:00", date_installed: "2024-02-28T00:00:00", date_warranty_end: "2027-02-28T00:00:00", status: "En panne", description: "Robot de palettisation automatique en bout de ligne.", notes: "Lubrifier les axes tous les 6 mois.", spare_parts: [MOCK_PARTS[2]] },
  { id: 4, equipment_id: "EQ-004", name: "Convoyeur principal", qr_code: "EQ-004", barcode: "100000004", serial_number: "SN-SHN-9902", asset_number: "AS-10032", model: "Conv-Belt-v4", manufacturer: "Schneider Electric", category_id: 4, category: { id: 4, name: "Convoyeurs & Logistique" }, department_id: 1, department: { id: 1, name: "Atelier Assemblage" }, location_id: 1, location: { id: 1, name: "Zone A1" }, production_line: "Ligne Assemblage A", supplier_id: 2, supplier: MOCK_SUPPLIERS[1], date_manufactured: "2021-08-12T00:00:00", date_purchased: "2021-09-02T00:00:00", date_installed: "2021-09-15T00:00:00", date_warranty_end: "2024-09-15T00:00:00", status: "En marche", description: "Tapis roulant d'approvisionnement.", notes: "Bruit anormal signalé récemment.", spare_parts: [MOCK_PARTS[0], MOCK_PARTS[2]] }
];

const MOCK_WOS = [
  { id: 1, title: "Entretien trimestriel compresseur", description: "Vidange d'huile, remplacement du filtre à huile SP-002, nettoyage des filtres à air.", type: "Préventive", status: "Terminée", priority: "Moyenne", scheduled_date: "2026-06-27T08:00:00", estimated_duration: 3.0, actual_duration: 2.5, closed_at: "2026-06-27T10:30:00", equipment_id: 1, equipment: { id: 1, equipment_id: "EQ-001", name: "Compresseur d'Air AC-2000X", status: "En marche" }, assigned_tech_id: 3, assigned_tech: { id: 3, username: "tech1", full_name: "Lucas Technicien" }, checklist_items: [
    { id: 101, work_order_id: 1, description: "Vérification visuelle générale", checked: true, type: "checkbox" },
    { id: 102, work_order_id: 1, description: "Vidange d'huile usagée", checked: true, type: "checkbox" },
    { id: 103, work_order_id: 1, description: "Remplacement du filtre à huile SP-002", checked: true, type: "checkbox" },
    { id: 104, work_order_id: 1, description: "Mesure de température de fonctionnement", checked: true, type: "number", numeric_value: 68.5, numeric_unit: "°C" },
    { id: 105, work_order_id: 1, description: "Test de pression après démarrage", checked: true, type: "pass_fail", pass_fail: "Pass" },
    { id: 106, work_order_id: 1, description: "Signature technicien", checked: true, type: "signature", signature_data: "[SIGNATURE]" }
  ], photos: [] },
  { id: 2, title: "Remplacement roulement pompe centrifuge", description: "Le roulement SKF 6204 fait un bruit métallique. Démonter la pompe, remplacer la pièce SP-001 et remonter.", type: "Corrective", status: "En cours", priority: "Haute", scheduled_date: "2026-07-02T09:00:00", estimated_duration: 4.0, equipment_id: 2, equipment: { id: 2, equipment_id: "EQ-002", name: "Pompe Centrifuge KSB", status: "En maintenance" }, assigned_tech_id: 4, assigned_tech: { id: 4, username: "tech2", full_name: "Sophie Technicienne" }, checklist_items: [
    { id: 201, work_order_id: 2, description: "Consignation électrique de la pompe", checked: true, type: "checkbox" },
    { id: 202, work_order_id: 2, description: "Démontage du carter de protection", checked: true, type: "checkbox" },
    { id: 203, work_order_id: 2, description: "Remplacement du roulement défectueux", checked: false, type: "checkbox" },
    { id: 204, work_order_id: 2, description: "Vérification de l'alignement de l'arbre", checked: false, type: "pass_fail" },
    { id: 205, work_order_id: 2, description: "Signature numérique de clôture", checked: false, type: "signature" }
  ], photos: [] },
  { id: 3, title: "Calibration capteurs robot ABB", description: "Recalibrer les axes rotatifs.", type: "Prédictive", status: "Planifiée", priority: "Moyenne", scheduled_date: "2026-07-06T14:00:00", estimated_duration: 2.0, equipment_id: 3, equipment: { id: 3, equipment_id: "EQ-003", name: "Bras Robotisé ABB", status: "En panne" }, assigned_tech_id: 3, assigned_tech: { id: 3, username: "tech1", full_name: "Lucas Technicien" }, checklist_items: [
    { id: 301, work_order_id: 3, description: "Nettoyage des axes du bras", checked: false, type: "checkbox" },
    { id: 302, work_order_id: 3, description: "Mesure d'écart de positionnement (X, Y, Z)", checked: false, type: "number", numeric_unit: "mm" },
    { id: 303, work_order_id: 3, description: "Chargement du nouveau profil de calibration", checked: false, type: "checkbox" },
    { id: 304, work_order_id: 3, description: "Signature de conformité", checked: false, type: "signature" }
  ], photos: [] },
  { id: 4, title: "Dépannage arrêt critique bras robotisé ABB", description: "Le bras robotisé ABB s'est arrêté brusquement.", type: "Urgente", status: "Planifiée", priority: "Critique", scheduled_date: "2026-07-02T11:00:00", estimated_duration: 2.0, equipment_id: 3, equipment: { id: 3, equipment_id: "EQ-003", name: "Bras Robotisé ABB", status: "En panne" }, assigned_tech_id: 4, assigned_tech: { id: 4, username: "tech2", full_name: "Sophie Technicienne" }, checklist_items: [
    { id: 401, work_order_id: 4, description: "Vérification des fusibles de l'armoire", checked: false, type: "checkbox" },
    { id: 402, work_order_id: 4, description: "Mesure de tension de commande (24Vcc)", checked: false, type: "number", numeric_unit: "Vcc" },
    { id: 403, work_order_id: 4, description: "Remplacement du relais défectueux", checked: false, type: "checkbox" },
    { id: 404, work_order_id: 4, description: "Test de redémarrage complet", checked: false, type: "pass_fail" },
    { id: 405, work_order_id: 4, description: "Signature de clôture", checked: false, type: "signature" }
  ], photos: [] }
];

const MOCK_NOTIFICATIONS = [
  { id: 1, type: "stock_low", message: "Stock bas détecté pour la pièce 'Filtre à huile Atlas Copco 1613' (SP-002). Restant: 4 (Seuil: 5).", is_read: false, created_at: "2026-07-02T10:00:00" },
  { id: 2, type: "machine_down", message: "Panne critique sur équipement : Bras Robotisé ABB (EQ-003). Ligne de production arrêtée !", is_read: false, created_at: "2026-07-02T11:00:00" },
  { id: 3, type: "approval_required", message: "Demande d'approbation d'achat requise pour Bon de Commande BC-20260702-2 (Ravitaillement SP-002).", is_read: false, created_at: "2026-07-02T10:15:00" }
];

const MOCK_POS = [
  { id: 1, order_number: "BC-20260702-2", supplier_id: 1, supplier: MOCK_SUPPLIERS[0], status: "Besoin", order_date: "2026-07-02T10:15:00", total_amount: 1170.0, items: [
    { id: 10, purchase_order_id: 1, spare_part_id: 2, quantity: 26, unit_price: 45.0, spare_part: MOCK_PARTS[1] }
  ]}
];

const MOCK_LOGS = [
  { id: 1, user_id: 1, user: { username: "admin", full_name: "Jean Administrateur" }, action: "Initialisation du système GMAO", target_type: null, target_id: null, timestamp: "2026-06-22T08:00:00" },
  { id: 2, user_id: 2, user: { username: "manager", full_name: "Pierre Responsable" }, action: "Modification du statut de l'équipement EQ-002 (En maintenance)", target_type: "Equipment", target_id: 2, timestamp: "2026-07-02T08:00:00" },
  { id: 3, user_id: 3, user: { username: "tech1", full_name: "Lucas Technicien" }, action: "Clôture de l'ordre de travail #1 : Entretien trimestriel compresseur", target_type: "WorkOrder", target_id: 1, timestamp: "2026-06-27T10:30:00" }
];

// Dual client methods
export const api = {
  // Auth
  login: async (username: string, password: string) => {
    try {
      const formData = new FormData();
      formData.append("username", username);
      formData.append("password", password);

      const res = await request("/auth/login", {
        method: "POST",
        body: formData
      });
      if (res.requires_email_otp) {
        return res;
      }
      localStorage.setItem("gmao_token", res.access_token);
      localStorage.setItem("gmao_user", JSON.stringify(res));
      return res;
    } catch (err) {
      if (err instanceof Error && !/failed to fetch|networkerror/i.test(err.message)) {
        throw err;
      }
      console.warn("Backend connection failed, using localStorage Mock DB authentication.");
      const user = MOCK_USERS.find(u => u.username === username);
      if (user && password === (username === "admin" ? "admin" : username === "manager" ? "manager" : "tech")) {
        const tokenData = {
          access_token: "mock_jwt_token_for_" + username,
          token_type: "bearer",
          role: user.role.name,
          username: user.username,
          full_name: user.full_name
        };
        localStorage.setItem("gmao_token", tokenData.access_token);
        localStorage.setItem("gmao_user", JSON.stringify(tokenData));
        return tokenData;
      }
      throw new Error("Nom d'utilisateur ou mot de passe incorrect (Mode simulation)");
    }
  },

  verifyEmailOtp: async (username: string, code: string) => {
    const res = await request("/auth/login/verify-email-otp", {
      method: "POST",
      body: JSON.stringify({ username, code }),
    });
    localStorage.setItem("gmao_token", res.access_token);
    localStorage.setItem("gmao_user", JSON.stringify(res));
    return res;
  },

  resendEmailOtp: async (username: string) => {
    return await request("/auth/login/resend-email-otp", {
      method: "POST",
      body: JSON.stringify({ username }),
    });
  },

  logout: () => {
    localStorage.removeItem("gmao_token");
    localStorage.removeItem("gmao_user");
    clearGetCache();
  },

  // User administration (Admin only)
  getUsers: async () => {
    try { return await request("/admin/users"); } catch { return MOCK_USERS; }
  },

  getRoles: async () => {
    try { return await request("/admin/roles"); } catch { return MOCK_ROLES; }
  },

  createUser: async (payload: { username: string; email: string; phone: string; full_name: string; password: string; role_id: number; email_otp_enabled: boolean }) => {
    return await request("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateUser: async (userId: number, payload: Partial<{ role_id: number; is_active: boolean; email_otp_enabled: boolean; password: string; full_name: string; email: string; phone: string }>) => {
    return await request(`/admin/users/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  getCurrentUserRole: () => {
    const userStr = localStorage.getItem("gmao_user");
    if (!userStr) return "Technicien";
    return JSON.parse(userStr).role;
  },

  getCurrentUser: () => {
    const userStr = localStorage.getItem("gmao_user");
    return userStr ? JSON.parse(userStr) : null;
  },

  globalSearch: async (query: string) => {
    if (query.trim().length < 2) return [];
    return await request(`/search?q=${encodeURIComponent(query)}`);
  },

  downloadReport: async (path: string, filename: string) => {
    const token = localStorage.getItem("gmao_token");
    const separator = path.includes("?") ? "&" : "?";
    const freshPath = `${path}${separator}_=${Date.now()}`;
    const response = await fetch(`${API_BASE_URL}${freshPath}`, {
      cache: "no-store",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok) throw new Error("Impossible de generer le rapport");
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    const dot = filename.lastIndexOf(".");
    const stamp = new Date().toISOString().replace(/[-:]/g, "").replace("T", "_").slice(0, 15);
    anchor.download = dot > 0
      ? `${filename.slice(0, dot)}_${stamp}${filename.slice(dot)}`
      : `${filename}_${stamp}`;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  },

  // Equipments
  getEquipmentOverview: async (q = "", categoryId: number | string | null = null, status = "") => {
    try {
      let url = "/equipments/overview?";
      if (q) url += `q=${encodeURIComponent(q)}&`;
      if (categoryId) url += `category_id=${categoryId}&`;
      if (status) url += `status=${encodeURIComponent(status)}&`;
      return await request(url);
    } catch {
      const data = await api.getEquipments(q, categoryId, status);
      return data.map((equipment: any) => ({
        ...equipment,
        next_maintenance: null,
        maintenance_plans: [],
        spare_parts: equipment.spare_parts || [],
      }));
    }
  },

  getEquipmentRisk: async (equipmentId: number) => {
    return await request(`/predictive/equipment/${equipmentId}`);
  },

  getAtRiskEquipment: async (limit = 5) => {
    return await request(`/predictive/at-risk?limit=${limit}`);
  },

  getModelInfo: async () => {
    return await request(`/predictive/model-info`);
  },

  sendAssistantMessage: async (message: string, history: { role: "user" | "assistant"; content: string }[]) => {
    const response = await request(`/assistant/chat`, {
      method: "POST",
      body: JSON.stringify({ message, history }),
    });
    return response.reply as string;
  },

  saveAnnualPlanning: async (equipmentId: number, sourceYear: number, events: any[]) => {
    return await request(`/equipments/${equipmentId}/annual-planning`, {
      method: "POST",
      body: JSON.stringify({ source_year: sourceYear, events }),
    });
  },

  importAnnualPlanning: async (equipmentId: number, file: File, dryRun = false) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("equipment_id", String(equipmentId));
    formData.append("dry_run", String(dryRun));
    formData.append("force", "true");
    return await request("/equipments/planning/import-excel", { method: "POST", body: formData });
  },

  getEquipmentCategories: async () => {
    try {
      return await request("/equipments/metadata/categories");
    } catch {
      return [
        { id: 1, name: "Moteurs & Pompes" },
        { id: 2, name: "Electronique & Automatisme" },
        { id: 3, name: "Chauffage & Vapeur" },
        { id: 4, name: "Convoyeurs & Logistique" },
      ];
    }
  },

  getEquipmentDepartments: async () => {
    try { return await request("/equipments/metadata/departments"); } catch { return []; }
  },

  getEquipmentLocations: async () => {
    try { return await request("/equipments/metadata/locations"); } catch { return []; }
  },

  uploadEquipmentPhoto: async (equipmentId: number, file: File, setAsMain = false) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("set_as_main", String(setAsMain));
    return await request(`/equipments/${equipmentId}/photo`, {
      method: "POST",
      body: formData,
    });
  },

  setMainEquipmentPhoto: async (equipmentId: number, photoId: number) => {
    return await request(`/equipments/${equipmentId}/photos/${photoId}/main`, { method: "PUT" });
  },

  deleteEquipmentPhoto: async (equipmentId: number, photoId: number) => {
    return await request(`/equipments/${equipmentId}/photos/${photoId}`, { method: "DELETE" });
  },

  uploadEquipmentDocument: async (equipmentId: number, file: File, documentType: string) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("document_type", documentType);
    return await request(`/equipments/${equipmentId}/documents`, { method: "POST", body: formData });
  },

  deleteEquipmentDocument: async (equipmentId: number, documentId: number) => {
    return await request(`/equipments/${equipmentId}/documents/${documentId}`, { method: "DELETE" });
  },

  linkEquipmentSparePart: async (equipmentId: number, partId: number) => {
    return await request(`/equipments/${equipmentId}/spare-parts/${partId}`, { method: "PUT" });
  },

  unlinkEquipmentSparePart: async (equipmentId: number, partId: number) => {
    return await request(`/equipments/${equipmentId}/spare-parts/${partId}`, { method: "DELETE" });
  },

  createEmergencyMaintenance: async (equipmentId: number, data: { title: string; description: string; priority: string; problem_occurred_at: string; manual_declaration: boolean }) => {
    const formData = new FormData();
    formData.append("title", data.title);
    formData.append("description", data.description);
    formData.append("priority", data.priority);
    formData.append("problem_occurred_at", data.problem_occurred_at);
    formData.append("manual_declaration", String(data.manual_declaration));
    try {
      return await request(`/equipments/${equipmentId}/unscheduled-maintenance`, { method: "POST", body: formData });
    } catch {
      return await api.createWorkOrder({
        title: data.title,
        description: `[DECLARATION MANUELLE]\nProbleme survenu le: ${data.problem_occurred_at}\n${data.description}`,
        priority: data.priority,
        type: "Urgente",
        status: "Planifiee",
        scheduled_date: new Date(data.problem_occurred_at).toISOString(),
        equipment_id: equipmentId,
        assigned_tech_id: null,
        checklist_items: [
          { description: "Securiser et consigner la machine", checked: false, type: "checkbox" },
          { description: "Identifier et documenter la cause de la panne", checked: false, type: "checkbox" },
          { description: "Effectuer la reparation ou la mise en securite", checked: false, type: "checkbox" },
          { description: "Tester le redemarrage et valider le fonctionnement", checked: false, type: "pass_fail" },
        ],
      });
    }
  },

  getEquipments: async (q = "", categoryId: number | string | null = null, status = "") => {
    try {
      let url = "/equipments/?";
      if (q) url += `q=${encodeURIComponent(q)}&`;
      if (categoryId) url += `category_id=${categoryId}&`;
      if (status) url += `status=${encodeURIComponent(status)}&`;
      return await request(url);
    } catch {
      let data = getMockData("equipments", MOCK_EQUIPMENTS);
      if (q) {
        data = data.filter((eq: any) => eq.name.toLowerCase().includes(q.toLowerCase()) || eq.equipment_id.toLowerCase().includes(q.toLowerCase()));
      }
      if (categoryId) {
        data = data.filter((eq: any) => eq.category_id === Number(categoryId));
      }
      if (status) {
        data = data.filter((eq: any) => eq.status === status);
      }
      return data;
    }
  },

  getEquipmentByCode: async (code: string) => {
    try {
      return await request(`/equipments/code/${code}`);
    } catch {
      const data = getMockData("equipments", MOCK_EQUIPMENTS);
      const eq = data.find((x: any) => x.equipment_id === code || x.qr_code === code || x.barcode === code);
      if (!eq) throw new Error("Équipement non trouvé");
      return eq;
    }
  },

  createEquipment: async (eqData: any) => {
    try {
      return await request("/equipments/", {
        method: "POST",
        body: JSON.stringify(eqData)
      });
    } catch {
      const data = getMockData("equipments", MOCK_EQUIPMENTS);
      const newEq = {
        ...eqData,
        id: data.length + 1,
        category: { id: eqData.category_id, name: eqData.category_id === 1 ? "Moteurs & Pompes" : "Électronique" },
        department: { id: eqData.department_id, name: "Atelier" },
        location: { id: eqData.location_id, name: "Zone" },
        spare_parts: []
      };
      data.push(newEq);
      setMockData("equipments", data);
      
      // Log audit
      api.mockAddAuditLog(`Création équipement ${newEq.equipment_id}`);
      return newEq;
    }
  },

  importEquipmentChecklist: async (equipmentId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return await request(`/equipments/${equipmentId}/checklist/import`, { method: "POST", body: form });
  },

  updateEquipment: async (id: number, eqData: any) => {
    try {
      return await request(`/equipments/${id}`, {
        method: "PUT",
        body: JSON.stringify(eqData)
      });
    } catch {
      const data = getMockData("equipments", MOCK_EQUIPMENTS);
      const idx = data.findIndex((x: any) => x.id === id);
      if (idx !== -1) {
        data[idx] = { ...data[idx], ...eqData };
        setMockData("equipments", data);
        api.mockAddAuditLog(`Modification équipement ${data[idx].equipment_id}`);
        return data[idx];
      }
      throw new Error("Équipement non trouvé");
    }
  },

  deleteEquipment: async (id: number) => {
    try {
      return await request(`/equipments/${id}`, { method: "DELETE" });
    } catch {
      let data = getMockData("equipments", MOCK_EQUIPMENTS);
      const eq = data.find((x: any) => x.id === id);
      data = data.filter((x: any) => x.id !== id);
      setMockData("equipments", data);
      if (eq) api.mockAddAuditLog(`Suppression équipement ${eq.equipment_id}`);
      return true;
    }
  },

  // Work Orders
  getWorkOrders: async (techId = null, equipmentId = null, status = "") => {
    try {
      let url = "/work-orders/?";
      if (techId) url += `tech_id=${techId}&`;
      if (equipmentId) url += `equipment_id=${equipmentId}&`;
      if (status) url += `status=${encodeURIComponent(status)}&`;
      return await request(url);
    } catch {
      let data = getMockData("work_orders", MOCK_WOS);
      if (techId) {
        data = data.filter((wo: any) => wo.assigned_tech_id === Number(techId));
      }
      if (equipmentId) {
        data = data.filter((wo: any) => wo.equipment_id === Number(equipmentId));
      }
      if (status) {
        data = data.filter((wo: any) => wo.status === status);
      }
      return data;
    }
  },

  getWorkOrderById: async (id: number) => {
    try {
      return await request(`/work-orders/${id}`);
    } catch {
      const data = getMockData("work_orders", MOCK_WOS);
      const wo = data.find((x: any) => x.id === id);
      if (!wo) throw new Error("Ordre de travail non trouvé");
      return wo;
    }
  },

  initializeWorkOrderChecklist: async (id: number) => {
    return await request(`/work-orders/${id}/initialize-checklist`, { method: "POST" });
  },

  createWorkOrder: async (woData: any) => {
    try {
      return await request("/work-orders/", {
        method: "POST",
        body: JSON.stringify(woData)
      });
    } catch {
      const wos = getMockData("work_orders", MOCK_WOS);
      const eqs = getMockData("equipments", MOCK_EQUIPMENTS);
      const eq = eqs.find((x: any) => x.id === woData.equipment_id);
      
      const newWo = {
        ...woData,
        id: wos.length + 1,
        status: "Planifiée",
        equipment: eq ? { id: eq.id, equipment_id: eq.equipment_id, name: eq.name, status: eq.status } : { name: "Machine" },
        assigned_tech: woData.assigned_tech_id === 3 ? { id: 3, username: "tech1", full_name: "Lucas" } : { id: 4, username: "tech2", full_name: "Sophie" },
        checklist_items: (woData.checklist_items || []).map((x: any, index: number) => ({ id: wos.length * 10 + index, checked: false, ...x })),
        photos: []
      };
      
      wos.push(newWo);
      setMockData("work_orders", wos);
      
      // Update machine status if necessary
      if (eq) {
        if (newWo.type === "Urgente") eq.status = "En panne";
        else eq.status = "En maintenance";
        setMockData("equipments", eqs);
      }
      
      api.mockAddAuditLog(`Création ordre de travail #${newWo.id}`);
      return newWo;
    }
  },

  updateWorkOrder: async (id: number, woData: any) => {
    try {
      return await request(`/work-orders/${id}`, {
        method: "PUT",
        body: JSON.stringify(woData)
      });
    } catch {
      const wos = getMockData("work_orders", MOCK_WOS);
      const idx = wos.findIndex((x: any) => x.id === id);
      if (idx !== -1) {
        wos[idx] = { ...wos[idx], ...woData };
        
        if (woData.status === "Terminée") {
          wos[idx].closed_at = new Date().toISOString();
          
          // Re-establish machine status to running
          const eqs = getMockData("equipments", MOCK_EQUIPMENTS);
          const eq = eqs.find((x: any) => x.id === wos[idx].equipment_id);
          if (eq && (eq.status === "En panne" || eq.status === "En maintenance")) {
            eq.status = "En marche";
            setMockData("equipments", eqs);
          }
        }
        
        setMockData("work_orders", wos);
        api.mockAddAuditLog(`Modification ordre de travail #${id} (Statut: ${woData.status})`);
        return wos[idx];
      }
      throw new Error("Ordre de travail non trouvé");
    }
  },

  updateChecklistItem: async (itemId: number, checked: boolean, extraData = {}) => {
    try {
      let query = `checked=${checked}`;
      Object.entries(extraData).forEach(([k, v]) => {
        if (v !== null && v !== undefined) query += `&${k}=${encodeURIComponent((v as any).toString())}`;
      });
      return await request(`/work-orders/checklist-item/${itemId}?${query}`, { method: "PUT" });
    } catch {
      const wos = getMockData("work_orders", MOCK_WOS);
      let found = false;
      for (let wo of wos) {
        const item = wo.checklist_items.find((x: any) => x.id === itemId);
        if (item) {
          item.checked = checked;
          Object.assign(item, extraData);
          found = true;
          break;
        }
      }
      if (found) {
        setMockData("work_orders", wos);
        return { success: true };
      }
      throw new Error("Élément de checklist non trouvé");
    }
  },

  closeWorkOrderWithSignature: async (woId: number, duration: number, signature: string, comment = "", technicianName = "", startTime = "", endTime = "", photo: File | null = null) => {
    try {
      const form = new FormData();
      form.append("actual_duration", duration.toString());
      form.append("signature", signature);
      if (comment) form.append("comment", comment);
      if (technicianName) form.append("technician_name", technicianName);
      if (startTime) form.append("start_time", startTime);
      if (endTime) form.append("end_time", endTime);
      if (photo) form.append("photo", photo);

      return await request(`/work-orders/${woId}/close`, {
        method: "POST",
        body: form
      });
    } catch {
      const wos = getMockData("work_orders", MOCK_WOS);
      const wo = wos.find((x: any) => x.id === woId);
      if (wo) {
        wo.status = "Terminée";
        wo.actual_duration = duration;
        wo.closed_at = new Date().toISOString();
        wo.technician_name = technicianName;
        wo.started_at = startTime;
        wo.finished_at = endTime;
        
        // Find or create signature item
        let sigItem = wo.checklist_items.find((x: any) => x.type === "signature");
        if (sigItem) {
          sigItem.checked = true;
          sigItem.signature_data = signature;
          sigItem.comment = comment;
        } else {
          wo.checklist_items.push({
            id: Date.now(),
            description: "Signature clôture",
            checked: true,
            type: "signature",
            signature_data: signature,
            comment: comment
          });
        }
        
        // Restore equipment status
        const eqs = getMockData("equipments", MOCK_EQUIPMENTS);
        const eq = eqs.find((x: any) => x.id === wo.equipment_id);
        if (eq) {
          eq.status = "En marche";
          setMockData("equipments", eqs);
        }
        
        setMockData("work_orders", wos);
        api.mockAddAuditLog(`Clôture ordre de travail #${woId} avec signature`);
        
        // Add completion notification
        const notes = getMockData("notifications", MOCK_NOTIFICATIONS);
        notes.unshift({
          id: notes.length + 1,
          type: "maintenance_upcoming",
          message: `L'ordre de travail #${woId} sur ${eq ? eq.name : 'machine'} a été clôturé.`,
          is_read: false,
          created_at: new Date().toISOString()
        });
        setMockData("notifications", notes);
        
        return { success: true };
      }
      throw new Error("Ordre de travail non trouvé");
    }
  },

  // Spare Parts
  getSpareParts: async () => {
    try {
      return await request("/parts/");
    } catch {
      return getMockData("parts", MOCK_PARTS);
    }
  },

  createSparePart: async (partData: any) => {
    try {
      return await request("/parts/", { method: "POST", body: JSON.stringify(partData) });
    } catch {
      const parts = getMockData("parts", MOCK_PARTS);
      if (parts.some((part: any) => part.code.toLowerCase() === partData.code.toLowerCase())) throw new Error("Ce code de piece existe deja.");
      const suppliers = getMockData("suppliers", MOCK_SUPPLIERS);
      const newPart = { ...partData, id: Math.max(0, ...parts.map((part: any) => part.id)) + 1, supplier: suppliers.find((supplier: any) => supplier.id === partData.supplier_id) || null };
      parts.push(newPart);
      setMockData("parts", parts);
      api.mockAddAuditLog(`Creation piece ${newPart.code}`);
      return newPart;
    }
  },

  deleteSparePart: async (partId: number) => {
    try {
      return await request(`/parts/${partId}`, { method: "DELETE" });
    } catch (error) {
      if (error instanceof Error && !error.message.includes("Failed to fetch") && !error.message.includes("NetworkError")) throw error;
      const parts = getMockData("parts", MOCK_PARTS);
      const part = parts.find((x: any) => x.id === partId);
      const remaining = parts.filter((x: any) => x.id !== partId);
      setMockData("parts", remaining);
      if (part) api.mockAddAuditLog(`Suppression piece ${part.code}`);
      return { success: true };
    }
  },

  updateStock: async (partId: number, qty: number) => {
    try {
      return await request(`/parts/${partId}/stock?quantity=${qty}`, { method: "PUT" });
    } catch {
      const parts = getMockData("parts", MOCK_PARTS);
      const part = parts.find((x: any) => x.id === partId);
      if (part) {
        part.quantity = qty;
        setMockData("parts", parts);
        
        // Trigger alert and PO if below min
        if (qty <= part.min_stock) {
          const notes = getMockData("notifications", MOCK_NOTIFICATIONS);
          const msg = `Stock bas détecté pour '${part.name}' (Code: ${part.code}). Restant: ${qty}.`;
          
          if (!notes.find((n: any) => n.message === msg)) {
            notes.unshift({
              id: notes.length + 1,
              type: "stock_low",
              message: msg,
              is_read: false,
              created_at: new Date().toISOString()
            });
            setMockData("notifications", notes);
            
            // Auto PO
            const pos = getMockData("purchase_orders", MOCK_POS);
            const poNum = `BC-${new Date().toISOString().slice(0, 10).replace(/-/g, '')}-${part.id}`;
            pos.unshift({
              id: pos.length + 1,
              order_number: poNum,
              supplier_id: part.supplier_id,
              supplier: MOCK_SUPPLIERS.find(s => s.id === part.supplier_id) || {},
              status: "Besoin",
              order_date: new Date().toISOString(),
              total_amount: (part.max_stock - qty) * part.price,
              items: [{
                id: Date.now(),
                spare_part_id: part.id,
                quantity: part.max_stock - qty,
                unit_price: part.price,
                spare_part: part
              }]
            });
            setMockData("purchase_orders", pos);
          }
        }
        
        api.mockAddAuditLog(`Ajustement stock pièce ${part.code}: ${qty}`);
        return part;
      }
      throw new Error("Pièce non trouvée");
    }
  },

  // Suppliers & POs
  getSuppliers: async () => {
    try {
      return await request("/suppliers/overview/all");
    } catch {
      return getMockData("suppliers", MOCK_SUPPLIERS);
    }
  },

  createSupplier: async (supplierData: any) => {
    try {
      return await request("/suppliers/", {
        method: "POST",
        body: JSON.stringify(supplierData)
      });
    } catch {
      const data = getMockData("suppliers", MOCK_SUPPLIERS);
      const newSup = {
        ...supplierData,
        id: data.length + 1,
        orders_count: 0,
        total_spent: 0,
        last_purchase: null
      };
      data.push(newSup);
      setMockData("suppliers", data);
      api.mockAddAuditLog(`Création du fournisseur ${newSup.name}`);
      return newSup;
    }
  },

  updateSupplier: async (id: number, supplierData: any) => {
    try {
      return await request(`/suppliers/${id}`, {
        method: "PUT",
        body: JSON.stringify(supplierData)
      });
    } catch {
      const data = getMockData("suppliers", MOCK_SUPPLIERS);
      const idx = data.findIndex((x: any) => x.id === id);
      if (idx !== -1) {
        data[idx] = { ...data[idx], ...supplierData };
        setMockData("suppliers", data);
        api.mockAddAuditLog(`Mise à jour fournisseur ${data[idx].name}`);
        return data[idx];
      }
      throw new Error("Fournisseur non trouvé");
    }
  },

  getPurchaseOrders: async () => {
    try {
      return await request("/suppliers/purchase-orders/all");
    } catch {
      return getMockData("purchase_orders", MOCK_POS);
    }
  },

  updatePurchaseOrderStatus: async (poId: number, status: string) => {
    try {
      return await request(`/suppliers/purchase-orders/${poId}/status?status=${status}`, { method: "PUT" });
    } catch {
      const pos = getMockData("purchase_orders", MOCK_POS);
      const po = pos.find((x: any) => x.id === poId);
      if (po) {
        po.status = status;
        if (status === "Livré") {
          po.delivery_date = new Date().toISOString();
          // Add quantities to stock
          const parts = getMockData("parts", MOCK_PARTS);
          po.items.forEach((item: any) => {
            const p = parts.find((x: any) => x.id === item.spare_part_id);
            if (p) p.quantity += item.quantity;
          });
          setMockData("parts", parts);
        }
        setMockData("purchase_orders", pos);
        api.mockAddAuditLog(`Bon de commande ${po.order_number} mis à jour (${status})`);
        return po;
      }
      throw new Error("Bon de commande non trouvé");
    }
  },

  // Notifications
  getNotifications: async () => {
    try {
      return await request("/notifications/");
    } catch {
      return getMockData("notifications", MOCK_NOTIFICATIONS);
    }
  },

  markNotificationRead: async (id: number) => {
    try {
      return await request(`/notifications/${id}/read`, { method: "PUT" });
    } catch {
      const notes = getMockData("notifications", MOCK_NOTIFICATIONS);
      const note = notes.find((x: any) => x.id === id);
      if (note) {
        note.is_read = true;
        setMockData("notifications", notes);
        return note;
      }
      throw new Error("Notification non trouvée");
    }
  },

  markAllNotificationsRead: async () => {
    try {
      return await request("/notifications/mark-all-read", { method: "POST" });
    } catch {
      const notes = getMockData("notifications", MOCK_NOTIFICATIONS);
      notes.forEach((x: any) => x.is_read = true);
      setMockData("notifications", notes);
      return { success: true, count: notes.length };
    }
  },

  // Dashboard KPIs
  getDashboardKPIs: async () => {
    try {
      return await request("/dashboard/kpis");
    } catch {
      const eqs = getMockData("equipments", MOCK_EQUIPMENTS);
      const wos = getMockData("work_orders", MOCK_WOS);
      const parts = getMockData("parts", MOCK_PARTS);
      const pos = getMockData("purchase_orders", MOCK_POS);
      
      const total_eq = eqs.length;
      const running_eq = eqs.filter((x: any) => x.status === "En marche").length;
      const maint_eq = eqs.filter((x: any) => x.status === "En maintenance").length;
      const down_eq = eqs.filter((x: any) => x.status === "En panne").length;
      const out_eq = eqs.filter((x: any) => x.status === "Hors service").length;
      
      const open_wo = wos.filter((x: any) => ["Planifiée", "En cours", "En attente de pièces"].includes(x.status)).length;
      const closed_wo = wos.filter((x: any) => x.status === "Terminée").length;
      
      const parts_val = parts.reduce((acc: number, x: any) => acc + (x.quantity * x.price), 0);
      const low_stock = parts.filter((x: any) => x.quantity <= x.min_stock).length;
      
      const labor_hours = wos.reduce((acc: number, x: any) => acc + (x.actual_duration || 0.0), 0);
      const total_cost = (labor_hours * 45.0) + pos.filter((p: any) => p.status === "Livré").reduce((acc: number, p: any) => acc + p.total_amount, 0) + 1250.0;
      
      const availability = total_eq > 0 ? ((running_eq + maint_eq * 0.5) / total_eq) * 100.0 : 95.0;
      const oee = availability * 0.9 * 0.95;
      
      return {
        total_equipments: total_eq,
        running_equipments: running_eq,
        maintenance_equipments: maint_eq,
        down_equipments: down_eq,
        out_of_service_equipments: out_eq,
        open_work_orders: open_wo,
        closed_work_orders: closed_wo,
        total_maintenance_cost: Math.round(total_cost),
        spare_parts_value: Math.round(parts_val),
        low_stock_alerts_count: low_stock,
        oee: Math.round(oee * 10) / 10,
        mtbf_hours: 180.0,
        mttr_hours: 2.8,
        availability_percent: Math.round(availability * 10) / 10,
        total_failures: wos.filter((x: any) => ["Corrective", "Urgente"].includes(x.type)).length || 4,
        man_hours: Math.round(labor_hours * 10) / 10,
        energy_kwh: total_eq * 420.0,
        co2_emissions_kg: total_eq * 52.0,
        productivity_index: 85.5
      };
    }
  },

  getDashboardCharts: async () => {
    try {
      return await request("/dashboard/charts");
    } catch {
      const wos = getMockData("work_orders", MOCK_WOS);
      
      const prev = wos.filter((x: any) => x.type === "Préventive").length;
      const corr = wos.filter((x: any) => x.type === "Corrective").length;
      const pred = wos.filter((x: any) => x.type === "Prédictive").length;
      const urg = wos.filter((x: any) => x.type === "Urgente").length;
      
      return {
        cost_evolution: [
          { month: "Janv", cost: 4200, budget: 5000 },
          { month: "Févr", cost: 4800, budget: 5000 },
          { month: "Mars", cost: 5100, budget: 5000 },
          { month: "Avril", cost: 3900, budget: 5000 },
          { month: "Mai", cost: 4300, budget: 5000 },
          { month: "Juin", cost: 4600, budget: 5000 }
        ],
        breakdown_evolution: [
          { month: "Janv", count: 4 },
          { month: "Févr", count: 6 },
          { month: "Mars", count: 8 },
          { month: "Avril", count: 3 },
          { month: "Mai", count: 5 },
          { month: "Juin", count: 7 }
        ],
        type_distribution: [
          { name: "Préventive", value: prev || 5, color: "#3b82f6" },
          { name: "Corrective", value: corr || 8, color: "#f59e0b" },
          { name: "Prédictive", value: pred || 2, color: "#10b981" },
          { name: "Urgente", value: urg || 3, color: "#ef4444" }
        ]
      };
    }
  },

  // Admin Logs
  getAuditLogs: async () => {
    try {
      return await request("/admin/audit-logs");
    } catch {
      return getMockData("audit_logs", MOCK_LOGS);
    }
  },

  // Helper mock audit logger
  mockAddAuditLog: (action: string) => {
    const logs = getMockData("audit_logs", MOCK_LOGS);
    const userStr = localStorage.getItem("gmao_user");
    const user = userStr ? JSON.parse(userStr) : { username: "manager", full_name: "Pierre Responsable" };
    
    logs.unshift({
      id: Date.now(),
      user_id: user.username === "admin" ? 1 : 2,
      user: { username: user.username, full_name: user.full_name },
      action: action,
      target_type: null,
      target_id: null,
      timestamp: new Date().toISOString()
    });
    setMockData("audit_logs", logs);
  },

  triggerTelemetryAnomaly: async (machineCode: string) => {
    try {
      return await request(`/telemetry/trigger?machine_code=${encodeURIComponent(machineCode)}`, { method: "POST" });
    } catch {
      console.warn("FastAPI backend is offline. Simulated anomaly triggered locally in frontend.");
    }
  },

  resetTelemetry: async () => {
    try {
      return await request("/telemetry/reset", { method: "POST" });
    } catch {
      console.warn("FastAPI backend is offline. Telemetry reset locally.");
    }
  },

  getTelemetryWebSocket: () => {
    const token = localStorage.getItem("gmao_token");
    const query = token ? `?token=${encodeURIComponent(token)}` : "";
    return new WebSocket(`${API_WS_URL}/telemetry/ws${query}`);
  },

  translateBatch: async (texts: string[], targetLang: string): Promise<Record<string, string>> => {
    try {
      const res = await request("/translate/batch", {
        method: "POST",
        body: JSON.stringify({ texts, target_lang: targetLang })
      });
      return res.translations || {};
    } catch {
      const identity: Record<string, string> = {};
      texts.forEach((t) => { identity[t] = t; });
      return identity;
    }
  }
};
