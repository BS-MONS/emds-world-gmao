import 'package:flutter/material.dart';
import 'package:gmao_app/models/predictive.dart';
import 'package:gmao_app/services/api.dart';

/// Mirrors the "at risk" ranking shown on the web app's Equipment/Predictive
/// screens (backend/app/routers/predictive.py) — read-only for every role.
class PredictivePage extends StatefulWidget {
  const PredictivePage({Key? key}) : super(key: key);

  @override
  State<PredictivePage> createState() => _PredictivePageState();
}

class _PredictivePageState extends State<PredictivePage> {
  late Future<List<AtRiskEquipment>> _future;

  @override
  void initState() {
    super.initState();
    _future = Network().getAtRiskEquipment(limit: 50);
  }

  Color _levelColor(String level) {
    switch (level) {
      case 'Critique':
        return Colors.red;
      case 'Élevée':
        return Colors.orange;
      case 'Modérée':
        return Colors.amber.shade700;
      default:
        return Colors.green;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Maintenance prédictive'),
      ),
      body: FutureBuilder<List<AtRiskEquipment>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final items = snapshot.data ?? [];
          if (items.isEmpty) return const Center(child: Text('Aucune donnée disponible.'));
          return ListView.builder(
            padding: const EdgeInsets.only(top: 4, bottom: 12),
            itemCount: items.length,
            itemBuilder: (context, index) {
              final item = items[index];
              final color = _levelColor(item.riskLevel);
              return Card(
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: color.withOpacity(0.15),
                    child: Text('${item.riskScore.toStringAsFixed(0)}%', style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.bold)),
                  ),
                  title: Text(item.equipmentName),
                  subtitle: Text('${item.equipmentCode} · ${item.status}'),
                  trailing: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(color: color.withOpacity(0.15), borderRadius: BorderRadius.circular(20)),
                    child: Text(item.riskLevel, style: TextStyle(color: color, fontSize: 11, fontWeight: FontWeight.w600)),
                  ),
                  onTap: () => _showDetail(context, item),
                ),
              );
            },
          );
        },
      ),
    );
  }

  void _showDetail(BuildContext context, AtRiskEquipment item) {
    final riskFuture = Network().getEquipmentRisk(item.equipmentId);
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (context) => FutureBuilder<EquipmentRisk>(
        future: riskFuture,
        builder: (context, snapshot) {
          return Padding(
            padding: const EdgeInsets.all(20),
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(item.equipmentName, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                  Text(item.equipmentCode, style: TextStyle(color: Colors.grey.shade600)),
                  const SizedBox(height: 12),
                  if (!snapshot.hasData)
                    const Center(child: Padding(padding: EdgeInsets.all(20), child: CircularProgressIndicator()))
                  else ...[
                    Row(
                      children: [
                        Text('Score de risque : ', style: const TextStyle(fontWeight: FontWeight.w600)),
                        Text('${snapshot.data!.riskScore.toStringAsFixed(1)}% (${snapshot.data!.riskLevel})'),
                      ],
                    ),
                    Text('Fenêtre de prédiction : ${snapshot.data!.predictionWindowDays} jours'),
                    Text('Méthode : ${snapshot.data!.basis == 'ml_model' ? 'modèle entraîné (${snapshot.data!.trainedOnSamples} échantillons)' : 'heuristique'}'),
                    const SizedBox(height: 12),
                    if (snapshot.data!.topFactors.isNotEmpty) ...[
                      const Text('Facteurs principaux', style: TextStyle(fontWeight: FontWeight.bold)),
                      ...snapshot.data!.topFactors.map((f) => Text('• ${f.key} : ${f.value}')),
                    ],
                  ],
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
