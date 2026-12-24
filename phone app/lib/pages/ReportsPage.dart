import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/models/work_order.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/utils.dart';
import 'package:share_plus/share_plus.dart';

/// Mirrors the report downloads scattered across frontend/src/components
/// (Equipment.tsx, Maintenance.tsx, Reports.tsx) — backend/app/routers/system.py
/// serves the actual files. On mobile there's no "Downloads folder" flow like
/// the browser's blob-download; instead each report is fetched as bytes and
/// handed to the OS share sheet (share_plus), so the user can save/open/send it.
class ReportsPage extends StatefulWidget {
  const ReportsPage({Key? key}) : super(key: key);

  @override
  State<ReportsPage> createState() => _ReportsPageState();
}

class _ReportsPageState extends State<ReportsPage> {
  String? _role;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  bool get _canManage => _role == 'Admin' || _role == 'Responsable Maintenance';

  Future<void> _download(String path, String filename, {String mimeType = 'application/pdf'}) async {
    setState(() => _busy = true);
    try {
      final bytes = await Network().downloadReport(path);
      await Share.shareXFiles([XFile.fromData(bytes, name: filename, mimeType: mimeType)]);
    } catch (e) {
      if (!mounted) return;
      Utils.showSnackBar(context, e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _pickEquipmentThenDownload() async {
    final equipments = await Network().getEquipments();
    if (!mounted) return;
    final chosen = await _pickFromList<Equipment>(
      context,
      title: 'Choisir un équipement',
      items: equipments,
      labelBuilder: (e) => '${e.name} (${e.code})',
    );
    if (chosen == null) return;
    await _download('/reports/equipments/${chosen.id}/blank-checklist.pdf', 'checklist_${chosen.code}.pdf');
  }

  Future<void> _pickWorkOrderThenDownload({required bool blank}) async {
    final orders = await Network().getWorkOrders();
    if (!mounted) return;
    final pool = blank ? orders : orders.where((o) => o.isClosed).toList();
    if (pool.isEmpty) {
      Utils.showSnackBar(context, blank ? "Aucune intervention." : "Aucune intervention clôturée pour l'instant.");
      return;
    }
    final chosen = await _pickFromList<WorkOrder>(
      context,
      title: 'Choisir une intervention',
      items: pool,
      labelBuilder: (o) => '#${o.id} · ${o.title} (${o.equipment.name})',
    );
    if (chosen == null) return;
    if (blank) {
      await _download('/reports/work-orders/${chosen.id}/blank-checklist.pdf', 'checklist_ot_${chosen.id}.pdf');
    } else {
      await _download('/reports/work-orders/${chosen.id}.pdf', 'rapport_intervention_${chosen.id}.pdf');
    }
  }

  Future<T?> _pickFromList<T>(
    BuildContext context, {
    required String title,
    required List<T> items,
    required String Function(T) labelBuilder,
  }) {
    return showModalBottomSheet<T>(
      context: context,
      isScrollControlled: true,
      builder: (context) => DraggableScrollableSheet(
        initialChildSize: 0.6,
        expand: false,
        builder: (context, scrollController) => Column(
          children: [
            Padding(
              padding: const EdgeInsets.all(16),
              child: Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            ),
            Expanded(
              child: ListView.builder(
                controller: scrollController,
                itemCount: items.length,
                itemBuilder: (context, index) => ListTile(
                  title: Text(labelBuilder(items[index])),
                  onTap: () => Navigator.pop(context, items[index]),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Rapports')),
      body: Stack(
        children: [
          ListView(
            padding: const EdgeInsets.symmetric(vertical: 8),
            children: [
              _sectionHeader('Checklists'),
              _reportTile(
                icon: Icons.checklist,
                title: 'Checklist vierge — équipement',
                subtitle: "Modèle imprimable pour une intervention manuelle",
                onTap: _pickEquipmentThenDownload,
              ),
              _reportTile(
                icon: Icons.checklist_rtl,
                title: 'Checklist vierge — ordre de travail',
                onTap: () => _pickWorkOrderThenDownload(blank: true),
              ),
              _reportTile(
                icon: Icons.picture_as_pdf,
                title: "Rapport de clôture — ordre de travail",
                subtitle: 'Interventions déjà terminées uniquement',
                onTap: () => _pickWorkOrderThenDownload(blank: false),
              ),
              if (_canManage) ...[
                _sectionHeader('Export flotte (PDF/Excel)'),
                _reportTile(icon: Icons.picture_as_pdf, title: 'Équipements (PDF)', onTap: () => _download('/reports/equipments.pdf', 'equipements.pdf')),
                _reportTile(icon: Icons.table_chart, title: 'Équipements (Excel)', onTap: () => _download('/reports/equipments.xlsx', 'equipements.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: 'Maintenance (Excel)', onTap: () => _download('/reports/maintenance.xlsx', 'maintenance.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: 'Techniciens (Excel)', onTap: () => _download('/reports/technicians.xlsx', 'techniciens.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: 'Consommation de pièces (Excel)', onTap: () => _download('/reports/parts-consumption.xlsx', 'consommation_pieces.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: "Temps d'arrêt (Excel)", onTap: () => _download('/reports/downtime.xlsx', 'temps_arret.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: 'Coût de maintenance (Excel)', onTap: () => _download('/reports/maintenance-cost.xlsx', 'cout_maintenance.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
                _reportTile(icon: Icons.table_chart, title: 'Pannes (Excel)', onTap: () => _download('/reports/failures.xlsx', 'pannes.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')),
              ],
            ],
          ),
          if (_busy)
            Container(
              color: Colors.black.withOpacity(0.15),
              child: const Center(child: CircularProgressIndicator()),
            ),
        ],
      ),
    );
  }

  Widget _sectionHeader(String text) => Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 4),
        child: Text(text, style: TextStyle(color: Colors.grey.shade600, fontWeight: FontWeight.bold, fontSize: 12, letterSpacing: 0.5)),
      );

  Widget _reportTile({required IconData icon, required String title, String? subtitle, required VoidCallback onTap}) {
    return Card(
      child: ListTile(
        leading: Icon(icon, color: Theme.of(context).colorScheme.primary),
        title: Text(title),
        subtitle: subtitle != null ? Text(subtitle) : null,
        trailing: const Icon(Icons.chevron_right),
        onTap: _busy ? null : onTap,
      ),
    );
  }
}
