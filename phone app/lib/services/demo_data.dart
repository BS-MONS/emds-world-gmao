/// In-memory fixture data for "Mode démo" (Network.demoMode == true).
///
/// Every record here is a plain JSON-shaped Map, mirroring exactly what the
/// real backend would send/accept — so it can be fed straight into the same
/// `Model.fromJson` factories the network layer already uses, and CRUD is
/// just mutating these maps. Nothing here ever touches the network; a fresh
/// app launch resets everything back to this seed data.
class DemoData {
  DemoData._();

  static int _nextId = 9000;
  static int nextId() => _nextId++;

  static final List<Map<String, dynamic>> categories = [
    {'id': 11, 'name': 'Compresseurs'},
    {'id': 12, 'name': 'Convoyage'},
    {'id': 13, 'name': 'Presses'},
    {'id': 14, 'name': 'Climatisation'},
    {'id': 15, 'name': 'Pompes'},
    {'id': 16, 'name': 'Manutention'},
  ];

  static final List<Map<String, dynamic>> departments = [
    {'id': 21, 'name': 'Atelier A'},
    {'id': 22, 'name': 'Atelier B'},
    {'id': 23, 'name': 'Entrepôt'},
  ];

  static final List<Map<String, dynamic>> locations = [
    {'id': 31, 'name': 'Ligne 1'},
    {'id': 32, 'name': 'Ligne 2'},
    {'id': 33, 'name': 'Zone de stockage'},
  ];

  static final List<Map<String, dynamic>> roles = [
    {'id': 1, 'name': 'Admin', 'permissions': null},
    {'id': 2, 'name': 'Responsable Maintenance', 'permissions': null},
    {'id': 3, 'name': 'Technicien', 'permissions': null},
  ];

  static final List<Map<String, dynamic>> suppliers = [
    {
      'id': 301,
      'name': 'TechIndus SARL',
      'address': 'Zone industrielle, Casablanca',
      'contact_name': 'Rachid Bennani',
      'email': 'contact@techindus.ma',
      'phone': '+212 522 000 001',
      'website': 'https://techindus.example.com',
      'delivery_time': 5,
      'rating': 4.5,
    },
    {
      'id': 302,
      'name': 'Pièces Maroc',
      'address': 'Route de Rabat, Tanger',
      'contact_name': 'Sanae El Idrissi',
      'email': 'commercial@piecesmaroc.ma',
      'phone': '+212 539 000 002',
      'website': null,
      'delivery_time': 8,
      'rating': 4.0,
    },
    {
      'id': 303,
      'name': 'EuroMaint Distribution',
      'address': 'Lyon, France',
      'contact_name': 'Marc Dubois',
      'email': 'sales@euromaint.example.com',
      'phone': '+33 4 00 00 00 03',
      'website': 'https://euromaint.example.com',
      'delivery_time': 12,
      'rating': 3.5,
    },
  ];

  static Map<String, dynamic>? supplierFor(int? id) =>
      id == null ? null : suppliers.where((s) => s['id'] == id).cast<Map<String, dynamic>?>().firstOrNull;

