/// Mirrors backend/app/schemas/schemas.py: DashboardKPIs.
class DashboardKpis {
  final int totalEquipments;
  final int runningEquipments;
  final int maintenanceEquipments;
  final int downEquipments;
  final int outOfServiceEquipments;
  final int openWorkOrders;
  final int closedWorkOrders;
  final double totalMaintenanceCost;
  final double sparePartsValue;
  final int lowStockAlertsCount;
  final double oee;
  final double mtbfHours;
  final double mttrHours;
  final double availabilityPercent;
  final int totalFailures;

  DashboardKpis({
    required this.totalEquipments,
    required this.runningEquipments,
    required this.maintenanceEquipments,
    required this.downEquipments,
    required this.outOfServiceEquipments,
    required this.openWorkOrders,
    required this.closedWorkOrders,
    required this.totalMaintenanceCost,
    required this.sparePartsValue,
    required this.lowStockAlertsCount,
    required this.oee,
    required this.mtbfHours,
    required this.mttrHours,
    required this.availabilityPercent,
    required this.totalFailures,
  });

  factory DashboardKpis.fromJson(Map<String, dynamic> json) => DashboardKpis(
        totalEquipments: (json['total_equipments'] ?? 0) as int,
        runningEquipments: (json['running_equipments'] ?? 0) as int,
        maintenanceEquipments: (json['maintenance_equipments'] ?? 0) as int,
        downEquipments: (json['down_equipments'] ?? 0) as int,
        outOfServiceEquipments: (json['out_of_service_equipments'] ?? 0) as int,
        openWorkOrders: (json['open_work_orders'] ?? 0) as int,
        closedWorkOrders: (json['closed_work_orders'] ?? 0) as int,
        totalMaintenanceCost: ((json['total_maintenance_cost'] ?? 0) as num).toDouble(),
        sparePartsValue: ((json['spare_parts_value'] ?? 0) as num).toDouble(),
        lowStockAlertsCount: (json['low_stock_alerts_count'] ?? 0) as int,
        oee: ((json['oee'] ?? 0) as num).toDouble(),
        mtbfHours: ((json['mtbf_hours'] ?? 0) as num).toDouble(),
        mttrHours: ((json['mttr_hours'] ?? 0) as num).toDouble(),
        availabilityPercent: ((json['availability_percent'] ?? 0) as num).toDouble(),
        totalFailures: (json['total_failures'] ?? 0) as int,
      );
}
