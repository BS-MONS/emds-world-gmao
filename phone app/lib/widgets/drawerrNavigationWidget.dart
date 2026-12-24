import 'package:flutter/material.dart';
import 'package:gmao_app/pages/AuditLogsPage.dart';
import 'package:gmao_app/pages/CalendarViewPage.dart';
import 'package:gmao_app/pages/DashboardPage.dart';
import 'package:gmao_app/pages/EquipmentListPage.dart';
import 'package:gmao_app/pages/InventoryPage.dart';
import 'package:gmao_app/pages/MaintenanceBotPage.dart';
import 'package:gmao_app/pages/PredictivePage.dart';
import 'package:gmao_app/pages/ReportsPage.dart';
import 'package:gmao_app/pages/SuppliersPage.dart';
import 'package:gmao_app/pages/UsersPage.dart';
import 'package:gmao_app/pages/gestionInterventionPage.dart';
import 'package:gmao_app/pages/loginPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';

class _NavItem {
  final String label;
  final IconData icon;
  final Color color;
  final WidgetBuilder builder;
  _NavItem(this.label, this.icon, this.color, this.builder);
}

class DrawerNavigation extends StatefulWidget {

  @override
  State<DrawerNavigation> createState() => _DrawerNavigationState();
}

class _DrawerNavigationState extends State<DrawerNavigation> {
  String? _role;
  String? _fullName;
  String? _username;

  @override
  void initState() {
    super.initState();
    Network().currentRole().then((r) => setState(() => _role = r));
    Network().currentFullName().then((n) => setState(() => _fullName = n));
    Network().currentUsername().then((u) => setState(() => _username = u));
  }

  bool get _isAdminOrManager => _role == 'Admin' || _role == 'Responsable Maintenance';
  bool get _isAdmin => _role == 'Admin';

  // Mirrors the backend's role gates: Dashboard/Suppliers/Reports call
  // admin_or_manager-only endpoints, so a Technicien would just hit a 403.
  List<_NavItem> get _items => [
        _NavItem('Interventions', Icons.build_rounded, const Color(0xFF0891B2), (_) => ManageInterventions()),
        _NavItem('Équipements', Icons.precision_manufacturing_rounded, const Color(0xFF2563EB), (_) => EquipmentListPage()),
        _NavItem('Stock & Achats', Icons.inventory_2_rounded, const Color(0xFFF59E0B), (_) => InventoryPage()),
        _NavItem('Maintenance prédictive', Icons.insights_rounded, const Color(0xFF8B5CF6), (_) => PredictivePage()),
        _NavItem('Calendrier', Icons.calendar_month_rounded, const Color(0xFFDB2777), (_) => CalendarViewPage()),
        _NavItem('Assistant IA', Icons.smart_toy_rounded, const Color(0xFF7C3AED), (_) => MaintenanceBotPage()),
      ];

  List<_NavItem> get _adminItems => [
        if (_isAdminOrManager) _NavItem('Tableau de bord', Icons.dashboard_rounded, const Color(0xFF0891B2), (_) => DashboardPage()),
        if (_isAdminOrManager) _NavItem('Fournisseurs', Icons.storefront_rounded, const Color(0xFF16A34A), (_) => SuppliersPage()),
        if (_isAdminOrManager) _NavItem('Rapports', Icons.description_rounded, const Color(0xFF0D9488), (_) => ReportsPage()),
        if (_isAdminOrManager) _NavItem('Utilisateurs', Icons.people_alt_rounded, const Color(0xFF475569), (_) => UsersPage()),
        if (_isAdmin) _NavItem("Journal d'audit", Icons.history_rounded, const Color(0xFF334155), (_) => AuditLogsPage()),
      ];

  @override
  Widget build(BuildContext context) {
    return Drawer(
      backgroundColor: Colors.white,
      child: SafeArea(
        child: Column(
          children: [
            Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(20, 28, 20, 20),
              decoration: const BoxDecoration(gradient: AppColors.brandGradient),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Container(
                    height: 52,
                    width: 52,
                    decoration: BoxDecoration(borderRadius: BorderRadius.circular(14), color: Colors.white),
                    padding: const EdgeInsets.all(8),
                    child: Image.asset('assets/images/logo.png', fit: BoxFit.contain),
                  ),
                  const SizedBox(height: 14),
                  const Text('EMDS World', style: TextStyle(fontSize: 20, color: Colors.white, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 2),
                  Text(
                    _fullName ?? _username ?? '…',
                    style: TextStyle(fontSize: 13, color: Colors.white.withOpacity(0.85)),
                  ),
                  if (_role != null)
                    Wrap(
                      spacing: 6,
                      children: [
                        Container(
                          margin: const EdgeInsets.only(top: 8),
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                          decoration: BoxDecoration(color: Colors.white.withOpacity(0.18), borderRadius: BorderRadius.circular(20)),
                          child: Text(_role!, style: const TextStyle(fontSize: 11.5, color: Colors.white, fontWeight: FontWeight.w600)),
                        ),
                        if (Network.demoMode)
                          Container(
                            margin: const EdgeInsets.only(top: 8),
                            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                            decoration: BoxDecoration(color: Colors.amber.shade700, borderRadius: BorderRadius.circular(20)),
                            child: const Text('Mode démo', style: TextStyle(fontSize: 11.5, color: Colors.white, fontWeight: FontWeight.w600)),
                          ),
                      ],
                    ),
                ],
              ),
            ),
            Expanded(
              child: ListView(
                padding: const EdgeInsets.symmetric(vertical: 8),
                children: [
                  ..._items.map(_tile),
                  if (_adminItems.isNotEmpty) ...[
                    const Padding(
                      padding: EdgeInsets.fromLTRB(20, 16, 20, 6),
                      child: Divider(height: 1),
                    ),
                    ..._adminItems.map(_tile),
                  ],
                ],
              ),
            ),
            const Divider(height: 1),
            ListTile(
              leading: Container(
                height: 36,
                width: 36,
                decoration: BoxDecoration(color: Colors.red.withOpacity(0.1), borderRadius: BorderRadius.circular(10)),
                child: const Icon(Icons.logout_rounded, size: 19, color: Colors.red),
              ),
              title: const Text('Déconnexion', style: TextStyle(color: Colors.red, fontWeight: FontWeight.w600, fontSize: 14.5)),
              onTap: _logout,
            ),
            const SizedBox(height: 8),
          ],
        ),
      ),
    );
  }

  Widget _tile(_NavItem item) {
    return ListTile(
      leading: Container(
        height: 36,
        width: 36,
        decoration: BoxDecoration(color: item.color.withOpacity(0.1), borderRadius: BorderRadius.circular(10)),
        child: Icon(item.icon, size: 19, color: item.color),
      ),
      title: Text(item.label, style: const TextStyle(color: Colors.black87, fontWeight: FontWeight.w600, fontSize: 14.5)),
      onTap: () => _navigate(context, item.builder),
    );
  }

  void _navigate(BuildContext context, WidgetBuilder builder) {
    Navigator.pop(context);
    Navigator.push(context, MaterialPageRoute(builder: builder));
  }

  void _logout() async {
    await Network().logout();
    Navigator.of(context).pushAndRemoveUntil(
        MaterialPageRoute(builder: (context) => LoginPage()), (route) => false);
  }
}