  static final List<Map<String, dynamic>> spareParts = [
    {
      'id': 201,
      'code': 'RLT-6205',
      'name': 'Roulement à billes 6205',
      'description': 'Roulement standard pour moteurs et convoyeurs',
      'location': 'Magasin A - Rayon 3',
      'quantity': 42,
      'min_stock': 10,
      'max_stock': 100,
      'price': 85.0,
      'lead_time': 5,
      'supplier_id': 301,
    },
    {
      'id': 202,
      'code': 'CRR-HYD-20',
      'name': 'Courroie hydraulique 20mm',
      'description': null,
      'location': 'Magasin A - Rayon 5',
      'quantity': 3,
      'min_stock': 8,
      'max_stock': 40,
      'price': 210.5,
      'lead_time': 10,
      'supplier_id': 302,
    },
    {
      'id': 203,
      'code': 'FLT-AIR-12',
      'name': "Filtre à air compresseur",
      'description': null,
      'location': 'Magasin B - Rayon 1',
      'quantity': 15,
      'min_stock': 5,
      'max_stock': 60,
      'price': 45.9,
      'lead_time': 4,
      'supplier_id': 301,
    },
    {
      'id': 204,
      'code': 'JNT-ETH-08',
      'name': 'Joint d\'étanchéité 8mm',
      'description': null,
      'location': 'Magasin B - Rayon 2',
      'quantity': 1,
      'min_stock': 6,
      'max_stock': 50,
      'price': 12.0,
      'lead_time': 3,
      'supplier_id': 303,
    },
    {
      'id': 205,
      'code': 'HUI-HYD-5L',
      'name': 'Huile hydraulique (bidon 5L)',
      'description': null,
      'location': 'Magasin A - Rayon 8',
      'quantity': 26,
      'min_stock': 10,
      'max_stock': 80,
      'price': 68.0,
      'lead_time': 6,
      'supplier_id': 302,
    },
    {
      'id': 206,
      'code': 'CAB-ELEC-3G25',
      'name': 'Câble électrique 3G2.5',
      'description': null,
      'location': 'Magasin B - Rayon 4',
      'quantity': 60,
      'min_stock': 15,
      'max_stock': 150,
      'price': 3.2,
      'lead_time': 7,
      'supplier_id': 303,
    },
  ];

  static Map<String, dynamic>? findSparePart(int id) =>
      spareParts.where((p) => p['id'] == id).cast<Map<String, dynamic>?>().firstOrNull;

  static Map<String, dynamic> _linkedSparePart(Map<String, dynamic> part) => {
        'id': part['id'],
        'code': part['code'],
        'name': part['name'],
        'location': part['location'],
        'quantity': part['quantity'],
        'min_stock': part['min_stock'],
      };

