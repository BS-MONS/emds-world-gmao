/// Mirrors backend/app/schemas/schemas.py: Category, Department, Location,
/// Supplier, Equipment.

class NamedRef {
  final int id;
  final String name;
  NamedRef({required this.id, required this.name});
  factory NamedRef.fromJson(Map<String, dynamic> json) => NamedRef(id: json['id'] as int, name: (json['name'] ?? '') as String);
}

class Supplier {
  final int id;
  final String name;
  final String? address;
  final String? contactName;
  final String? email;
  final String? phone;
  final String? website;
  final int? deliveryTime;
  final double? rating;

  Supplier({
    required this.id,
    required this.name,
    this.address,
    this.contactName,
    this.email,
    this.phone,
    this.website,
    this.deliveryTime,
    this.rating,
  });

  factory Supplier.fromJson(Map<String, dynamic> json) => Supplier(
        id: json['id'] as int,
        name: (json['name'] ?? '') as String,
        address: json['address'] as String?,
        contactName: json['contact_name'] as String?,
        email: json['email'] as String?,
        phone: json['phone'] as String?,
        website: json['website'] as String?,
        deliveryTime: json['delivery_time'] as int?,
        rating: (json['rating'] as num?)?.toDouble(),
      );

  Map<String, dynamic> toJson() => {
        'name': name,
        'address': address,
        'contact_name': contactName,
        'email': email,
        'phone': phone,
        'website': website,
        'delivery_time': deliveryTime,
        'rating': rating,
      };
}

class EquipmentPhoto {
  final int id;
  final String fileUrl;
  final bool isMain;
  EquipmentPhoto({required this.id, required this.fileUrl, required this.isMain});
  factory EquipmentPhoto.fromJson(Map<String, dynamic> json) => EquipmentPhoto(
        id: json['id'] as int,
        fileUrl: (json['file_url'] ?? '') as String,
        isMain: (json['is_main'] ?? false) as bool,
      );
}

class TimelineEvent {
  final DateTime date;
  final String kind;
  final String label;
  final String? status;
  TimelineEvent({required this.date, required this.kind, required this.label, this.status});
  factory TimelineEvent.fromJson(Map<String, dynamic> json) => TimelineEvent(
        date: DateTime.parse(json['date'] as String),
        kind: (json['kind'] ?? '') as String,
        label: (json['label'] ?? '') as String,
        status: json['status'] as String?,
      );
}

class MaintenanceHistoryEntry {
  final int id;
  final String title;
  final String type;
  final String status;
  final DateTime? closedAt;
  final bool reportAvailable;
  final String? reportUrl;
  final double? actualDuration;
  final String? technician;
  MaintenanceHistoryEntry({
    required this.id,
    required this.title,
    required this.type,
    required this.status,
    this.closedAt,
    required this.reportAvailable,
    this.reportUrl,
    this.actualDuration,
    this.technician,
  });
  factory MaintenanceHistoryEntry.fromJson(Map<String, dynamic> json) => MaintenanceHistoryEntry(
        id: json['id'] as int,
        title: (json['title'] ?? '') as String,
        type: (json['type'] ?? '') as String,
        status: (json['status'] ?? '') as String,
        closedAt: json['closed_at'] != null ? DateTime.tryParse(json['closed_at'] as String) : null,
        reportAvailable: (json['report_available'] ?? false) as bool,
        reportUrl: json['report_url'] as String?,
        actualDuration: (json['actual_duration'] as num?)?.toDouble(),
        technician: json['technician'] as String?,
      );
}

class MaintenancePlanSummary {
  final int id;
  final String title;
  final DateTime nextDue;
  final int checklistItemCount;
  MaintenancePlanSummary({required this.id, required this.title, required this.nextDue, required this.checklistItemCount});
  factory MaintenancePlanSummary.fromJson(Map<String, dynamic> json) => MaintenancePlanSummary(
        id: json['id'] as int,
        title: (json['title'] ?? '') as String,
        nextDue: DateTime.parse(json['next_due'] as String),
        checklistItemCount: ((json['checklist_items'] as List?) ?? const []).length,
      );
}

class EquipmentDocument {
  final int id;
  final String name;
  final String type;
  final String fileUrl;
  EquipmentDocument({required this.id, required this.name, required this.type, required this.fileUrl});
  factory EquipmentDocument.fromJson(Map<String, dynamic> json) => EquipmentDocument(
        id: json['id'] as int,
        name: (json['name'] ?? '') as String,
        type: (json['type'] ?? '') as String,
        fileUrl: (json['file_url'] ?? '') as String,
      );
}

