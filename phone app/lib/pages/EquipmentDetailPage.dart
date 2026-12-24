import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/models/predictive.dart';
import 'package:gmao_app/pages/EquipmentFormPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';
import 'package:gmao_app/utils.dart';
import 'package:intl/intl.dart';
import 'package:share_plus/share_plus.dart';

/// Mirrors the "machine dossier" view of frontend/src/components/Equipment.tsx
/// (photo, facts, predictive risk, maintenance plans, history, spare parts,
/// documents, timeline) — backed by the same GET /equipments/overview data.
/// Upload/link-editing actions (photo upload, document upload, linking spare
/// parts) stay web-only for now; this screen is read + the actions a
/// technician actually needs on site (download reports, edit record).
class EquipmentDetailPage extends StatefulWidget {
  final int equipmentId;
  const EquipmentDetailPage({Key? key, required this.equipmentId}) : super(key: key);

  @override
  State<EquipmentDetailPage> createState() => _EquipmentDetailPageState();
}

class _EquipmentDetailPageState extends State<EquipmentDetailPage> {
  late Future<Equipment> _future;
  Future<EquipmentRisk>? _riskFuture;
  String? _role;
  bool _changed = false;
  bool _downloading = false;

  @override
  void initState() {
    super.initState();
    _future = _load();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  Future<Equipment> _load() async {
    final eq = await Network().getEquipmentOverview(widget.equipmentId);
    final riskFuture = Network().getEquipmentRisk(eq.id);
    setState(() { _riskFuture = riskFuture; });
    return eq;
  }

  bool get _canManage => _role == 'Admin' || _role == 'Responsable Maintenance';

  Future<void> _delete() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Supprimer cet équipement ?'),
        content: const Text('Cette action est irréversible.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Annuler')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Supprimer', style: TextStyle(color: Colors.red))),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await Network().deleteEquipment(widget.equipmentId);
      if (!mounted) return;
      Navigator.pop(context, true);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    }
  }

  Future<void> _downloadReport(String path, String filename) async {
    setState(() => _downloading = true);
    try {
      final bytes = await Network().downloadReport(path);
      await Share.shareXFiles([XFile.fromData(bytes, name: filename, mimeType: 'application/pdf')]);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    } finally {
      if (mounted) setState(() => _downloading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return WillPopScope(
      onWillPop: () async {
        Navigator.pop(context, _changed);
        return false;
      },
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Détails équipement'),
          actions: [
            if (_canManage)
              FutureBuilder<Equipment>(
                future: _future,
                builder: (context, snapshot) {
                  if (!snapshot.hasData) return const SizedBox.shrink();
                  return Row(
                    children: [
                      IconButton(
                        icon: const Icon(Icons.edit),
                        onPressed: () async {
                          final updated = await Navigator.push(context, MaterialPageRoute(builder: (_) => EquipmentFormPage(equipment: snapshot.data)));
                          if (updated == true) {
                            _changed = true;
                            final future = _load();
                            setState(() { _future = future; });
                          }
                        },
                      ),
                      IconButton(icon: const Icon(Icons.delete), onPressed: _delete),
                    ],
                  );
                },
              ),
          ],
        ),
        body: Stack(
          children: [
            FutureBuilder<Equipment>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const Center(child: CircularProgressIndicator());
                }
                if (snapshot.hasError) {
                  return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
                }
                final eq = snapshot.data!;
                return ListView(
                  padding: const EdgeInsets.only(bottom: 24),
                  children: [
                    _photoHeader(eq),
                    Padding(
                      padding: const EdgeInsets.fromLTRB(16, 16, 16, 0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(eq.code, style: TextStyle(color: Colors.grey.shade600, fontWeight: FontWeight.w600, fontSize: 12)),
                          Text(eq.name, style: Theme.of(context).textTheme.headlineSmall),
                          const SizedBox(height: 12),
                          _factsCard(eq),
                          const SizedBox(height: 16),
                          _predictiveSection(eq),
                          const SizedBox(height: 12),
                          _plansSection(eq),
                          const SizedBox(height: 12),
                          _historySection(eq),
                          const SizedBox(height: 12),
                          _sparePartsSection(eq),
                          const SizedBox(height: 12),
                          _documentsSection(eq),
                          const SizedBox(height: 12),
                          _timelineSection(eq),
                        ],
                      ),
                    ),
                  ],
                );
              },
            ),
            if (_downloading)
              Container(color: Colors.black.withOpacity(0.15), child: const Center(child: CircularProgressIndicator())),
          ],
        ),
      ),
    );
  }

  Widget _photoHeader(Equipment eq) {
    final color = statusColor(eq.status);
    final url = eq.photoMain != null && eq.photoMain!.isNotEmpty
        ? (eq.photoMain!.startsWith('http') ? eq.photoMain! : '${Network.origin}${eq.photoMain}')
        : null;
    return Stack(
      children: [
        url != null
            ? CachedNetworkImage(imageUrl: url, height: 200, width: double.infinity, fit: BoxFit.cover, errorWidget: (c, u, e) => _photoPlaceholder(color))
            : _photoPlaceholder(color),
        Positioned(
          top: 14,
          right: 14,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(20)),
                child: Text(eq.status, style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700)),
              ),
              if (eq.healthLabel != null) ...[
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(color: Colors.black.withOpacity(0.55), borderRadius: BorderRadius.circular(20)),
                  child: Text('Santé ${eq.healthScore}% · ${eq.healthLabel}', style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w600)),
                ),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _photoPlaceholder(Color color) => Container(
        height: 200,
        width: double.infinity,
        color: color.withOpacity(0.08),
        child: Center(child: Icon(Icons.photo_camera_outlined, size: 40, color: color.withOpacity(0.6))),
      );

  Widget _factsCard(Equipment eq) {
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _fact('Modèle', eq.model),
            _fact('Fabricant', eq.manufacturer),
            _fact('Fournisseur', eq.supplier?.name),
            _fact('N° de série', eq.serialNumber),
            _fact('Catégorie', eq.category?.name),
            _fact('Département', eq.department?.name),
            _fact('Emplacement', eq.location?.name ?? eq.productionLine),
            _fact('Prochaine maintenance', eq.nextMaintenance != null ? DateFormat('dd MMM yyyy', 'fr_FR').format(eq.nextMaintenance!) : null),
            _fact('Fin de garantie', eq.dateWarrantyEnd != null ? DateFormat('dd MMM yyyy', 'fr_FR').format(eq.dateWarrantyEnd!) : null),
            if ((eq.description ?? '').isNotEmpty) ...[
              const Divider(height: 20),
              const Text('Description', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              const SizedBox(height: 4),
              Text(eq.description!, style: TextStyle(color: Colors.grey.shade700, fontSize: 13)),
            ],
            if ((eq.notes ?? '').isNotEmpty) ...[
              const Divider(height: 20),
              const Text('Notes', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              const SizedBox(height: 4),
              Text(eq.notes!, style: TextStyle(color: Colors.grey.shade700, fontSize: 13)),
            ],
          ],
        ),
      ),
    );
  }

  Widget _fact(String label, String? value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(width: 150, child: Text(label, style: TextStyle(color: Colors.grey.shade600, fontSize: 13))),
          Expanded(child: Text((value == null || value.isEmpty) ? 'Non renseigné' : value, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13))),
        ],
      ),
    );
  }

  Widget _sectionCard({required String title, required String count, required Widget child, bool initiallyExpanded = false}) {
    return Card(
      margin: EdgeInsets.zero,
      child: Theme(
        data: Theme.of(context).copyWith(dividerColor: Colors.transparent),
        child: ExpansionTile(
          initiallyExpanded: initiallyExpanded,
          title: Text(title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14.5)),
          trailing: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(count, style: TextStyle(color: Colors.grey.shade600, fontSize: 12)),
              const Icon(Icons.expand_more),
            ],
          ),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
          children: [child],
        ),
      ),
    );
  }

  Widget _predictiveSection(Equipment eq) {
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Maintenance prédictive', style: TextStyle(fontWeight: FontWeight.w700, fontSize: 14.5)),
            const SizedBox(height: 10),
            FutureBuilder<EquipmentRisk>(
              future: _riskFuture,
              builder: (context, snapshot) {
                if (!snapshot.hasData) return const Padding(padding: EdgeInsets.symmetric(vertical: 12), child: Center(child: CircularProgressIndicator(strokeWidth: 2)));
                final risk = snapshot.data!;
                final color = _riskColor(risk.riskLevel);
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(
                          child: ClipRRect(
                            borderRadius: BorderRadius.circular(6),
                            child: LinearProgressIndicator(value: risk.riskScore / 100, minHeight: 8, backgroundColor: Colors.grey.shade200, color: color),
                          ),
                        ),
                        const SizedBox(width: 10),
                        Text('${risk.riskScore.toStringAsFixed(0)}%', style: TextStyle(fontWeight: FontWeight.bold, color: color)),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text('Fenêtre de prédiction : ${risk.predictionWindowDays} jours', style: TextStyle(fontSize: 12, color: Colors.grey.shade600)),
                    if (risk.topFactors.isNotEmpty) ...[
                      const SizedBox(height: 8),
                      ...risk.topFactors.map((f) => Padding(
                            padding: const EdgeInsets.only(bottom: 2),
                            child: Text('• ${f.key} : ${f.value}', style: const TextStyle(fontSize: 12.5)),
                          )),
                    ],
                    const SizedBox(height: 6),
                    Text(
                      risk.basis == 'ml_model' ? 'Modèle entraîné (${risk.trainedOnSamples} échantillons)' : 'Heuristique statistique',
                      style: TextStyle(fontSize: 11.5, color: Colors.grey.shade500, fontStyle: FontStyle.italic),
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Color _riskColor(String level) {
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

  Widget _plansSection(Equipment eq) {
    return _sectionCard(
      title: 'Plans de maintenance',
      count: '${eq.maintenancePlans.length}',
      child: eq.maintenancePlans.isEmpty
          ? _emptyText('Aucun plan.')
          : Column(
              children: eq.maintenancePlans
                  .map((plan) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                        title: Text(plan.title, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                        subtitle: Text('Prochaine : ${DateFormat('dd/MM/yyyy').format(plan.nextDue)} · ${plan.checklistItemCount} points', style: const TextStyle(fontSize: 12)),
                      ))
                  .toList(),
            ),
    );
  }

  Widget _historySection(Equipment eq) {
    return _sectionCard(
      title: 'Historique des interventions',
      count: '${eq.maintenanceHistory.length}',
      child: eq.maintenanceHistory.isEmpty
          ? _emptyText('Aucune intervention terminée.')
          : Column(
              children: eq.maintenanceHistory
                  .map((entry) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                        title: Text(entry.title, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                        subtitle: Text(
                          '${entry.closedAt != null ? DateFormat('dd/MM/yyyy').format(entry.closedAt!) : ''} · ${entry.technician ?? 'Non assigné'}${entry.actualDuration != null ? ' · ${entry.actualDuration} h' : ''}',
                          style: const TextStyle(fontSize: 12),
                        ),
                        trailing: entry.reportAvailable
                            ? IconButton(
                                icon: const Icon(Icons.download_rounded, size: 20),
                                onPressed: () => _downloadReport(entry.reportUrl!, 'rapport_${eq.code}_${entry.id}.pdf'),
                              )
                            : null,
                      ))
                  .toList(),
            ),
    );
  }

  Widget _sparePartsSection(Equipment eq) {
    return _sectionCard(
      title: 'Pièces liées',
      count: '${eq.spareParts.length}',
      child: eq.spareParts.isEmpty
          ? _emptyText('Aucune pièce liée.')
          : Column(
              children: eq.spareParts
                  .map((part) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                        title: Text(part.name, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                        subtitle: Text('${part.code} · ${part.location ?? 'Non renseigné'}', style: const TextStyle(fontSize: 12)),
                        trailing: Text(
                          '${part.quantity} en stock',
                          style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: part.quantity <= part.minStock ? Colors.red : Colors.grey.shade700),
                        ),
                      ))
                  .toList(),
            ),
    );
  }

  Widget _documentsSection(Equipment eq) {
    return _sectionCard(
      title: 'Documents',
      count: '${eq.documents.length}',
      child: eq.documents.isEmpty
          ? _emptyText('Aucun document.')
          : Column(
              children: eq.documents
                  .map((doc) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                        leading: const Icon(Icons.description_outlined, size: 20),
                        title: Text(doc.name, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                        subtitle: Text(doc.type, style: const TextStyle(fontSize: 12)),
                      ))
                  .toList(),
            ),
    );
  }

  Widget _timelineSection(Equipment eq) {
    return _sectionCard(
      title: 'Chronologie',
      count: '${eq.timeline.length}',
      child: eq.timeline.isEmpty
          ? _emptyText('Aucun événement.')
          : Column(
              children: eq.timeline
                  .map((event) => ListTile(
                        contentPadding: EdgeInsets.zero,
                        dense: true,
                        leading: CircleAvatar(
                          radius: 14,
                          backgroundColor: statusColor(event.status ?? '').withOpacity(0.15),
                          child: Icon(event.kind.toLowerCase().contains('prédict') ? Icons.insights : Icons.build, size: 14, color: statusColor(event.status ?? '')),
                        ),
                        title: Text(event.label, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                        subtitle: Text('${DateFormat('dd/MM/yyyy').format(event.date)} · ${event.kind}', style: const TextStyle(fontSize: 12)),
                        trailing: event.status != null ? Text(event.status!, style: TextStyle(fontSize: 11, color: statusColor(event.status!))) : null,
                      ))
                  .toList(),
            ),
    );
  }

  Widget _emptyText(String text) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 8),
        child: Text(text, style: TextStyle(color: Colors.grey.shade500, fontSize: 12.5)),
      );
}