  static final List<Map<String, dynamic>> equipments = [
    {
      'id': 1,
      'equipment_id': 'CA-01',
      'name': "Compresseur d'air principal",
      'model': 'GA 37',
      'manufacturer': 'Atlas Copco',
      'status': 'En marche',
      'serial_number': 'AC-2019-0451',
      'production_line': 'Ligne 1',
      'date_installed': '2019-03-12T00:00:00',
      'date_warranty_end': '2024-03-12T00:00:00',
      'description': "Alimente le réseau d'air comprimé de l'atelier A.",
      'notes': null,
      'category_id': 11,
      'department_id': 21,
      'location_id': 31,
      'photo_main': null,
      'next_maintenance': '2026-09-25T00:00:00',
      'health_score': 82,
      'health_label': 'Bon',
      'documents': [],
      'timeline': [],
    },
    {
      'id': 2,
      'equipment_id': 'CV-02',
      'name': 'Convoyeur principal',
      'model': 'CV-800',
      'manufacturer': 'Interroll',
      'status': 'En marche',
      'serial_number': 'CV-2020-1187',
      'production_line': 'Ligne 1',
      'date_installed': '2020-06-01T00:00:00',
      'date_warranty_end': null,
      'description': "Transporte les pièces entre les postes d'assemblage.",
      'notes': null,
      'category_id': 12,
      'department_id': 21,
      'location_id': 31,
      'photo_main': null,
      'next_maintenance': '2026-10-02T00:00:00',
      'health_score': 91,
      'health_label': 'Excellent',
      'documents': [],
      'timeline': [],
    },
    {
      'id': 3,
      'equipment_id': 'PH-03',
      'name': 'Presse hydraulique',
      'model': 'PH-250T',
      'manufacturer': 'Schuler',
      'status': 'En maintenance',
      'serial_number': 'PH-2017-0098',
      'production_line': 'Ligne 2',
      'date_installed': '2017-11-20T00:00:00',
      'date_warranty_end': '2022-11-20T00:00:00',
      'description': 'Presse pour emboutissage de tôles.',
      'notes': 'Vibrations anormales signalées la semaine dernière.',
      'category_id': 13,
      'department_id': 22,
      'location_id': 32,
      'photo_main': null,
      'next_maintenance': '2026-09-14T00:00:00',
      'health_score': 45,
      'health_label': 'Moyen',
      'documents': [],
      'timeline': [],
    },
    {
      'id': 4,
      'equipment_id': 'GF-04',
      'name': 'Groupe froid',
      'model': 'RXi 210',
      'manufacturer': 'Carrier',
      'status': 'En panne',
      'serial_number': 'GF-2015-0332',
      'production_line': 'Ligne 2',
      'date_installed': '2015-04-08T00:00:00',
      'date_warranty_end': null,
      'description': "Climatisation industrielle de l'atelier B.",
      'notes': 'Compresseur en panne, pièce en commande.',
      'category_id': 14,
      'department_id': 22,
      'location_id': 32,
      'photo_main': null,
      'next_maintenance': '2026-09-13T00:00:00',
      'health_score': 20,
      'health_label': 'Critique',
      'documents': [],
      'timeline': [],
    },
    {
      'id': 5,
      'equipment_id': 'PC-05',
      'name': 'Pompe centrifuge',
      'model': 'NK 65-200',
      'manufacturer': 'Grundfos',
      'status': 'En marche',
      'serial_number': 'PC-2021-0765',
      'production_line': 'Ligne 1',
      'date_installed': '2021-01-15T00:00:00',
      'date_warranty_end': '2026-01-15T00:00:00',
      'description': 'Circulation du fluide de refroidissement.',
      'notes': null,
      'category_id': 15,
      'department_id': 21,
      'location_id': 31,
      'photo_main': null,
      'next_maintenance': '2026-11-01T00:00:00',
      'health_score': 76,
      'health_label': 'Bon',
      'documents': [],
      'timeline': [],
    },
    {
      'id': 6,
      'equipment_id': 'CE-06',
      'name': 'Chariot élévateur',
      'model': 'EFG 216',
      'manufacturer': 'Jungheinrich',
      'status': 'Hors service',
      'serial_number': 'CE-2012-0044',
      'production_line': null,
      'date_installed': '2012-09-01T00:00:00',
      'date_warranty_end': null,
      'description': 'Manutention des palettes en entrepôt.',
      'notes': 'Réformé, en attente de remplacement.',
      'category_id': 16,
      'department_id': 23,
      'location_id': 33,
      'photo_main': null,
      'next_maintenance': null,
      'health_score': 10,
      'health_label': 'Critique',
      'documents': [],
      'timeline': [],
    },
  ];

  static Map<String, dynamic>? findEquipment(int id) =>
      equipments.where((e) => e['id'] == id).cast<Map<String, dynamic>?>().firstOrNull;

  static List<Map<String, dynamic>> maintenanceHistoryFor(int equipmentId) => workOrders
      .where((w) => w['equipment']['id'] == equipmentId && w['status'] == 'Terminée')
      .map((w) => {
            'id': w['id'],
            'title': w['title'],
            'type': w['type'],
            'status': w['status'],
            'closed_at': w['closed_at'],
            'report_available': false,
            'report_url': null,
            'actual_duration': w['actual_duration'],
            'technician': w['assigned_tech'] != null ? w['assigned_tech']['full_name'] : null,
          })
      .toList();

  static List<Map<String, dynamic>> sparePartsFor(int equipmentId) {
    // Simple deterministic pairing so every machine shows a couple of linked parts.
    switch (equipmentId) {
      case 1:
        return [_linkedSparePart(spareParts[0]), _linkedSparePart(spareParts[2])];
      case 2:
        return [_linkedSparePart(spareParts[0])];
      case 3:
        return [_linkedSparePart(spareParts[1]), _linkedSparePart(spareParts[4])];
      case 4:
        return [_linkedSparePart(spareParts[3])];
      case 5:
        return [_linkedSparePart(spareParts[4])];
      default:
        return [];
    }
  }

