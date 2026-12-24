import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/material.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/pages/EquipmentDetailPage.dart';
import 'package:gmao_app/pages/EquipmentFormPage.dart';
import 'package:gmao_app/services/api.dart';
import 'package:gmao_app/theme.dart';
import 'package:intl/intl.dart';

const _statusOptions = ['En marche', 'En maintenance', 'En panne', 'Hors service', 'Non renseigne'];

/// Mirrors the card view of frontend/src/components/Equipment.tsx's
/// equipment list (photo, status badge, specs grid, maintenance row) —
/// backed by the same GET /equipments/overview endpoint the web app uses.
class EquipmentListPage extends StatefulWidget {
  const EquipmentListPage({Key? key}) : super(key: key);

  @override
  State<EquipmentListPage> createState() => _EquipmentListPageState();
}

class _EquipmentListPageState extends State<EquipmentListPage> {
  late Future<List<Equipment>> _future;
  final _searchController = TextEditingController();
  String? _role;
  List<NamedRef> _categories = [];
  int? _selectedCategoryId;
  String? _selectedStatus;

  @override
  void initState() {
    super.initState();
    _future = Network().getEquipmentsOverview();
    Network().currentRole().then((r) => setState(() => _role = r));
    Network().getCategories().then((c) => setState(() => _categories = c)).catchError((_) {});
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  bool get _canManage => _role == 'Admin' || _role == 'Responsable Maintenance';

  void _reload() {
    final future = Network().getEquipmentsOverview(
      q: _searchController.text,
      status: _selectedStatus,
      categoryId: _selectedCategoryId,
    );
    setState(() { _future = future; });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Équipements')),
      floatingActionButton: _canManage
          ? FloatingActionButton(
              child: const Icon(Icons.add),
              onPressed: () async {
                final created = await Navigator.push(context, MaterialPageRoute(builder: (_) => EquipmentFormPage()));
                if (created == true) _reload();
              },
            )
          : null,
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 12, 16, 8),
            child: TextField(
              controller: _searchController,
              decoration: const InputDecoration(
                prefixIcon: Icon(Icons.search),
                hintText: 'Rechercher un équipement…',
              ),
              onSubmitted: (_) => _reload(),
            ),
          ),
          SizedBox(
            height: 40,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                _filterChip(
                  label: 'Catégorie',
                  value: _selectedCategoryId != null ? _categories.firstWhere((c) => c.id == _selectedCategoryId).name : null,
                  onTap: _pickCategory,
                  onClear: _selectedCategoryId != null ? () { setState(() => _selectedCategoryId = null); _reload(); } : null,
                ),
                const SizedBox(width: 8),
                _filterChip(
                  label: 'Statut',
                  value: _selectedStatus,
                  onTap: _pickStatus,
                  onClear: _selectedStatus != null ? () { setState(() => _selectedStatus = null); _reload(); } : null,
                ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: FutureBuilder<List<Equipment>>(
              future: _future,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const Center(child: CircularProgressIndicator());
                }
                if (snapshot.hasError) {
                  return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
                }
                final items = snapshot.data ?? [];
                if (items.isEmpty) {
                  return const Center(child: Text('Aucun équipement trouvé.'));
                }
                return ListView.builder(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
                  itemCount: items.length,
                  itemBuilder: (context, index) => _EquipmentCard(
                    equipment: items[index],
                    onTap: () async {
                      final changed = await Navigator.push(context, MaterialPageRoute(builder: (_) => EquipmentDetailPage(equipmentId: items[index].id)));
                      if (changed == true) _reload();
                    },
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _filterChip({required String label, String? value, required VoidCallback onTap, VoidCallback? onClear}) {
    final active = value != null;
    return InputChip(
      label: Text(value ?? label, overflow: TextOverflow.ellipsis),
      avatar: active ? null : const Icon(Icons.filter_list, size: 18),
      onPressed: onTap,
      onDeleted: onClear,
      deleteIcon: active ? const Icon(Icons.close, size: 16) : null,
      backgroundColor: active ? AppColors.primary.withOpacity(0.1) : null,
      labelStyle: TextStyle(color: active ? AppColors.primary : null, fontWeight: active ? FontWeight.w600 : null),
    );
  }

  // -1 (category has no negative ids) / '' (status is never empty) mean
  // "explicitly cleared"; a plain null result means the sheet was dismissed
  // without a choice (tap outside / back button) and must leave the filter
  // untouched — Navigator.pop's default result is also null, so a bare
  // nullable type can't tell the two apart.
  static const _clearCategory = -1;
  static const _clearStatus = '';

  Future<void> _pickCategory() async {
    final chosen = await showModalBottomSheet<int>(
      context: context,
      builder: (context) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            ListTile(title: const Text('Toutes les catégories'), onTap: () => Navigator.pop(context, _clearCategory)),
            ..._categories.map((c) => ListTile(title: Text(c.name), onTap: () => Navigator.pop(context, c.id))),
          ],
        ),
      ),
    );
    if (chosen == null) return;
    setState(() => _selectedCategoryId = chosen == _clearCategory ? null : chosen);
    _reload();
  }

  Future<void> _pickStatus() async {
    final chosen = await showModalBottomSheet<String>(
      context: context,
      builder: (context) => SafeArea(
        child: ListView(
          shrinkWrap: true,
          children: [
            ListTile(title: const Text('Tous les statuts'), onTap: () => Navigator.pop(context, _clearStatus)),
            ..._statusOptions.map((s) => ListTile(title: Text(s), onTap: () => Navigator.pop(context, s))),
          ],
        ),
      ),
    );
    if (chosen == null) return;
    setState(() => _selectedStatus = chosen == _clearStatus ? null : chosen);
    _reload();
  }
}

class _EquipmentCard extends StatelessWidget {
  final Equipment equipment;
  final VoidCallback onTap;
  const _EquipmentCard({required this.equipment, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final color = statusColor(equipment.status);
    return Card(
      margin: const EdgeInsets.only(bottom: 14),
      child: InkWell(
        onTap: onTap,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Stack(
              children: [
                _photo(),
                Positioned(
                  top: 10,
                  right: 10,
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(color: color, borderRadius: BorderRadius.circular(20)),
                    child: Text(equipment.status, style: const TextStyle(color: Colors.white, fontSize: 11, fontWeight: FontWeight.w700)),
                  ),
                ),
              ],
            ),
            Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(equipment.code, style: TextStyle(color: Colors.grey.shade600, fontSize: 12, fontWeight: FontWeight.w600)),
                  const SizedBox(height: 2),
                  Text(equipment.name, style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 12),
                  Row(
                    children: [
                      Expanded(child: _spec('Modèle', equipment.model)),
                      Expanded(child: _spec('N° série', equipment.serialNumber)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Expanded(child: _spec('Fournisseur', equipment.supplier?.name)),
                      Expanded(child: _spec('Emplacement', equipment.location?.name ?? equipment.productionLine)),
                    ],
                  ),
                  const Divider(height: 24),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Prochaine maintenance', style: TextStyle(fontSize: 11, color: Colors.grey.shade600)),
                          Text(
                            equipment.nextMaintenance != null ? DateFormat('dd MMM yyyy', 'fr_FR').format(equipment.nextMaintenance!) : 'Non renseigné',
                            style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
                          ),
                        ],
                      ),
                      Text(
                        '${equipment.maintenancePlanCount} plans · ${equipment.sparePartCount} pièces',
                        style: TextStyle(fontSize: 12, color: Colors.grey.shade600),
                      ),
                    ],
                  ),
                  const SizedBox(height: 12),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      Text('Ouvrir la fiche', style: TextStyle(color: AppColors.primary, fontWeight: FontWeight.w700, fontSize: 13)),
                      Icon(Icons.arrow_forward_rounded, size: 15, color: AppColors.primary),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _spec(String label, String? value) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: TextStyle(fontSize: 11, color: Colors.grey.shade500)),
        Text(
          (value == null || value.isEmpty) ? 'Non renseigné' : value,
          style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13),
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
        ),
      ],
    );
  }

  Widget _photo() {
    if (equipment.photoMain != null && equipment.photoMain!.isNotEmpty) {
      final url = equipment.photoMain!.startsWith('http') ? equipment.photoMain! : '${Network.origin}${equipment.photoMain}';
      return ClipRRect(
        borderRadius: const BorderRadius.vertical(top: Radius.circular(14)),
        child: CachedNetworkImage(
          imageUrl: url,
          height: 150,
          width: double.infinity,
          fit: BoxFit.cover,
          errorWidget: (context, url, error) => _placeholder(),
          placeholder: (context, url) => SizedBox(height: 150, child: Center(child: CircularProgressIndicator(strokeWidth: 2, color: statusColor(equipment.status)))),
        ),
      );
    }
    return _placeholder();
  }

  Widget _placeholder() {
    return Container(
      height: 150,
      width: double.infinity,
      color: statusColor(equipment.status).withOpacity(0.08),
      child: Center(
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(Icons.photo_camera_outlined, size: 30, color: statusColor(equipment.status).withOpacity(0.6)),
            const SizedBox(height: 6),
            Text('Pas de photo', style: TextStyle(fontSize: 12, color: statusColor(equipment.status).withOpacity(0.7))),
          ],
        ),
      ),
    );
  }
}
