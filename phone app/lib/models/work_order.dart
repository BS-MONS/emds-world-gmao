/// Data models mirroring the EMDS World backend's work-order API
/// (see backend/app/schemas/schemas.py: WorkOrder, ChecklistItem, EquipmentSimple).
/// Hand-written (no json_serializable/build_runner) since there is no Dart/Flutter
/// SDK available in this environment to run code generation.

class EquipmentRef {
  final int id;
  final String code;
  final String name;
  final String status;

  EquipmentRef({
    required this.id,
    required this.code,
    required this.name,
    required this.status,
  });

  factory EquipmentRef.fromJson(Map<String, dynamic> json) => EquipmentRef(
        id: json['id'] as int,
        code: (json['equipment_id'] ?? '') as String,
        name: (json['name'] ?? '') as String,
        status: (json['status'] ?? '') as String,
      );
}

class TechRef {
  final String? username;
  final String? fullName;

  TechRef({this.username, this.fullName});

  factory TechRef.fromJson(Map<String, dynamic> json) => TechRef(
        username: json['username'] as String?,
        fullName: json['full_name'] as String?,
      );
}

class ChecklistItem {
  final int id;
  final int workOrderId;
  final String description;
  bool checked;
  final String type; // checkbox, number, pass_fail, signature
  double? numericValue;
  final String? numericUnit;
  String? passFail;
  String? comment;
  String? signatureData;
  String? photoUrl;

  ChecklistItem({
    required this.id,
    required this.workOrderId,
    required this.description,
    required this.checked,
    required this.type,
    this.numericValue,
    this.numericUnit,
    this.passFail,
    this.comment,
    this.signatureData,
    this.photoUrl,
  });

  factory ChecklistItem.fromJson(Map<String, dynamic> json) => ChecklistItem(
        id: json['id'] as int,
        workOrderId: json['work_order_id'] as int,
        description: (json['description'] ?? '') as String,
        checked: (json['checked'] ?? false) as bool,
        type: (json['type'] ?? 'checkbox') as String,
        numericValue: (json['numeric_value'] as num?)?.toDouble(),
        numericUnit: json['numeric_unit'] as String?,
        passFail: json['pass_fail'] as String?,
        comment: json['comment'] as String?,
        signatureData: json['signature_data'] as String?,
        photoUrl: json['photo_url'] as String?,
      );
}

class WorkOrder {
  final int id;
  final String title;
  final String? description;
  final String type;
  String status;
  final String priority;
  final DateTime scheduledDate;
  final double? estimatedDuration;
  double? actualDuration;
  DateTime? closedAt;
  final EquipmentRef equipment;
  final TechRef? assignedTech;
  final List<ChecklistItem> checklistItems;

  WorkOrder({
    required this.id,
    required this.title,
    this.description,
    required this.type,
    required this.status,
    required this.priority,
    required this.scheduledDate,
    this.estimatedDuration,
    this.actualDuration,
    this.closedAt,
    required this.equipment,
    this.assignedTech,
    required this.checklistItems,
  });

  factory WorkOrder.fromJson(Map<String, dynamic> json) => WorkOrder(
        id: json['id'] as int,
        title: (json['title'] ?? '') as String,
        description: json['description'] as String?,
        type: (json['type'] ?? 'Corrective') as String,
        status: (json['status'] ?? 'Planifiée') as String,
        priority: (json['priority'] ?? 'Moyenne') as String,
        scheduledDate: DateTime.parse(json['scheduled_date'] as String),
        estimatedDuration: (json['estimated_duration'] as num?)?.toDouble(),
        actualDuration: (json['actual_duration'] as num?)?.toDouble(),
        closedAt: json['closed_at'] != null ? DateTime.parse(json['closed_at'] as String) : null,
        equipment: EquipmentRef.fromJson(json['equipment'] as Map<String, dynamic>),
        assignedTech: json['assigned_tech'] != null ? TechRef.fromJson(json['assigned_tech'] as Map<String, dynamic>) : null,
        checklistItems: ((json['checklist_items'] as List?) ?? [])
            .map((e) => ChecklistItem.fromJson(e as Map<String, dynamic>))
            .toList(),
      );

  bool get isClosed => status == 'Terminée';

  /// Checklist items the technician must complete before closing (the backend
  /// rejects closing/status="Terminée" while any of these remain unchecked).
  /// "signature" items are filled automatically by the close endpoint itself.
  List<ChecklistItem> get actionableItems => checklistItems.where((i) => i.type != 'signature').toList();

  bool get checklistComplete => actionableItems.every((i) => i.checked);
}