  static Map<String, dynamic> hydrateEquipment(Map<String, dynamic> raw, {bool overview = false}) {
    Map<String, dynamic>? ref(List<Map<String, dynamic>> list, dynamic id) =>
        id == null ? null : list.where((e) => e['id'] == id).cast<Map<String, dynamic>?>().firstOrNull;
    final supplier = overview ? supplierFor((raw['id'] as int).isEven ? 301 : 302) : null;
    return {
      ...raw,
      'category': ref(categories, raw['category_id']),
      'department': ref(departments, raw['department_id']),
      'location': ref(locations, raw['location_id']),
      if (overview) ...{
        'supplier': supplier,
        'maintenance_history': maintenanceHistoryFor(raw['id'] as int),
        'maintenance_plans': [
          {
            'id': (raw['id'] as int) * 10,
            'title': 'Entretien préventif trimestriel',
            'next_due': raw['next_maintenance'] ?? DateTime.now().toIso8601String(),
            'checklist_items': [1, 2, 3],
          }
        ],
        'spare_parts': sparePartsFor(raw['id'] as int),
      }
    };
  }

  // ---------------------------------------------------------------------
  // Work orders
  // ---------------------------------------------------------------------

  static final _tech = {'username': 'j.martin', 'full_name': 'Julie Martin'};
  static final _tech2 = {'username': 'k.amrani', 'full_name': 'Karim Amrani'};

  static Map<String, dynamic> _eqRef(int id) {
    final e = findEquipment(id)!;
    return {'id': e['id'], 'equipment_id': e['equipment_id'], 'name': e['name'], 'status': e['status']};
  }

