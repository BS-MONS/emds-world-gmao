import 'package:flutter/material.dart';
import 'package:gmao_app/theme.dart';
import 'package:gmao_app/models/dashboard.dart';
import 'package:gmao_app/pages/AuditLogsPage.dart';
import 'package:gmao_app/pages/CalendarViewPage.dart';
import 'package:gmao_app/pages/EquipmentListPage.dart';
import 'package:gmao_app/pages/MaintenanceBotPage.dart';
import 'package:gmao_app/pages/PredictivePage.dart';
import 'package:gmao_app/pages/ReportsPage.dart';
import 'package:gmao_app/pages/SuppliersPage.dart';
import 'package:gmao_app/pages/UsersPage.dart';
import 'package:gmao_app/pages/gestionInterventionPage.dart';
import 'package:gmao_app/pages/InventoryPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/widgets/drawerrNavigationWidget.dart';

class _Module {
  final String label;
  final IconData icon;
  final Color color;
  final WidgetBuilder builder;
  _Module(this.label, this.icon, this.color, this.builder);
}

class _Kpi {
  final String label;
  final String value;
  final IconData icon;
  final Color color;
  _Kpi(this.label, this.value, this.icon, this.color);
}

/// Home screen after login: KPI tiles (GET /dashboard/kpis, visible to every
/// role) plus a module grid mirroring the web app's sidebar. This replaces
/// "straight to the interventions list" as the landing page.
class DashboardPage extends StatefulWidget {
  const DashboardPage({Key? key}) : super(key: key);

  @override
  State<DashboardPage> createState() => _DashboardPageState();
}

class _DashboardPageState extends State<DashboardPage> {
  late Future<DashboardKpis> _future;
  String? _role;

