import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/models/spare_part.dart';

/// Mirrors backend/app/schemas/schemas.py: PurchaseOrderItem, PurchaseOrder.
class PurchaseOrderItem {
  final int id;
  final int quantity;
  final double unitPrice;
  final SparePart sparePart;

  PurchaseOrderItem({required this.id, required this.quantity, required this.unitPrice, required this.sparePart});

  factory PurchaseOrderItem.fromJson(Map<String, dynamic> json) => PurchaseOrderItem(
        id: json['id'] as int,
        quantity: (json['quantity'] ?? 0) as int,
        unitPrice: ((json['unit_price'] ?? 0) as num).toDouble(),
        sparePart: SparePart.fromJson(json['spare_part'] as Map<String, dynamic>),
      );
}

class PurchaseOrder {
  final int id;
  final String orderNumber;
  String status;
  final double totalAmount;
  final DateTime orderDate;
  final DateTime? deliveryDate;
  final Supplier supplier;
  final List<PurchaseOrderItem> items;

  PurchaseOrder({
    required this.id,
    required this.orderNumber,
    required this.status,
    required this.totalAmount,
    required this.orderDate,
    this.deliveryDate,
    required this.supplier,
    required this.items,
  });

  factory PurchaseOrder.fromJson(Map<String, dynamic> json) => PurchaseOrder(
        id: json['id'] as int,
        orderNumber: (json['order_number'] ?? '') as String,
        status: (json['status'] ?? 'Besoin') as String,
        totalAmount: ((json['total_amount'] ?? 0) as num).toDouble(),
        orderDate: DateTime.parse(json['order_date'] as String),
        deliveryDate: json['delivery_date'] != null ? DateTime.tryParse(json['delivery_date'] as String) : null,
        supplier: Supplier.fromJson(json['supplier'] as Map<String, dynamic>),
        items: ((json['items'] as List?) ?? []).map((e) => PurchaseOrderItem.fromJson(e as Map<String, dynamic>)).toList(),
      );
}