  static final List<Map<String, dynamic>> workOrders = [
    {
      'id': 101,
      'title': "Entretien préventif — Compresseur d'air",
      'description': 'Vidange, remplacement filtre à air, contrôle pression.',
      'type': 'Préventive',
      'status': 'Planifiée',
      'priority': 'Moyenne',
      'scheduled_date': '2026-09-15T09:00:00',
      'estimated_duration': 1.5,
      'actual_duration': null,
      'closed_at': null,
      'equipment': _eqRef(1),
      'assigned_tech': _tech,
      'checklist_items': [
        {'id': 1001, 'work_order_id': 101, 'description': "Vérifier niveau d'huile", 'checked': false, 'type': 'checkbox'},
        {'id': 1002, 'work_order_id': 101, 'description': 'Pression mesurée', 'checked': false, 'type': 'number', 'numeric_unit': 'bar'},
        {'id': 1003, 'work_order_id': 101, 'description': 'Remplacer le filtre à air', 'checked': false, 'type': 'checkbox'},
        {'id': 1004, 'work_order_id': 101, 'description': 'Test de sécurité', 'checked': false, 'type': 'pass_fail'},
        {'id': 1005, 'work_order_id': 101, 'description': 'Signature technicien', 'checked': false, 'type': 'signature'},
      ],
    },
    {
      'id': 102,
      'title': 'Intervention correctif — Presse hydraulique',
      'description': 'Vibrations anormales signalées par la ligne 2.',
      'type': 'Corrective',
      'status': 'En cours',
      'priority': 'Haute',
      'scheduled_date': '2026-09-12T08:00:00',
      'estimated_duration': 3.0,
      'actual_duration': null,
      'closed_at': null,
      'equipment': _eqRef(3),
      'assigned_tech': _tech2,
      'checklist_items': [
        {'id': 1006, 'work_order_id': 102, 'description': 'Contrôle des flexibles hydrauliques', 'checked': true, 'type': 'checkbox'},
        {'id': 1007, 'work_order_id': 102, 'description': 'Serrage des fixations', 'checked': false, 'type': 'checkbox'},
        {'id': 1008, 'work_order_id': 102, 'description': 'Vibration résiduelle', 'checked': false, 'type': 'number', 'numeric_unit': 'mm/s'},
        {'id': 1009, 'work_order_id': 102, 'description': 'Signature technicien', 'checked': false, 'type': 'signature'},
      ],
    },
    {
      'id': 103,
      'title': 'Réparation urgente — Groupe froid',
      'description': "Panne compresseur, atelier B à l'arrêt partiel.",
      'type': 'Corrective',
      'status': 'Assignée',
      'priority': 'Urgente',
      'scheduled_date': '2026-09-13T07:30:00',
      'estimated_duration': 4.0,
      'actual_duration': null,
      'closed_at': null,
      'equipment': _eqRef(4),
      'assigned_tech': _tech,
      'checklist_items': [
        {'id': 1010, 'work_order_id': 103, 'description': 'Diagnostic électrique', 'checked': false, 'type': 'checkbox'},
        {'id': 1011, 'work_order_id': 103, 'description': 'Remplacement compresseur', 'checked': false, 'type': 'checkbox'},
        {'id': 1012, 'work_order_id': 103, 'description': 'Test fonctionnel', 'checked': false, 'type': 'pass_fail'},
        {'id': 1013, 'work_order_id': 103, 'description': 'Signature technicien', 'checked': false, 'type': 'signature'},
      ],
    },
    {
      'id': 104,
      'title': 'Contrôle mensuel — Convoyeur principal',
      'description': null,
      'type': 'Préventive',
      'status': 'Planifiée',
      'priority': 'Basse',
      'scheduled_date': '2026-09-20T10:00:00',
      'estimated_duration': 1.0,
      'actual_duration': null,
      'closed_at': null,
      'equipment': _eqRef(2),
      'assigned_tech': _tech2,
      'checklist_items': [
        {'id': 1014, 'work_order_id': 104, 'description': 'Contrôle tension courroie', 'checked': false, 'type': 'checkbox'},
        {'id': 1015, 'work_order_id': 104, 'description': 'Lubrification des paliers', 'checked': false, 'type': 'checkbox'},
        {'id': 1016, 'work_order_id': 104, 'description': 'Signature technicien', 'checked': false, 'type': 'signature'},
      ],
    },
    {
      'id': 105,
      'title': 'Entretien préventif — Pompe centrifuge',
      'description': null,
      'type': 'Préventive',
      'status': 'Terminée',
      'priority': 'Moyenne',
      'scheduled_date': '2026-08-28T09:00:00',
      'estimated_duration': 1.5,
      'actual_duration': 1.25,
      'closed_at': '2026-08-28T10:20:00',
      'equipment': _eqRef(5),
      'assigned_tech': _tech,
      'checklist_items': [
        {'id': 1017, 'work_order_id': 105, 'description': "Contrôle de l'étanchéité", 'checked': true, 'type': 'checkbox'},
        {'id': 1018, 'work_order_id': 105, 'description': 'Débit mesuré', 'checked': true, 'type': 'number', 'numeric_unit': 'm3/h', 'numeric_value': 42.0},
        {'id': 1019, 'work_order_id': 105, 'description': 'Test de sécurité', 'checked': true, 'type': 'pass_fail', 'pass_fail': 'Pass'},
        {'id': 1020, 'work_order_id': 105, 'description': 'Signature technicien', 'checked': true, 'type': 'signature'},
      ],
    },
    {
      'id': 106,
      'title': "Vérification annuelle — Compresseur d'air",
      'description': null,
      'type': 'Préventive',
      'status': 'Terminée',
      'priority': 'Moyenne',
      'scheduled_date': '2026-07-10T09:00:00',
      'estimated_duration': 2.0,
      'actual_duration': 2.1,
      'closed_at': '2026-07-10T11:10:00',
      'equipment': _eqRef(1),
      'assigned_tech': _tech2,
      'checklist_items': [
        {'id': 1021, 'work_order_id': 106, 'description': 'Contrôle général', 'checked': true, 'type': 'checkbox'},
        {'id': 1022, 'work_order_id': 106, 'description': 'Pression mesurée', 'checked': true, 'type': 'number', 'numeric_unit': 'bar', 'numeric_value': 7.2},
        {'id': 1023, 'work_order_id': 106, 'description': 'Signature technicien', 'checked': true, 'type': 'signature'},
      ],
    },
  ];