  @override
  void initState() {
    super.initState();
    _future = Network().getDashboardKpis();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  bool get _isAdminOrManager => _role == 'Admin' || _role == 'Responsable Maintenance';
  bool get _isAdmin => _role == 'Admin';

  // Everything here is already reachable from the drawer (see
  // DrawerNavigation) — the home screen only needs to surface a handful of
  // shortcuts to what's used daily, not repeat the entire menu.
  static const _quickAccessLabels = ['Interventions', 'Équipements', 'Maintenance prédictive', 'Assistant IA'];

  List<_Module> get _modules => [
        _Module('Interventions', Icons.build_rounded, const Color(0xFF0891B2), (_) => ManageInterventions()),
        _Module('Équipements', Icons.precision_manufacturing_rounded, const Color(0xFF2563EB), (_) => EquipmentListPage()),
        _Module('Stock & Achats', Icons.inventory_2_rounded, const Color(0xFFF59E0B), (_) => InventoryPage()),
        _Module('Fournisseurs', Icons.storefront_rounded, const Color(0xFF16A34A), (_) => SuppliersPage()),
        _Module('Maintenance prédictive', Icons.insights_rounded, const Color(0xFF8B5CF6), (_) => PredictivePage()),
        _Module('Calendrier', Icons.calendar_month_rounded, const Color(0xFFDB2777), (_) => CalendarViewPage()),
        _Module('Rapports', Icons.description_rounded, const Color(0xFF0D9488), (_) => ReportsPage()),
        _Module('Assistant IA', Icons.smart_toy_rounded, const Color(0xFF7C3AED), (_) => MaintenanceBotPage()),
        if (_isAdminOrManager) _Module('Utilisateurs', Icons.people_alt_rounded, const Color(0xFF475569), (_) => UsersPage()),
        if (_isAdmin) _Module("Journal d'audit", Icons.history_rounded, const Color(0xFF334155), (_) => AuditLogsPage()),
      ];

  List<_Module> get _quickAccess => _modules.where((m) => _quickAccessLabels.contains(m.label)).toList();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Tableau de bord'),
        leading: Builder(
          builder: (context) => IconButton(
            icon: const Icon(Icons.menu, color: Colors.white),
            onPressed: () => Scaffold.of(context).openDrawer(),
          ),
        ),
      ),
      drawer: DrawerNavigation(),
      body: RefreshIndicator(
        onRefresh: () async {
          final future = Network().getDashboardKpis();
          setState(() { _future = future; });
          await future;
        },
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              FutureBuilder<DashboardKpis>(
                future: _future,
                builder: (context, snapshot) {
                  if (snapshot.connectionState == ConnectionState.waiting) {
                    return const Padding(
                      padding: EdgeInsets.symmetric(vertical: 40),
                      child: Center(child: CircularProgressIndicator()),
                    );
                  }
                  if (snapshot.hasError) {
                    return Padding(
                      padding: const EdgeInsets.symmetric(vertical: 20),
                      child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)),
                    );
                  }
                  final k = snapshot.data!;
                  final kpis = [
                    _Kpi('Équipements', k.totalEquipments.toString(), Icons.precision_manufacturing_rounded, const Color(0xFF2563EB)),
                    _Kpi('En marche', k.runningEquipments.toString(), Icons.check_circle_rounded, AppColors.statusRunning),
                    _Kpi('En panne', k.downEquipments.toString(), Icons.error_rounded, AppColors.statusDown),
                    _Kpi('OT ouverts', k.openWorkOrders.toString(), Icons.assignment_rounded, AppColors.statusMaintenance),
                    _Kpi('Alertes stock', k.lowStockAlertsCount.toString(), Icons.warning_rounded, const Color(0xFFDC2626)),
                    _Kpi('Disponibilité', '${k.availabilityPercent.toStringAsFixed(0)}%', Icons.speed_rounded, const Color(0xFF0D9488)),
                  ];
                  return GridView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                      crossAxisCount: 2,
                      mainAxisSpacing: 10,
                      crossAxisSpacing: 10,
                      childAspectRatio: 2.0,
                    ),
                    itemCount: kpis.length,
                    itemBuilder: (context, index) => _kpiTile(kpis[index]),
                  );
                },
              ),
              const SizedBox(height: 28),
              Text('Accès rapide', style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.bold)),
              const SizedBox(height: 2),
              Text('Le reste des modules est dans le menu ☰.', style: TextStyle(fontSize: 12.5, color: Colors.grey.shade600)),
              const SizedBox(height: 12),
              Column(
                children: _quickAccess.map((m) => Padding(padding: const EdgeInsets.only(bottom: 10), child: _moduleTile(context, m))).toList(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _kpiTile(_Kpi kpi) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.grey.shade200),
        boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.04), blurRadius: 8, offset: const Offset(0, 3))],
      ),
      child: Row(
        children: [
          Container(
            height: 40,
            width: 40,
            decoration: BoxDecoration(color: kpi.color.withOpacity(0.12), borderRadius: BorderRadius.circular(12)),
            child: Icon(kpi.icon, color: kpi.color, size: 20),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(kpi.value, style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800, color: kpi.color, height: 1.1)),
                Text(kpi.label, style: TextStyle(fontSize: 11.5, color: Colors.grey.shade600), maxLines: 1, overflow: TextOverflow.ellipsis),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _moduleTile(BuildContext context, _Module module) {
    return Material(
      color: Colors.white,
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: module.builder)),
        child: Container(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: Colors.grey.shade200),
            boxShadow: [BoxShadow(color: Colors.black.withOpacity(0.04), blurRadius: 8, offset: const Offset(0, 3))],
          ),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
          child: Row(
            children: [
              Container(
                height: 44,
                width: 44,
                decoration: BoxDecoration(color: module.color.withOpacity(0.12), borderRadius: BorderRadius.circular(13)),
                child: Icon(module.icon, color: module.color, size: 22),
              ),
              const SizedBox(width: 14),
              Expanded(
                child: Text(module.label, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
              ),
              Icon(Icons.chevron_right_rounded, color: Colors.grey.shade400),
            ],
          ),
        ),
      ),
    );
  }
}
