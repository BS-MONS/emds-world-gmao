import 'package:flutter/material.dart';
import 'package:gmao_app/theme.dart';
import 'package:gmao_app/models/equipment.dart';
import 'package:gmao_app/pages/SupplierFormPage.dart';
import 'package:gmao_app/services/api.dart';

class SuppliersPage extends StatefulWidget {
  const SuppliersPage({Key? key}) : super(key: key);

  @override
  State<SuppliersPage> createState() => _SuppliersPageState();
}

class _SuppliersPageState extends State<SuppliersPage> {
  late Future<List<Supplier>> _future;
  String? _role;

  @override
  void initState() {
    super.initState();
    _future = Network().getSuppliers();
    Network().currentRole().then((r) => setState(() => _role = r));
  }

  bool get _canManage => _role == 'Admin' || _role == 'Responsable Maintenance';

  void _reload() {
    final future = Network().getSuppliers();
    setState(() { _future = future; });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Fournisseurs'),
      ),
      floatingActionButton: _canManage
          ? FloatingActionButton(
              child: const Icon(Icons.add),
              onPressed: () async {
                final created = await Navigator.push(context, MaterialPageRoute(builder: (_) => SupplierFormPage()));
                if (created == true) _reload();
              },
            )
          : null,
      body: FutureBuilder<List<Supplier>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(child: Text('${snapshot.error}', style: const TextStyle(color: Colors.red)));
          }
          final suppliers = snapshot.data ?? [];
          if (suppliers.isEmpty) return const Center(child: Text('Aucun fournisseur.'));
          return ListView.builder(
            padding: const EdgeInsets.only(top: 4, bottom: 12),
            itemCount: suppliers.length,
            itemBuilder: (context, index) {
              final s = suppliers[index];
              return Card(
                child: ListTile(
                  leading: CircleAvatar(backgroundColor: AppColors.primary.withOpacity(0.12), child: Icon(Icons.store, color: AppColors.primary)),
                  title: Text(s.name),
                  subtitle: Text([s.contactName, s.phone].where((v) => v != null && v.isNotEmpty).join(' · ')),
                  trailing: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (s.rating != null) ...[
                        const Icon(Icons.star, color: Colors.amber, size: 16),
                        Text(s.rating!.toStringAsFixed(1)),
                      ],
                      if (_canManage)
                        IconButton(
                          icon: const Icon(Icons.edit, size: 20),
                          onPressed: () async {
                            final updated = await Navigator.push(context, MaterialPageRoute(builder: (_) => SupplierFormPage(supplier: s)));
                            if (updated == true) _reload();
                          },
                        ),
                    ],
                  ),
                  onTap: () => _showDetails(context, s),
                ),
              );
            },
          );
        },
      ),
    );
  }

  void _showDetails(BuildContext context, Supplier s) {
    showModalBottomSheet(
      context: context,
      builder: (context) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(s.name, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            if ((s.address ?? '').isNotEmpty) Text('Adresse : ${s.address}'),
            if ((s.contactName ?? '').isNotEmpty) Text('Contact : ${s.contactName}'),
            if ((s.email ?? '').isNotEmpty) SelectableText('Email : ${s.email}'),
            if ((s.phone ?? '').isNotEmpty) SelectableText('Téléphone : ${s.phone}'),
            if ((s.website ?? '').isNotEmpty) Text('Site : ${s.website}'),
            Text('Délai de livraison : ${s.deliveryTime ?? '—'} jours'),
          ],
        ),
      ),
    );
  }
}