  static Map<String, dynamic>? findWorkOrder(int id) =>
      workOrders.where((w) => w['id'] == id).cast<Map<String, dynamic>?>().firstOrNull;

  static Map<String, dynamic>? findChecklistItem(int itemId) {
    for (final wo in workOrders) {
      for (final item in (wo['checklist_items'] as List)) {
        if (item['id'] == itemId) return item as Map<String, dynamic>;
      }
    }
    return null;
  }

  // ---------------------------------------------------------------------
  // Purchase orders
  // ---------------------------------------------------------------------

  static final List<Map<String, dynamic>> purchaseOrders = [
    {
      'id': 401,
      'order_number': 'PO-2026-041',
      'status': 'Commandé',
      'total_amount': 631.5,
      'order_date': '2026-09-05T00:00:00',
      'delivery_date': null,
      'supplier': suppliers[1],
      'items': [
        {'id': 4011, 'quantity': 3, 'unit_price': 210.5, 'spare_part': spareParts[1]},
      ],
    },
    {
      'id': 402,
      'order_number': 'PO-2026-039',
      'status': 'Livré',
      'total_amount': 91.8,
      'order_date': '2026-08-20T00:00:00',
      'delivery_date': '2026-08-27T00:00:00',
      'supplier': suppliers[0],
      'items': [
        {'id': 4021, 'quantity': 2, 'unit_price': 45.9, 'spare_part': spareParts[2]},
      ],
    },
    {
      'id': 403,
      'order_number': 'PO-2026-042',
      'status': 'Besoin',
      'total_amount': 12.0,
      'order_date': '2026-09-11T00:00:00',
      'delivery_date': null,
      'supplier': suppliers[2],
      'items': [
        {'id': 4031, 'quantity': 1, 'unit_price': 12.0, 'spare_part': spareParts[3]},
      ],
    },
  ];

  // ---------------------------------------------------------------------
  // Users & audit log
  // ---------------------------------------------------------------------

  static final List<Map<String, dynamic>> users = [
    {'id': 501, 'username': 'admin', 'email': 'admin@emds.example.com', 'phone': null, 'full_name': 'Amine Alaoui', 'is_active': true, 'role': roles[0]},
    {'id': 502, 'username': 'r.responsable', 'email': 'r.responsable@emds.example.com', 'phone': null, 'full_name': 'Sara Idrissi', 'is_active': true, 'role': roles[1]},
    {'id': 503, 'username': 'j.martin', 'email': 'j.martin@emds.example.com', 'phone': '+212 600 000 003', 'full_name': 'Julie Martin', 'is_active': true, 'role': roles[2]},
    {'id': 504, 'username': 'k.amrani', 'email': 'k.amrani@emds.example.com', 'phone': '+212 600 000 004', 'full_name': 'Karim Amrani', 'is_active': false, 'role': roles[2]},
  ];

  static final List<Map<String, dynamic>> auditLogs = [
    {'id': 601, 'user_id': 501, 'user': {'username': 'admin'}, 'action': "Clôture de l'intervention #105", 'target_type': 'work_order', 'target_id': 105, 'timestamp': '2026-08-28T10:20:00'},
    {'id': 602, 'user_id': 502, 'user': {'username': 'r.responsable'}, 'action': 'Commande fournisseur PO-2026-041 créée', 'target_type': 'purchase_order', 'target_id': 401, 'timestamp': '2026-09-05T09:12:00'},
    {'id': 603, 'user_id': 501, 'user': {'username': 'admin'}, 'action': 'Création utilisateur k.amrani', 'target_type': 'user', 'target_id': 504, 'timestamp': '2026-07-01T14:03:00'},
    {'id': 604, 'user_id': 503, 'user': {'username': 'j.martin'}, 'action': 'Intervention #102 assignée', 'target_type': 'work_order', 'target_id': 102, 'timestamp': '2026-09-12T07:45:00'},
    {'id': 605, 'user_id': 501, 'user': {'username': 'admin'}, 'action': 'Ajustement stock CRR-HYD-20 (-2)', 'target_type': 'spare_part', 'target_id': 202, 'timestamp': '2026-09-10T16:30:00'},
  ];