class LinkedSparePart {
  final int id;
  final String code;
  final String name;
  final String? location;
  final int quantity;
  final int minStock;
  LinkedSparePart({required this.id, required this.code, required this.name, this.location, required this.quantity, required this.minStock});
  factory LinkedSparePart.fromJson(Map<String, dynamic> json) => LinkedSparePart(
        id: json['id'] as int,
        code: (json['code'] ?? '') as String,
        name: (json['name'] ?? '') as String,
        location: json['location'] as String?,
        quantity: (json['quantity'] ?? 0) as int,
        minStock: (json['min_stock'] ?? 0) as int,
      );
}

class Equipment {
  final int id;
  final String code;
  final String name;
  final String? model;
  final String? manufacturer;
  final String status;
  final String? serialNumber;
  final String? productionLine;
  final DateTime? dateInstalled;
  final DateTime? dateWarrantyEnd;
  final String? description;
  final String? notes;
  final NamedRef? category;
  final NamedRef? department;
  final NamedRef? location;
  final int? categoryId;
  final int? departmentId;
  final int? locationId;
  // Only populated by GET /equipments/overview (see Network.getEquipmentsOverview),
  // not the plain GET /equipments/ list — null/empty when fetched from the latter.
  final NamedRef? supplier;
  final String? photoMain;
  final DateTime? nextMaintenance;
  final int? healthScore;
  final String? healthLabel;
  final List<EquipmentPhoto> photos;
  final List<TimelineEvent> timeline;
  final List<MaintenancePlanSummary> maintenancePlans;
  final List<MaintenanceHistoryEntry> maintenanceHistory;
  final List<EquipmentDocument> documents;
  final List<LinkedSparePart> spareParts;

  int get maintenancePlanCount => maintenancePlans.length;
  int get sparePartCount => spareParts.length;

  Equipment({
    required this.id,
    required this.code,
    required this.name,
    this.model,
    this.manufacturer,
    required this.status,
    this.serialNumber,
    this.productionLine,
    this.dateInstalled,
    this.dateWarrantyEnd,
    this.description,
    this.notes,
    this.category,
    this.department,
    this.location,
    this.categoryId,
    this.departmentId,
    this.locationId,
    this.supplier,
    this.photoMain,
    this.nextMaintenance,
    this.healthScore,
    this.healthLabel,
    this.photos = const [],
    this.timeline = const [],
    this.maintenancePlans = const [],
    this.maintenanceHistory = const [],
    this.documents = const [],
    this.spareParts = const [],
  });

  factory Equipment.fromJson(Map<String, dynamic> json) => Equipment(
        id: json['id'] as int,
        code: (json['equipment_id'] ?? '') as String,
        name: (json['name'] ?? '') as String,
        model: json['model'] as String?,
        manufacturer: json['manufacturer'] as String?,
        status: (json['status'] ?? 'En marche') as String,
        serialNumber: json['serial_number'] as String?,
        productionLine: json['production_line'] as String?,
        dateInstalled: json['date_installed'] != null ? DateTime.tryParse(json['date_installed'] as String) : null,
        dateWarrantyEnd: json['date_warranty_end'] != null ? DateTime.tryParse(json['date_warranty_end'] as String) : null,
        description: json['description'] as String?,
        notes: json['notes'] as String?,
        category: json['category'] != null ? NamedRef.fromJson(json['category'] as Map<String, dynamic>) : null,
        department: json['department'] != null ? NamedRef.fromJson(json['department'] as Map<String, dynamic>) : null,
        location: json['location'] != null ? NamedRef.fromJson(json['location'] as Map<String, dynamic>) : null,
        categoryId: json['category_id'] as int?,
        departmentId: json['department_id'] as int?,
        locationId: json['location_id'] as int?,
        supplier: json['supplier'] != null ? NamedRef.fromJson(json['supplier'] as Map<String, dynamic>) : null,
        photoMain: json['photo_main'] as String?,
        nextMaintenance: json['next_maintenance'] != null ? DateTime.tryParse(json['next_maintenance'] as String) : null,
        healthScore: json['health_score'] as int?,
        healthLabel: json['health_label'] as String?,
        photos: ((json['photos'] as List?) ?? const []).map((e) => EquipmentPhoto.fromJson(e as Map<String, dynamic>)).toList(),
        timeline: ((json['timeline'] as List?) ?? const []).map((e) => TimelineEvent.fromJson(e as Map<String, dynamic>)).toList(),
        maintenancePlans: ((json['maintenance_plans'] as List?) ?? const []).map((e) => MaintenancePlanSummary.fromJson(e as Map<String, dynamic>)).toList(),
        maintenanceHistory: ((json['maintenance_history'] as List?) ?? const []).map((e) => MaintenanceHistoryEntry.fromJson(e as Map<String, dynamic>)).toList(),
        documents: ((json['documents'] as List?) ?? const []).map((e) => EquipmentDocument.fromJson(e as Map<String, dynamic>)).toList(),
        spareParts: ((json['spare_parts'] as List?) ?? const []).map((e) => LinkedSparePart.fromJson(e as Map<String, dynamic>)).toList(),
      );
}
