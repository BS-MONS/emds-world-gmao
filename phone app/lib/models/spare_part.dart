import 'package:gmao_app/models/equipment.dart';

/// Mirrors backend/app/schemas/schemas.py: SparePart.
class SparePart {
  final int id;
  final String code;
  final String name;
  final String? description;
  final String? location;
  final int quantity;
  final int minStock;
  final int maxStock;
  final double price;
  final int leadTime;
  final int? supplierId;
  final Supplier? supplier;

  SparePart({
    required this.id,
    required this.code,
    required this.name,
    this.description,
    this.location,
    required this.quantity,
    required this.minStock,
    required this.maxStock,
    required this.price,
    required this.leadTime,
    this.supplierId,
    this.supplier,
  });

  bool get isLow => quantity <= minStock;

  factory SparePart.fromJson(Map<String, dynamic> json) => SparePart(
        id: json['id'] as int,
        code: (json['code'] ?? '') as String,
        name: (json['name'] ?? '') as String,
        description: json['description'] as String?,
        location: json['location'] as String?,
        quantity: (json['quantity'] ?? 0) as int,
        minStock: (json['min_stock'] ?? 5) as int,
        maxStock: (json['max_stock'] ?? 100) as int,
        price: ((json['price'] ?? 0) as num).toDouble(),
        leadTime: (json['lead_time'] ?? 5) as int,
        supplierId: json['supplier_id'] as int?,
        supplier: json['supplier'] != null ? Supplier.fromJson(json['supplier'] as Map<String, dynamic>) : null,
      );
}
