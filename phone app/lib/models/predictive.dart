/// Mirrors the JSON returned by backend/app/routers/predictive.py (built
/// from backend/app/core/predictive_maintenance.py; not a Pydantic schema).

class RiskFactor {
  final String key;
  final num value;
  RiskFactor({required this.key, required this.value});
  factory RiskFactor.fromJson(Map<String, dynamic> json) => RiskFactor(key: json['key'] as String, value: json['value'] as num);
}

class EquipmentRisk {
  final int equipmentId;
  final double riskScore;
  final String riskLevel;
  final String riskClass;
  final String basis;
  final int trainedOnSamples;
  final int predictionWindowDays;
  final List<RiskFactor> topFactors;

  EquipmentRisk({
    required this.equipmentId,
    required this.riskScore,
    required this.riskLevel,
    required this.riskClass,
    required this.basis,
    required this.trainedOnSamples,
    required this.predictionWindowDays,
    required this.topFactors,
  });

  factory EquipmentRisk.fromJson(Map<String, dynamic> json) => EquipmentRisk(
        equipmentId: json['equipment_id'] as int,
        riskScore: ((json['risk_score'] ?? 0) as num).toDouble(),
        riskLevel: (json['risk_level'] ?? '') as String,
        riskClass: (json['risk_class'] ?? '') as String,
        basis: (json['basis'] ?? '') as String,
        trainedOnSamples: (json['trained_on_samples'] ?? 0) as int,
        predictionWindowDays: (json['prediction_window_days'] ?? 30) as int,
        topFactors: ((json['top_factors'] as List?) ?? []).map((e) => RiskFactor.fromJson(e as Map<String, dynamic>)).toList(),
      );
}

class AtRiskEquipment {
  final int equipmentId;
  final String equipmentCode;
  final String equipmentName;
  final String status;
  final double riskScore;
  final String riskLevel;
  final String riskClass;

  AtRiskEquipment({
    required this.equipmentId,
    required this.equipmentCode,
    required this.equipmentName,
    required this.status,
    required this.riskScore,
    required this.riskLevel,
    required this.riskClass,
  });

  factory AtRiskEquipment.fromJson(Map<String, dynamic> json) => AtRiskEquipment(
        equipmentId: json['equipment_id'] as int,
        equipmentCode: (json['equipment_code'] ?? '') as String,
        equipmentName: (json['equipment_name'] ?? '') as String,
        status: (json['status'] ?? '') as String,
        riskScore: ((json['risk_score'] ?? 0) as num).toDouble(),
        riskLevel: (json['risk_level'] ?? '') as String,
        riskClass: (json['risk_class'] ?? '') as String,
      );
}