  // ---------------------------------------------------------------------
  // Predictive maintenance
  // ---------------------------------------------------------------------

  static String _riskLevel(double score) {
    if (score >= 70) return 'Critique';
    if (score >= 45) return 'Élevée';
    if (score >= 20) return 'Modérée';
    return 'Faible';
  }

  static Map<String, dynamic> atRiskFor(Map<String, dynamic> eq) {
    final health = (eq['health_score'] ?? 100) as int;
    final score = (100 - health).toDouble();
    return {
      'equipment_id': eq['id'],
      'equipment_code': eq['equipment_id'],
      'equipment_name': eq['name'],
      'status': eq['status'],
      'risk_score': score,
      'risk_level': _riskLevel(score),
      'risk_class': eq['status'] == 'En panne' || eq['status'] == 'Hors service' ? 'down' : 'running',
    };
  }

  static Map<String, dynamic> riskDetailFor(Map<String, dynamic> eq) {
    final health = (eq['health_score'] ?? 100) as int;
    final score = (100 - health).toDouble();
    return {
      'equipment_id': eq['id'],
      'risk_score': score,
      'risk_level': _riskLevel(score),
      'risk_class': eq['status'] == 'En panne' || eq['status'] == 'Hors service' ? 'down' : 'running',
      'basis': 'heuristic',
      'trained_on_samples': 0,
      'prediction_window_days': 30,
      'top_factors': [
        {'key': "Âge de l'équipement", 'value': _ageYears(eq['date_installed'] as String?)},
        {'key': 'Interventions correctives récentes', 'value': workOrders.where((w) => w['equipment']['id'] == eq['id'] && w['type'] == 'Corrective').length},
        {'key': 'Score de santé', 'value': health},
      ],
    };
  }

  static int _ageYears(String? isoDate) {
    if (isoDate == null) return 0;
    final d = DateTime.tryParse(isoDate);
    if (d == null) return 0;
    return (DateTime.now().difference(d).inDays / 365).floor();
  }

  // ---------------------------------------------------------------------
  // Dashboard KPIs
  // ---------------------------------------------------------------------

  static Map<String, dynamic> dashboardKpis() {
    int countStatus(String s) => equipments.where((e) => e['status'] == s).length;
    final open = workOrders.where((w) => w['status'] != 'Terminée').length;
    final closed = workOrders.where((w) => w['status'] == 'Terminée').length;
    final sparePartsValue = spareParts.fold<double>(0, (sum, p) => sum + (p['quantity'] as int) * (p['price'] as double));
    final lowStock = spareParts.where((p) => (p['quantity'] as int) <= (p['min_stock'] as int)).length;
    return {
      'total_equipments': equipments.length,
      'running_equipments': countStatus('En marche'),
      'maintenance_equipments': countStatus('En maintenance'),
      'down_equipments': countStatus('En panne'),
      'out_of_service_equipments': countStatus('Hors service'),
      'open_work_orders': open,
      'closed_work_orders': closed,
      'total_maintenance_cost': 18450.0,
      'spare_parts_value': sparePartsValue,
      'low_stock_alerts_count': lowStock,
      'oee': 78.4,
      'mtbf_hours': 312.0,
      'mttr_hours': 4.6,
      'availability_percent': 94.2,
      'total_failures': workOrders.where((w) => w['type'] == 'Corrective').length,
    };
  }
}

extension FirstOrNullExt<T> on Iterable<T> {
  T? get firstOrNull => isEmpty ? null : first;
}
